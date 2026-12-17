#!/usr/bin/env python3
"""
publish_to_supernote.py — copy corpus books to the Supernote's device library.

The Supernote reads its ebook library over WebDAV from a Calibre-export-style
tree:

    <root>/<topic>/<Author>/<Title> (<id>)/
        <Title> - <Author>.epub     (or .pdf)
        metadata.opf
        cover.jpg

`metadata.opf` is the Calibre package file (OPF 2.0) that gives the device a
title, author and cover. The device renders the folder tree and reads the OPF
for each book's metadata.

The books in the Loom corpus live in a Calibre library on the NAS, already in
exactly this per-book shape (each book has its epub/pdf plus metadata.opf and
cover.jpg). So publishing is mostly a matter of choosing a topic folder and
copying the book directory across — the metadata comes with it, unmodified
and correct.

This script copies book directories from the NAS Calibre library into the
device library over SSH. It is idempotent: re-running overwrites the same
book directory rather than creating duplicates.

Usage:
  ./publish_to_supernote.py --list
  ./publish_to_supernote.py --publish --limit 5 --topic fiction
  ./publish_to_supernote.py --publish --book-id 10 --topic computing
"""

import argparse
import re
import subprocess
import sys
import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
INDEX_DIR = PROJECT_DIR / "index"
DB_PATH = INDEX_DIR / "loom-rag.db"

from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()

# The Calibre library on the NAS. The corpus DB records paths under
# /volume1/..., but the live mount is /volume2/... — the prefix is stale in
# the DB and is corrected here.
NAS_CALIBRE_ROOT = "/volume2/documents/icloud-drive/Drive/Calibre Library/Main Library"

# Where the device's library lives.
#
# IMPORTANT (2026-12-01): there is **no WebDAV client for the Supernote** —
# the official support docs never mention WebDAV (only USB, Browse & Access and
# cloud), and the official Partner app has no WebDAV code. The NAS WebDAV
# service we enabled is therefore NOT a delivery route to the device.
#
# The device reads EPUB/PDF from its `Document` folder. Two ways in:
#   - USB: drag from `stage_for_device.py`'s staging area into the device's
#     Document folder (OpenMTP is installed).
#   - Cloud: upload to the Supernote Cloud account the device syncs with
#     (yours is the self-hosted one on the NAS).
#
# This script produces the Calibre-style book directory (book file +
# metadata.opf + cover.jpg) in the WebDAV library, which is the shape a
# Calibre-compatible library wants. Use `stage_for_device.py` for the actual
# USB hand-off.
DEVICE_ROOT = "/volume2/@home/Brett.Gershon/WebDAV/main_library"

EBOOK_EXTS = (".epub", ".pdf")


def ssh(cmd: str, timeout: int = 300) -> tuple[int, str, str]:
    """Run a command on the NAS. Returns (rc, stdout, stderr-filtered)."""
    proc = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", NAS, cmd],
        capture_output=True, text=True, timeout=timeout,
    )
    err = "\n".join(
        line for line in (proc.stderr or "").splitlines()
        if "post-quantum" not in line.lower()
        and "store now" not in line.lower()
        and "vulnerable" not in line.lower()
        and "openssh.com" not in line.lower()
    ).strip()
    return proc.returncode, proc.stdout or "", err


def safe_dirname(name: str) -> str:
    name = name.replace("/", "-").replace("\\", "-").replace("\0", "")
    name = re.sub(r"[\x00-\x1f]", "", name)
    return name.strip().strip(".")[:180] or "Untitled"


def corpus_books() -> list[dict]:
    """Corpus books with their on-NAS Calibre directory resolved."""
    if not DB_PATH.exists():
        return []
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT book_id, title, author, format, calibre_path, source_path "
            "FROM books ORDER BY title"
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        conn.close()

    books = []
    for row in rows:
        calibre_path = row["calibre_path"] or ""
        source_path = row["source_path"] or ""
        # Correct the stale /volume1 -> /volume2 prefix, and fall back to
        # deriving the book dir from the source file path.
        fixed = calibre_path.replace("/volume1/", "/volume2/")
        if not fixed and source_path:
            fixed = str(Path(source_path.replace("/volume1/", "/volume2/")).parent)
        books.append({
            "book_id": str(row["book_id"]),
            "title": row["title"] or "",
            "author": row["author"] or "",
            "format": (row["format"] or "").upper(),
            "calibre_dir": fixed,
            "source_path": source_path.replace("/volume1/", "/volume2/"),
        })
    return books


