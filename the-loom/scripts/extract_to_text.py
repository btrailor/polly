#!/usr/bin/env python3
"""
extract_to_text.py — stage 1 of the full-library index: extract text ON THE
NAS, where the books live.

Why split across machines (measured 2026-12-01):
  - Reading ~9,000 ebooks over SMB from the Mac stalled the builder past 20
    minutes at 0% CPU, and a single 50 KB read took 0.1–1.1 s.
  - On the NAS the same extraction runs at **2.01 s/book** (23 of 25 books
    succeeded in a 50 s sample) => **~5 hours for 8,914 books**.
  - Embedding must happen on the **Mac**: the NAS's Ollama took **24.6 s**
    per embedding (weak CPU) while the Mac took **0.009 s** warm, and
    batched `/api/embed` on the Mac runs at **5 ms/embedding**.
  - Moving the extracted TEXT back over SMB is cheap: measured **9.0 MB/s**,
    so ~8 GB of text is ~15 minutes.

Pipeline:
    NAS   extract_to_text.py   ->  text/<book_id>.txt  +  text/_manifest.jsonl
    Mac   embed_index.py       ->  index DB (chunks + embeddings + FTS)

Text is staged as plain files so the two stages are independent and
resumable; the Mac stage reads only what it needs.

Usage (on NAS):
    python3 extract_to_text.py --library /volume2/library/Books \
        --out /volume2/library/index/text --resume
"""

import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

EBOOK_EXTS = (".epub", ".pdf", ".mobi", ".azw3")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def extract_epub(path: str) -> str:
    """Extract plain text from an EPUB using only the standard library."""
    parts = []
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            opf = next((n for n in names if n.lower().endswith(".opf")), None)
            order = []
            base = ""
            if opf:
                raw = z.read(opf).decode("utf-8", "replace")
                if "/" in opf:
                    base = opf.rsplit("/", 1)[0]
                idmap = {}
                manifest = re.search(r"<manifest[^>]*>(.*?)</manifest>", raw, re.S | re.I)
                if manifest:
                    for item in re.finditer(r"<item\b[^>]*>", manifest.group(1), re.I):
                        tag = item.group(0)
                        i = re.search(r'id="([^"]+)"', tag)
                        h = re.search(r'href="([^"]+)"', tag)
                        if i and h:
                            idmap[i.group(1)] = h.group(1)
                spine = re.search(r"<spine[^>]*>(.*?)</spine>", raw, re.S | re.I)
                if spine:
                    for ref in re.finditer(r'idref="([^"]+)"', spine.group(1), re.I):
                        href = idmap.get(ref.group(1))
                        if href:
                            order.append(href)
            if not order:
                order = [n for n in names if n.lower().endswith((".xhtml", ".html", ".htm"))]

            seen = set()
            for href in order:
                for candidate in (f"{base}/{href}" if base else href, href):
                    if candidate in names and candidate not in seen:
                        seen.add(candidate)
                        raw = z.read(candidate).decode("utf-8", "replace")
                        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
                        raw = re.sub(r"<[^>]+>", " ", raw)
                        parts.append(html.unescape(raw))
                        break
    except (zipfile.BadZipFile, OSError, KeyError):
        return ""
    return re.sub(r"[ \t]+", " ", "\n".join(parts))


def extract_pdf(path: str) -> str:
    """Extract text from a PDF via pdftotext.

    Capture as BYTES, not text=True: some PDFs produce non-UTF-8 output and
    `text=True` raises UnicodeDecodeError, which killed the whole extraction
    run (observed 2026-12-01: stalled at 1,271 books with a traceback in the
    log).
    """
    try:
        res = subprocess.run(
            ["pdftotext", "-layout", path, "-"],
            capture_output=True, timeout=180,
        )
        return res.stdout.decode("utf-8", "replace") or ""
    except (subprocess.SubprocessError, OSError):
        return ""


def extract_text(path: str, fmt: str) -> str:
    if fmt == "epub":
        return extract_epub(path)
    if fmt == "pdf":
        return extract_pdf(path)
    return ""


