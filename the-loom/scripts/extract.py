#!/usr/bin/env python3
"""
The Loom — Phase 1 text extraction.
Reads Calibre metadata.db from the NAS over SSH, extracts text from epub/pdf,
and writes cleaned full text + metadata per book.
Idempotent: skips books that already have meta.json with extraction_date.
"""

import argparse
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

NAS = "Brett.Gershon@192.168.1.199"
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
    """Return list of dicts for loose files in the Add to Calibre inbox."""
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

    books = list_books_from_calibre() + list_books_from_inbox()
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
