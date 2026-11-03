#!/usr/bin/env python3
"""
Worldbuilding Suite — Phase 1: Local epub extraction.

Extracts text from World Building Corpus epubs on the local filesystem.
Adapts the Loom's extract.py patterns for local files (no NAS/SSH).

Output:
  ~/.openclaw/workspace/projects/the-loom/index/extracted/worldbuilding/{book_slug}/
    meta.json   — metadata + chapter structure
    full.txt    — cleaned full text
"""

import json
import re
import zipfile
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from bs4 import BeautifulSoup

# Source and output paths
SOURCE_DIR = Path("/Users/brettgershon/Desktop/World Building Corpus")
OUTPUT_BASE = Path.home() / ".openclaw/workspace/projects/the-loom/index/extracted/worldbuilding"


def slugify(title: str) -> str:
    """Create a filesystem-safe slug from a title."""
    # Remove common suffixes
    title = re.sub(r'\s*\(.*?\)\s*', '', title)  # remove parenthetical
    title = re.sub(r'[^a-zA-Z0-9\s-]', '', title)
    title = re.sub(r'\s+', '-', title.strip().lower())
    return title[:80]  # cap length


def clean_text(text: str) -> str:
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def file_hash(path: Path) -> str:
    """SHA-256 of file content for dedup."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_epub(epub_path: Path) -> tuple[str, list[dict], str]:
    """
    Extract full text and chapter list from an EPUB.
    Returns (full_text, chapters, title).
    """
    chapters = []
    parts = []

    with TemporaryDirectory() as tmp:
        with zipfile.ZipFile(epub_path, "r") as z:
            z.extractall(tmp)

        root = Path(tmp)

        # Find OPF
        opf_files = list(root.rglob("*.opf"))
        if not opf_files:
            raise ValueError(f"No OPF file found in EPUB: {epub_path}")

        opf = opf_files[0]
        opf_dir = opf.parent
        opf_soup = BeautifulSoup(opf.read_text(encoding="utf-8", errors="replace"), "xml")

        # Extract book title from OPF metadata
        book_title = ""
        title_el = opf_soup.find("dc:title")
        if title_el:
            book_title = title_el.get_text(strip=True)
        if not book_title:
            book_title = epub_path.stem

        # Map item id to href
        item_href = {}
        for item in opf_soup.find_all("item"):
            iid = item.get("id")
            href = item.get("href")
            if iid and href:
                item_href[iid] = href

        # Read spine order
        spine_el = opf_soup.find("spine")
        spine = (
            [item.get("idref") for item in spine_el.find_all("itemref")]
            if spine_el
            else []
        )

        for idx, iid in enumerate(spine):
            href = item_href.get(iid)
            if not href:
                continue

            chapter_path = opf_dir / unquote(href)
            if not chapter_path.exists():
                # Fallback: search for filename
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

            # Remove non-content tags
            for tag in chap_soup(["script", "style", "nav", "header", "footer"]):
                tag.decompose()

            # Detect chapter title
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

            chapters.append({
                "index": idx,
                "title": title or f"Section {idx + 1}",
                "start_offset": start_offset,
                "end_offset": end_offset,
            })

    full = "\n\n".join(parts)
    return full, chapters, book_title


def count_words(text: str) -> int:
    return len(text.split())


def main():
    OUTPUT_BASE.mkdir(parents=True, exist_ok=True)

    # Find all epub files
    epubs = sorted(SOURCE_DIR.glob("*.epub"))
    print(f"Found {len(epubs)} epub files in {SOURCE_DIR}")

    # Clean up artifacts
    for ds in SOURCE_DIR.glob(".DS_Store"):
        ds.unlink()
        print(f"[cleanup] Removed {ds}")
    for dl in SOURCE_DIR.glob("*.epub.download"):
        if dl.is_dir():
            import shutil
            shutil.rmtree(dl)
            print(f"[cleanup] Removed partial download {dl}")

    # Deduplicate by content hash
    seen_hashes = {}
    unique_epubs = []
    duplicates = []

    for epub in epubs:
        h = file_hash(epub)
        if h in seen_hashes:
            duplicates.append((epub.name, seen_hashes[h]))
            print(f"[dedup] Skipping duplicate: {epub.name} (same as {seen_hashes[h]})")
        else:
            seen_hashes[h] = epub.name
            unique_epubs.append(epub)

    print(f"\n{len(unique_epubs)} unique epubs to extract, {len(duplicates)} duplicates skipped")

    results = []
    failures = []

    for epub in unique_epubs:
        slug = slugify(epub.stem)
        out_dir = OUTPUT_BASE / slug

        # Skip if already extracted
        meta_path = out_dir / "meta.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
                print(f"[skip] {slug} (already extracted)")
                results.append(meta)
                continue
            except Exception:
                pass  # re-extract if meta is broken

        out_dir.mkdir(parents=True, exist_ok=True)

        try:
            print(f"[extract] {epub.name}...", end=" ", flush=True)
            full_text, chapters, book_title = extract_epub(epub)
            wc = count_words(full_text)

            meta = {
                "book_id": slug,
                "title": book_title,
                "author": "A. Trevena",
                "format": "EPUB",
                "source_path": str(epub),
                "extracted_path": str(out_dir),
                "extraction_method": "extract_worldbuilding.py (ebooklib/zipfile)",
                "extraction_date": datetime.now(timezone.utc).isoformat(),
                "word_count": wc,
                "chapter_count": len(chapters),
                "chapters": chapters,
                "content_hash": file_hash(epub),
                "warnings": [],
            }

            (out_dir / "full.txt").write_text(full_text, encoding="utf-8")
            (out_dir / "meta.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            print(f"OK ({wc:,} words, {len(chapters)} chapters)")
            results.append(meta)

        except Exception as e:
            print(f"FAIL: {e}")
            failures.append({"file": epub.name, "error": str(e)})

    # Summary
    print(f"\n{'='*60}")
    print(f"Extraction complete: {len(results)} books, {len(failures)} failures")
    total_words = sum(r.get("word_count", 0) for r in results)
    total_chapters = sum(r.get("chapter_count", 0) for r in results)
    print(f"Total: {total_words:,} words, {total_chapters} chapters")

    if failures:
        print(f"\nFailures:")
        for f in failures:
            print(f"  - {f['file']}: {f['error']}")

    # Write summary manifest
    manifest = {
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "source_dir": str(SOURCE_DIR),
        "output_dir": str(OUTPUT_BASE),
        "total_books": len(results),
        "total_words": total_words,
        "total_chapters": total_chapters,
        "duplicates_removed": len(duplicates),
        "failures": failures,
        "books": [
            {
                "book_id": r["book_id"],
                "title": r["title"],
                "word_count": r["word_count"],
                "chapter_count": r["chapter_count"],
            }
            for r in results
        ],
    }
    manifest_path = OUTPUT_BASE / "extraction-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nManifest: {manifest_path}")


if __name__ == "__main__":
    main()