def book_id_for(path: Path) -> str:
    import hashlib
    digest = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:10]
    stem = re.sub(r"[^\w]", "", path.stem.lower())[:40]
    return f"{stem}_{digest}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--library", default="/volume2/library/Books")
    ap.add_argument("--out", default="/volume2/library/index/text")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true", help="Skip books already extracted")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "_manifest.jsonl"

    # Discover, deduping by normalised title (prefer EPUB).
    groups: dict[str, list[Path]] = {}
    for dp, _dirs, files in os.walk(args.library):
        for name in files:
            if name.lower().endswith(EBOOK_EXTS):
                stem = os.path.splitext(name)[0]
                key = " ".join(re.sub(r"[^\w ]", " ", stem.lower()).split())
                groups.setdefault(key, []).append(Path(dp) / name)

    order = []
    for group in groups.values():
        group.sort(key=lambda p: (EBOOK_EXTS.index(p.suffix.lower())
                                  if p.suffix.lower() in EBOOK_EXTS else 9, len(str(p)), str(p)))
        order.append(group[0])
    order.sort(key=lambda p: str(p))
    if args.limit:
        order = order[:args.limit]

    print(f"Books: {len(order)}", flush=True)
    done = failed = skipped = 0
    started = time.time()

    # The manifest is REWRITTEN each run, not appended to. Appending made
    # every re-run duplicate every skipped book's entry (observed 2026-12-01:
    # 3,934 records for 1,392 unique books after three runs), which then
    # breaks the index builder on the notes.rel_path UNIQUE constraint.
    with manifest.open("w", encoding="utf-8") as mf:
        for idx, path in enumerate(order, 1):
            bid = book_id_for(path)
            txt_path = out / f"{bid}.txt"
            if args.resume and txt_path.exists() and txt_path.stat().st_size > 0:
                # Already extracted — but still record it in the manifest, so a
                # manifest that was lost (or partially deleted) rebuilds
                # itself instead of silently dropping books.
                stem = path.stem.replace("_", " ").replace("+", " ")
                title, author = stem, "Unknown"
                if " - " in stem:
                    head, tail = stem.rsplit(" - ", 1)
                    if len(tail.split()) <= 5:
                        title, author = head.strip(), tail.strip()
                mf.write(json.dumps({
                    "book_id": bid,
                    "title": title[:400],
                    "author": author[:200],
                    "format": path.suffix.lower().lstrip("."),
                    "path": str(path),
                    "words": 0,
                    "extraction_method": "resumed",
                    "extraction_date": now_iso(),
                }, ensure_ascii=False) + "\n")
                skipped += 1
                continue

            fmt = path.suffix.lower().lstrip(".")
            text = extract_text(str(path), fmt)
            if not text.strip():
                failed += 1
                continue
            txt_path.write_text(text, encoding="utf-8")

            stem = path.stem.replace("_", " ").replace("+", " ")
            title, author = stem, "Unknown"
            if " - " in stem:
                head, tail = stem.rsplit(" - ", 1)
                if len(tail.split()) <= 5:
                    title, author = head.strip(), tail.strip()

            mf.write(json.dumps({
                "book_id": bid,
                "title": title[:400],
                "author": author[:200],
                "format": fmt,
                "path": str(path),
                "words": len(text.split()),
                "extraction_method": "epub-stdlib" if fmt == "epub" else "pdftotext",
                "extraction_date": now_iso(),
            }, ensure_ascii=False) + "\n")
            done += 1

            if idx % 25 == 0:
                mf.flush()
                rate = done / max(0.001, time.time() - started)
                remaining = len(order) - idx
                print(f"  {idx}/{len(order)}  {done} ok, {failed} failed, {skipped} skipped  "
                      f"{rate:.2f}/s  ETA {remaining/max(0.01,rate)/60:.0f} min", flush=True)

    elapsed = time.time() - started
    print(f"\nDone. Extracted {done}, failed {failed}, skipped {skipped}, {elapsed/60:.0f} min.")
    print(f"Text: {out}   Manifest: {manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
