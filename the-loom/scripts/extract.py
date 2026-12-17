#!/usr/bin/env python3
"""
The Loom — Phase 1 text extraction.
Reads Calibre metadata.db from the NAS over SSH, extracts text from epub/pdf,
and writes cleaned full text + metadata per book.
Idempotent: skips books that already have meta.json with extraction_date.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup

from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()
NAS_LIBRARY = "/volume2/documents/icloud-drive/Drive/Calibre Library/Main Library"
NAS_INBOX = "/volume2/documents/icloud-drive/Drive/Add to Calibre"
LOCAL_INDEX = Path(__file__).resolve().parent.parent / "index"
LOCAL_EXTRACTED = LOCAL_INDEX / "extracted"
UNEXTRACTABLE = LOCAL_INDEX / "unextractable.md"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
PDFTOTEXT = "/opt/homebrew/bin/pdftotext"


def ssh_command(cmd: str) -> str:
    """Run a command on the NAS over SSH, filtering the post-quantum warning."""
    result = subprocess.run(
        ["ssh", NAS, cmd],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    # Filter post-quantum warnings on stderr.
    if result.returncode != 0:
        err = result.stderr or ""
        # Surface real errors but drop the harmless KEX warning.
        clean_err = "\n".join(
            line
            for line in err.splitlines()
            if "post-quantum" not in line.lower()
            and "store now" not in line.lower()
            and "vulnerable" not in line.lower()
            and "openssh.com" not in line.lower()
        )
        if clean_err.strip():
            raise RuntimeError(f"SSH command failed: {cmd}\n{clean_err.strip()}")
    out = result.stdout or ""
    return "\n".join(
        line
        for line in out.splitlines()
        if "post-quantum" not in line.lower()
        and "store now" not in line.lower()
        and "vulnerable" not in line.lower()
        and "openssh.com" not in line.lower()
    )


def ssh_sqlite(query: str) -> str:
    return ssh_command(f'sqlite3 "{NAS_LIBRARY}/metadata.db" "{query}"')


def list_books_from_calibre():
    """Return list of dicts with Calibre metadata from the main library."""
    query = (
        "SELECT b.id, b.title, b.author_sort, b.path, "
        "(SELECT group_concat(d.format) FROM data d WHERE d.book=b.id) AS formats, "
        "(SELECT d.name FROM data d WHERE d.book=b.id AND d.format='EPUB' LIMIT 1) AS epub_name, "
        "(SELECT d.name FROM data d WHERE d.book=b.id AND d.format='PDF' LIMIT 1) AS pdf_name "
        "FROM books b;"
    )
    raw = ssh_sqlite(query)
    books = []
    for line in raw.strip().splitlines():
        parts = line.split("|")
        if len(parts) < 5:
            continue
        book_id, title, author_sort, relpath, formats = parts[:5]
        epub_name = parts[5] if len(parts) > 5 else ""
        pdf_name = parts[6] if len(parts) > 6 else ""
        books.append(
            {
                "book_id": int(book_id),
                "title": title,
                "author": author_sort,
                "path": relpath,
                "formats": formats.split(",") if formats else [],
                "epub_name": epub_name,
                "pdf_name": pdf_name,
                "source_library": "main",
            }
        )
    return books


def list_books_from_inbox():
    """Return list of dicts for loose files in the Add to Calibre inbox.

    Two inbox files whose names differ only in letter case (e.g. "Toxic-And" vs
    "Toxic-and") map to the same stem, and macOS APFS is case-INsensitive, so
    their extraction directories collided and one book was silently masked
    (found 2026-12-01: the PDF edition of "Never Enough" was shadowed by the
    EPUB edition). We disambiguate colliding stems with a short hash of the
    full, case-preserved filename.
    """
    raw = ssh_command(f'find "{NAS_INBOX}" -type f \\( -iname "*.epub" -o -iname "*.pdf" \\)')
    books = []
    for line in raw.strip().splitlines():
        if not line.strip():
            continue
        p = Path(line)
        stem = p.stem
        fmt = p.suffix.lower().lstrip(".")
        books.append(
            {
                "book_id": f"inbox_{stem}",
                "title": stem,
                "author": "Unknown",
                "path": str(p),
                "formats": [fmt.upper()],
                "epub_name": stem if fmt == "epub" else "",
                "pdf_name": stem if fmt == "pdf" else "",
                "source_library": "inbox",
            }
        )

    # Disambiguate case-insensitive stem collisions (see docstring above).
    #
    # We only rename a colliding book when its own extraction directory does
    # not already exist under the plain id. That keeps an already-extracted
    # book on its original id (no re-index, no duplicate chunks) while giving
    # the previously-masked sibling a distinct directory of its own.
    #
    # The check must be CASE-SENSITIVE: macOS APFS is case-insensitive, so
    # Path.exists() reports True for the "Toxic-and" sibling too. We compare
    # against the real on-disk directory names instead.
    try:
        on_disk = set(os.listdir(LOCAL_EXTRACTED))
    except OSError:
        on_disk = set()

    by_stem = {}
    for book in books:
        by_stem.setdefault(book["book_id"].lower(), []).append(book)
    for group in by_stem.values():
        if len(group) < 2:
            continue
        for book in group:
            if book["book_id"] in on_disk:
                # Already extracted under this exact id — leave it alone.
                continue
            digest = hashlib.sha1(book["path"].encode("utf-8")).hexdigest()[:8]
            book["book_id"] = f"{book['book_id']}~{digest}"
            book["title"] = f"{book['title']} ({digest})"
            print(
                f"[dedup] case-insensitive filename collision; "
                f"assigned id {book['book_id']}"
            )
    return books


def list_staged_loose_books() -> list[dict]:
    """Return books staged by import_loose_books.py --stage.

    Staged books live in index/extracted/<book_id>/ with a meta.json written
    by the importer, and the ebook file sitting next to it as book.<ext>.
    They are already on local disk, so unlike the Calibre and inbox books
    they must NOT be fetched over SSH.
    """
    books = []
    try:
        entries = sorted(os.listdir(LOCAL_EXTRACTED))
    except OSError:
        return books
    for entry in entries:
        if not entry.startswith("loose_"):
            continue
        book_dir = LOCAL_EXTRACTED / entry
        meta_path = book_dir / "meta.json"
        if not meta_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if meta.get("extraction_date"):
            continue  # already extracted
        # Find the staged ebook file.
        local_file = None
        for candidate in sorted(book_dir.glob("book.*")):
            if candidate.suffix.lower() in (".epub", ".pdf"):
                local_file = candidate
                break
        if local_file is None:
            continue
        books.append(
            {
                "book_id": entry,
                "title": meta.get("title", entry),
                "author": meta.get("author", "Unknown"),
                "path": str(local_file),
                "formats": [local_file.suffix.lower().lstrip(".").upper()],
                "epub_name": "",
                "pdf_name": "",
                "source_library": "local",
            }
        )
    return books


def copy_book_from_nas(remote_path: str, local_dest: Path) -> None:
    """Copy a single file from NAS using ssh cat (avoids scp/rsync path quoting issues with spaces/parens)."""
    local_dest.parent.mkdir(parents=True, exist_ok=True)
    with local_dest.open("wb") as out:
        subprocess.run(
            ["ssh", "-T", NAS, f'cat "{remote_path}"'],
            check=True,
            stdout=out,
            stderr=subprocess.DEVNULL,
        )
    if local_dest.stat().st_size == 0:
        raise RuntimeError(f"Copied file is empty: {remote_path}")


def clean_text(text: str) -> str:
    # Decode HTML entities handled by BeautifulSoup; do additional cleanup.
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_epub(local_epub: Path) -> tuple[str, list[dict]]:
    """Extract full text and chapter list from an EPUB."""
    chapters = []
    parts = []
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(local_epub, "r") as z:
            z.extractall(tmp)
        root = Path(tmp)
        # Find OPF
        opf_files = list(root.rglob("*.opf"))
        if not opf_files:
            raise ValueError("No OPF file found in EPUB")
        opf = opf_files[0]
        opf_dir = opf.parent
        soup = BeautifulSoup(opf.read_text(encoding="utf-8", errors="replace"), "xml")
        # Map item id to href
        item_href = {}
        for item in soup.find_all("item"):
            iid = item.get("id")
            href = item.get("href")
            if iid and href:
                item_href[iid] = href
        # Read spine order
        spine = [item.get("idref") for item in soup.find("spine").find_all("itemref")] if soup.find("spine") else []

        for idx, iid in enumerate(spine):
            href = item_href.get(iid)
            if not href:
                continue
            chapter_path = opf_dir / unquote(href)
            if not chapter_path.exists():
                # Fallback: search in root for filename
                matches = list(root.rglob(href.split("/")[-1]))
                if matches:
                    chapter_path = matches[0]
                else:
                    continue
            try:
                html = chapter_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            chap_soup = BeautifulSoup(html, "lxml")
            for tag in chap_soup(["script", "style", "nav", "header", "footer"]):
                tag.decompose()
            # Try to detect chapter title
            title = ""
            for h in chap_soup.find_all(["h1", "h2", "h3", "title"]):
                txt = h.get_text(strip=True)
                if txt:
                    title = txt
                    break
            body_text = chap_soup.get_text(separator="\n")
            body_text = clean_text(body_text)
            if not body_text:
                continue
            start_offset = len("\n\n".join(parts)) + (2 if parts else 0)
            parts.append(body_text)
            end_offset = start_offset + len(body_text)
            chapters.append(
                {
                    "index": idx,
                    "title": title or f"Section {idx + 1}",
                    "start_offset": start_offset,
                    "end_offset": end_offset,
                }
            )

    full = "\n\n".join(parts)
    return full, chapters


def extract_pdf(local_pdf: Path) -> tuple[str, list[dict]]:
    """Extract text from PDF using pdftotext first; fallback to markitdown."""
    with tempfile.TemporaryDirectory() as tmp:
        txt_path = Path(tmp) / "out.txt"
        try:
            subprocess.run(
                [PDFTOTEXT, "-layout", str(local_pdf), str(txt_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            text = txt_path.read_text(encoding="utf-8", errors="replace")
            # Heuristic: if too short or mostly junk, try fallback.
            alpha_ratio = sum(1 for c in text if c.isalpha()) / max(1, len(text))
            if len(text.strip()) < 200 or alpha_ratio < 0.5:
                raise ValueError("pdftotext output looks poor")
            method = "pdftotext"
        except Exception:
            # Fallback: markitdown via python3 -m markitdown
            md_path = Path(tmp) / "out.md"
            try:
                with md_path.open("w", encoding="utf-8") as md_out:
                    subprocess.run(
                        [PYTHON, "-m", "markitdown", str(local_pdf)],
                        check=True,
                        stdout=md_out,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                text = md_path.read_text(encoding="utf-8", errors="replace")
                method = "markitdown"
            except Exception as e:
                raise ValueError(f"PDF extraction failed: {e}")

    text = clean_text(text)
    # Treat page-like blocks; approximate chapter detection from headings.
    chapters = []
    # Simple heading split
    heading_re = re.compile(r"^(?:Chapter\s+\d+|\d+\.\s+|\d+\n|PART\s+\w+|\b[A-Z][A-Z\s]{3,}\b)\s*$", re.MULTILINE)
    splits = list(heading_re.finditer(text))
    if not splits:
        # Single chunk for the whole book if no headings.
        chapters.append({"index": 0, "title": "", "start_offset": 0, "end_offset": len(text)})
    else:
        prev = 0
        for i, m in enumerate(splits):
            start = m.start()
            title = m.group(0).strip()
            if i == 0 and start > 0:
                chapters.append({"index": 0, "title": "Front Matter", "start_offset": 0, "end_offset": start})
            if i > 0:
                chapters[-1]["end_offset"] = start
            chapters.append({"index": len(chapters), "title": title, "start_offset": start, "end_offset": len(text)})
        if chapters:
            chapters[-1]["end_offset"] = len(text)
    return text, chapters, method


def remote_file_path(book: dict) -> tuple[str, str]:
    """Return (remote_path, format) for the book file to extract."""
    if book["source_library"] == "inbox":
        return book["path"], book["formats"][0]
    if book["source_library"] == "local":
        return book["path"], book["formats"][0]
    if "EPUB" in book["formats"]:
        name = book["epub_name"] or "book"
        return f'{NAS_LIBRARY}/{book["path"]}/{name}.epub', "EPUB"
    if "PDF" in book["formats"]:
        name = book["pdf_name"] or "book"
        return f'{NAS_LIBRARY}/{book["path"]}/{name}.pdf', "PDF"
    raise ValueError(f"No EPUB/PDF format for book {book['book_id']}")


def load_meta(book_dir: Path) -> dict:
    p = book_dir / "meta.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def extract_book(book: dict, dry_run: bool = False) -> dict:
    """Extract a single book and write files. Returns metadata dict."""
    book_dir = LOCAL_EXTRACTED / str(book["book_id"])
    meta_path = book_dir / "meta.json"
    meta = load_meta(book_dir)
    if meta.get("extraction_date"):
        return meta

    remote_path, fmt = remote_file_path(book)
    if dry_run:
        return {"book_id": book["book_id"], "status": "dry_run", "path": remote_path, "format": fmt}

    with tempfile.TemporaryDirectory() as tmp:
        local_file = Path(tmp) / f"book.{fmt.lower()}"
        if book["source_library"] == "local":
            shutil.copyfile(remote_path, local_file)
        else:
            copy_book_from_nas(remote_path, local_file)
        warnings = []
        try:
            if fmt.upper() == "EPUB":
                full_text, chapters = extract_epub(local_file)
                method = "epub-beautifulsoup"
            else:
                full_text, chapters, method = extract_pdf(local_file)
        except Exception as e:
            raise ValueError(f"Extraction failed: {e}")

        book_dir.mkdir(parents=True, exist_ok=True)
        (book_dir / "full.txt").write_text(full_text, encoding="utf-8")
        # Initialize empty chunks.jsonl
        chunks_path = book_dir / "chunks.jsonl"
        if not chunks_path.exists():
            chunks_path.write_text("", encoding="utf-8")

        meta = {
            "book_id": book["book_id"],
            "title": book["title"],
            "author": book["author"],
            "format": fmt.upper(),
            "source_path": remote_path,
            "calibre_path": f'{NAS_LIBRARY}/{book["path"]}' if book["source_library"] == "main" else "",
            "extracted_path": str(book_dir),
            "extraction_method": method,
            "extraction_date": datetime.now(timezone.utc).isoformat(),
            "warnings": "; ".join(warnings),
            "chapters": chapters,
        }
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        return meta


def log_unextractable(book: dict, reason: str):
    LOCAL_INDEX.mkdir(parents=True, exist_ok=True)
    line = f"- `{book.get('book_id')}` **{book.get('title')}** — {reason}\n"
    if UNEXTRACTABLE.exists():
        text = UNEXTRACTABLE.read_text(encoding="utf-8")
        if line not in text:
            text += line
    else:
        text = "# Unextractable Books\n\n" + line
    UNEXTRACTABLE.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Extract ebook text for The Loom")
    parser.add_argument("--limit", type=int, default=0, help="Only process N books (0 = all)")
    parser.add_argument("--dry-run", action="store_true", help="List books that would be processed")
    args = parser.parse_args()

    books = list_books_from_calibre() + list_books_from_inbox() + list_staged_loose_books()
    print(f"Found {len(books)} books")

    if args.limit:
        books = books[: args.limit]

    processed = 0
    skipped = 0
    failed = 0
    for book in books:
        try:
            meta = extract_book(book, dry_run=args.dry_run)
            if meta.get("extraction_date"):
                skipped += 1
                print(f"[skip] {book['book_id']}: {book['title']}")
            else:
                processed += 1
                print(f"[ok] {book['book_id']}: {book['title']} ({meta.get('format')})")
        except Exception as e:
            failed += 1
            print(f"[fail] {book['book_id']}: {book['title']} — {e}")
            log_unextractable(book, str(e))

    print(f"\nDone. Processed {processed}, skipped {skipped}, failed {failed}.")


if __name__ == "__main__":
    main()