def remote_listing(path: str) -> str:
    rc, out, err = ssh(f"ls -1 {json_quote(path)} 2>/dev/null", timeout=60)
    return out if rc == 0 else ""


def json_quote(s: str) -> str:
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def cmd_list(args) -> int:
    books = corpus_books()
    print(f"Corpus books: {len(books)}")
    print(f"  device library root: {DEVICE_ROOT}")
    print(f"  source library     : {NAS_CALIBRE_ROOT}")
    print()
    for b in books[: args.limit]:
        has = "?" if not b["calibre_dir"] else " "
        print(f"  {has}{b['book_id']:>6}  {b['format']:5}  {b['title'][:62]}")
    if len(books) > args.limit:
        print(f"  ... and {len(books) - args.limit} more")
    print()
    print("  (rows marked '?' need their source directory resolved on the NAS)")
    return 0


def cmd_publish(args) -> int:
    books = corpus_books()
    if args.book_id:
        books = [b for b in books if b["book_id"] == args.book_id]
        if not books:
            print(f"No corpus book with id {args.book_id}", file=sys.stderr)
            return 1
    if args.limit:
        books = books[: args.limit]

    topic = safe_dirname(args.topic)
    print(f"Publishing {len(books)} book(s) -> {DEVICE_ROOT}/{topic}/")
    print()

    # Index the NAS Calibre library by the trailing "(<id>)" of each book
    # directory: <Author>/<Title> (<id>)/
    #
    # The corpus's stored calibre_path is unreliable (for some books it
    # points at the title directory rather than the author directory, and the
    # volume prefix is stale), so we resolve by book id instead.
    rc, out, err = ssh(
        f"find {json_quote(NAS_CALIBRE_ROOT)} -mindepth 2 -maxdepth 2 -type d 2>/dev/null",
        timeout=180,
    )
    by_id: dict[str, str] = {}
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.search(r"\((\d+)\)$", line)
        if m:
            by_id[m.group(1)] = line
    print(f"  resolved {len(by_id)} book directories in the Calibre library")
    print()

    ok = failed = skipped = 0
    for i, book in enumerate(books, 1):
        src_book_dir = by_id.get(book["book_id"])
        if not src_book_dir:
            skipped += 1
            print(f"  [{i}/{len(books)}] skip  {book['title'][:44]}: no source dir")
            continue

        # The author directory is the parent of the book directory.
        author = Path(src_book_dir).parent.name
        if book["author"] and book["author"].lower() != "unknown":
            author = book["author"]
        dest = f"{DEVICE_ROOT}/{topic}/{safe_dirname(author)}/{Path(src_book_dir).name}"

        if args.dry_run:
            print(f"  [{i}/{len(books)}] would copy  {topic}/{safe_dirname(author)}/{Path(src_book_dir).name}")
            ok += 1
            continue

        # Copy the whole book dir (epub/pdf + metadata.opf + cover.jpg).
        rc, out, err = ssh(
            f"mkdir -p {json_quote(dest)} && "
            f"cp -a {json_quote(src_book_dir)}/. {json_quote(dest)}/ 2>&1",
            timeout=300,
        )
        if rc != 0:
            failed += 1
            print(f"  [{i}/{len(books)}] FAIL {book['title'][:44]}: {err[:120] or 'copy failed'}")
            continue
        ok += 1
        print(f"  [{i}/{len(books)}] ok    {topic}/{safe_dirname(author)}/{Path(src_book_dir).name}")

    print()
    print(f"Done. Published {ok}, failed {failed}, skipped {skipped}.")
    return 0 if failed == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="List corpus books and their sources")
    ap.add_argument("--publish", action="store_true", help="Publish books to the device library")
    ap.add_argument("--book-id", default="", help="Publish only this corpus book id")
    ap.add_argument("--topic", default="Books", help="Topic folder inside the device library")
    ap.add_argument("--limit", type=int, default=20, help="Max books to process")
    ap.add_argument("--dry-run", action="store_true", help="Show what would happen")
    args = ap.parse_args()

    if args.list:
        return cmd_list(args)
    if args.publish:
        return cmd_publish(args)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
