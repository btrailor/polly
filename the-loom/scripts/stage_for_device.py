#!/usr/bin/env python3
"""
stage_for_device.py — prepare books to be dragged onto the Supernote.

Why
---
The Supernote reads EPUB/PDF from its **`Document`** folder. The official
transfer methods are USB (an MTP client on macOS), the built-in **Browse &
Access** web page, and a cloud account. There is **no WebDAV client for the
Supernote** — checked the official support docs (they never mention WebDAV),
the app site, InkHub, and the official Partner app (no WebDAV code in it).

So the USB route is the one that needs no credentials from the assistant:
stage the book on the Mac's own disk, and drag it into the device's Document
folder via OpenMTP (already installed).

This script:
  - copies a book into a local staging folder, in the layout the device likes
  - writes a matching `metadata.opf` and a cover when one is available, so
    the device shows a title/author rather than a bare filename
  - prints the exact path to drag from

Usage:
    ./stage_for_device.py --list
    ./stage_for_device.py --book-id 37125
    ./stage_for_device.py --from ~/Downloads/book.epub
    ./stage_for_device.py --collection craft --limit 10
"""

import argparse
import os
import re
import shutil
import sqlite3
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"
STAGING = HOME / "Documents/EbookLibrary/device-staging"

EBOOK_EXTS = (".epub", ".pdf")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_opf(book_id: str, title: str, author: str, cover: bool = True) -> str:
    """A Calibre-style OPF so the device has title/author metadata."""
    return "\n".join([
        "<?xml version='1.0' encoding='utf-8'?>",
        '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uuid_id" version="2.0">',
        '    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">',
        f'        <dc:identifier opf:scheme="calibre" id="calibre_id">{escape(book_id)}</dc:identifier>',
        f'        <dc:identifier opf:scheme="uuid" id="uuid_id">{uuid.uuid4()}</dc:identifier>',
        f'        <dc:title>{escape(title)}</dc:title>',
        f'        <dc:creator opf:file-as="{escape(author)}" opf:role="aut">{escape(author)}</dc:creator>',
        '        <dc:contributor opf:file-as="openclaw" opf:role="bkp">openclaw</dc:contributor>',
        f'        <dc:date>{now_iso()}</dc:date>',
        '        <dc:language>eng</dc:language>',
        f'        <meta name="calibre:timestamp" content="{now_iso()}"/>',
        '    </metadata>',
        '    <guide>',
        '        <reference type="cover" title="Cover" href="cover.jpg"/>' if cover else '',
        '    </guide>',
        '</package>',
        '',
    ])


def sane_author(name: str) -> str:
    """True when an author string looks like a real name rather than junk."""
    name = (name or "").strip()
    if not name or name.lower() == "unknown":
        return ""
    # Reject strings with stray punctuation/parentheses fragments.
    if re.search(r"[()\[\]]", name):
        return ""
    words = name.split()
    if len(words) > 5:
        return ""
    if not re.fullmatch(r"[\w .'\-]+", name):
        return ""
    return name


def safe(name: str) -> str:
    name = re.sub(r'[\x00-\x1f/\\:*?"<>|]', "-", name).strip().strip(".")
    return name[:160] or "Untitled"


def stage_book(book: dict, out_dir: Path) -> tuple[bool, str]:
    src = Path(book["path"])
    if not src.exists():
        return False, f"file missing: {src}"

    ext = src.suffix.lower()
    if ext not in EBOOK_EXTS:
        return False, f"not an epub/pdf: {src.name}"

    title = book.get("title") or src.stem
    author = book.get("author") or "Unknown"
    dest_dir = out_dir / f"{safe(title)} ({book['id']})"
    dest_dir.mkdir(parents=True, exist_ok=True)

    # The author string can contain junk from filename parsing (e.g. a
    # truncated surname). If it looks like garbage, fall back to the folder
    # name rather than putting nonsense in the device's metadata.
    if not sane_author(author):
        author = sane_author(src.parent.name) or "Unknown"
    dest_file = dest_dir / f"{safe(title)} - {safe(author)}{ext}"
    # copyfile, not copy2: the source is on an SMB mount and copy2 tries to
    # copy BSD flags, which fails with "Operation not permitted".
    shutil.copyfile(src, dest_file)

    # Cover: reuse the library's cover if the source dir has one.
    cover_src = src.parent / "cover.jpg"
    cover = False
    if cover_src.exists():
        shutil.copyfile(cover_src, dest_dir / "cover.jpg")
        cover = True

    (dest_dir / "metadata.opf").write_text(
        build_opf(str(book["id"]), title, author, cover), encoding="utf-8")

    return True, str(dest_file)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="List library books")
    ap.add_argument("--book-id", default="", help="Stage one library book by id")
    ap.add_argument("--from", dest="from_", default="", help="Stage an explicit file")
    ap.add_argument("--collection", default="", help="Stage books from a collection")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default=str(STAGING))
    args = ap.parse_args()

    if not LIBRARY_DB.exists():
        print(f"no library at {LIBRARY_DB}", file=sys.stderr)
        return 1

    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row

    if args.list:
        rows = conn.execute(
            "SELECT id, title, author, collection, format FROM books"
            " ORDER BY author, title LIMIT ?", (args.limit,)).fetchall()
        for r in rows:
            print(f"  {r['id']:>6}  [{r['collection']:12}] {r['format']:5} {r['title'][:52]}")
        conn.close()
        return 0

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.from_:
        src = Path(args.from_).expanduser().resolve()
        if not src.exists():
            print(f"not found: {src}", file=sys.stderr)
            return 1
        title = src.stem
        author = "Unknown"
        if " - " in title:
            head, tail = title.rsplit(" - ", 1)
            if len(tail.split()) <= 5:
                title, author = head.strip(), tail.strip()
        book = {"id": "local", "title": title, "author": author, "path": str(src)}
        books = [book]
    else:
        if args.book_id:
            rows = conn.execute("SELECT * FROM books WHERE id=?", (int(args.book_id),)).fetchall()
        else:
            sql = "SELECT * FROM books WHERE path LIKE '%.epub' OR path LIKE '%.pdf'"
            params: list = []
            if args.collection:
                sql += " AND collection=?"
                params.append(args.collection)
            sql += " ORDER BY author, title LIMIT ?"
            params.append(args.limit)
            rows = conn.execute(sql, params).fetchall()
        books = [dict(r) for r in rows]
    conn.close()

    if not books:
        print("nothing to stage")
        return 1

    print(f"Staging {len(books)} book(s) into {out_dir}\n")
    ok = failed = 0
    for book in books:
        success, msg = stage_book(book, out_dir)
        if success:
            ok += 1
            print(f"  ok   {msg}")
        else:
            failed += 1
            print(f"  FAIL {book.get('title','')[:40]}: {msg}")
    print(f"\nDone. Staged {ok}, failed {failed}.")
    print()
    print("To move them to the Supernote:")
    print("  1. Plug the Supernote into the Mac with a USB-C cable.")
    print("  2. OpenMTP shows the device under 'Devices and Drives'.")
    print(f"  3. Drag the staged files from {out_dir} into the device's Document folder.")
    print("  (Or use the device's own Browse & Access page and Upload.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
