#!/usr/bin/env python3
"""
build_index.py — build the searchable ebook index from the library.

Runs ON THE NAS, where the books live. Reading ~9,000 ebooks over SMB from
the Mac is the bottleneck: a 50 KB read took 0.1–1.1 s, and stat()ing 9,000
files stalled the builder entirely. On the NAS the same work is local.

Pipeline (per book):
    extract  -> plain text from EPUB (stdlib zipfile+regex) or PDF (pdftotext)
    chunk    -> ~750-word chunks with ~150-word overlap
    embed    -> Ollama nomic-embed-text (768-dim), batched
    store    -> SQLite (books, chunks, FTS5) + a FAISS-free index

Output: one SQLite database with an FTS5 mirror, so search needs no extra
service. The Knowledge Skill bridge can read it later if wanted.

Usage (on NAS):
    python3 build_index.py --library /volume2/library/Books \
        --out /volume2/library/index/ebooks.db --limit 50
    python3 build_index.py --library /volume2/library/Books \
        --out /volume2/library/index/ebooks.db --resume
"""

import argparse
import hashlib
import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434/api/embeddings"
MODEL = "nomic-embed-text:latest"
BATCH_SIZE = 16
CHUNK_WORDS = 750
CHUNK_OVERLAP = 150

EBOOK_EXTS = (".epub", ".pdf", ".mobi", ".azw3")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── extraction ───────────────────────────────────────────────────────────────

def extract_epub(path: str) -> str:
    """Extract plain text from an EPUB using only the standard library."""
    parts = []
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            # Read the OPF first so we can honour the spine order.
            opf = next((n for n in names if n.lower().endswith(".opf")), None)
            order = []
            if opf:
                raw = z.read(opf).decode("utf-8", "replace")
                manifest = re.search(r"<manifest[^>]*>(.*?)</manifest>", raw, re.S | re.I)
                idmap = {}
                if manifest:
                    for item in re.finditer(r'<item\b[^>]*>', manifest.group(1), re.I):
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

            base = opf.rsplit("/", 1)[0] if opf and "/" in opf else ""
            seen = set()
            for href in order:
                for candidate in (f"{base}/{href}", href):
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
    """Extract text from a PDF via pdftotext."""
    try:
        res = subprocess.run(
            ["pdftotext", "-layout", path, "-"],
            capture_output=True, text=True, timeout=180,
        )
        return res.stdout or ""
    except (subprocess.SubprocessError, OSError):
        return ""


def extract_text(path: str, fmt: str) -> str:
    if fmt == "epub":
        return extract_epub(path)
    if fmt == "pdf":
        return extract_pdf(path)
    return ""


# ── chunking ─────────────────────────────────────────────────────────────────

def chunk_text(text: str, target: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, target - overlap)
    for start in range(0, len(words), step):
        piece = words[start:start + target]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + target >= len(words):
            break
    return chunks


# ── embedding ───────────────────────────────────────────────────────────────

def embed_batch(texts: list[str]) -> list[list[float]]:
    import urllib.request

    out = []
    for text in texts:
        payload = json.dumps({"model": MODEL, "prompt": text}).encode()
        req = urllib.request.Request(
            OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())
            out.append(data["embedding"])
        except Exception as e:
            print(f"  [embed error] {e}", file=sys.stderr)
            out.append([0.0] * 768)
    return out


# ── database ─────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    book_id    TEXT PRIMARY KEY,
    title      TEXT,
    author     TEXT,
    collection TEXT,
    format     TEXT,
    path       TEXT,
    source     TEXT,
    topic      TEXT,
    words      INTEGER,
    chunks     INTEGER,
    extraction_method TEXT,
    extraction_date   TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    TEXT PRIMARY KEY,
    book_id     TEXT,
    title       TEXT,
    author      TEXT,
    chapter     TEXT,
    chunk_index INTEGER,
    text        TEXT,
    embedding   BLOB
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text, title, author, content='chunks', content_rowid='rowid'
);
CREATE INDEX IF NOT EXISTS idx_chunks_book ON chunks(book_id);
CREATE INDEX IF NOT EXISTS idx_books_collection ON books(collection);
"""


def pack(vec: list[float]) -> bytes:
    import struct
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack(blob: bytes) -> list[float]:
    import struct
    return list(struct.unpack(f"<{len(blob)//4}f", blob))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--library", default="/volume2/library/Books")
    ap.add_argument("--out", default="/volume2/library/index/ebooks.db")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--resume", action="store_true", help="Skip books already indexed")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(out))
    conn.executescript(SCHEMA)
    conn.commit()

    # Discover books, deduping by normalised title (prefer EPUB).
    groups: dict[str, list[Path]] = {}
    for dp, _dirs, files in os.walk(args.library):
        for name in files:
            if name.lower().endswith(EBOOK_EXTS):
                stem = os.path.splitext(name)[0]
                key = " ".join(re.sub(r"[^\w ]", " ", stem.lower()).split())
                groups.setdefault(key, []).append(Path(dp) / name)

    order = []
    for key, group in groups.items():
        group.sort(key=lambda p: (EBOOK_EXTS.index(p.suffix.lower())
                                  if p.suffix.lower() in EBOOK_EXTS else 9, len(str(p)), str(p)))
        order.append(group[0])
    order.sort(key=lambda p: str(p))
    if args.offset:
        order = order[args.offset:]
    if args.limit:
        order = order[:args.limit]

    print(f"Books to index: {len(order)}")
    done = 0
    failed = 0
    started = time.time()

    for idx, path in enumerate(order, 1):
        # Stable id: hash() is salted per-process, so use sha1 of the path.
        digest = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:8]
        book_id = "lib_" + re.sub(r"[^\w]", "", path.stem.lower())[:40] + "_" + digest
        if args.resume:
            row = conn.execute("SELECT 1 FROM books WHERE book_id=?", (book_id,)).fetchone()
            if row:
                continue

        fmt = path.suffix.lower().lstrip(".")
        text = extract_text(str(path), fmt)
        if not text.strip():
            failed += 1
            continue

        chunks = chunk_text(text)
        if not chunks:
            failed += 1
            continue

        # Title/author from the filename — the harvest already knows better.
        stem = path.stem.replace("_", " ").replace("+", " ")
        title = stem
        author = "Unknown"
        if " - " in stem:
            head, tail = stem.rsplit(" - ", 1)
            if len(tail.split()) <= 5:
                title, author = head.strip(), tail.strip()

        conn.execute(
            "INSERT OR REPLACE INTO books VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (book_id, title[:400], author[:200], "", fmt, str(path), "library", "",
             len(text.split()), len(chunks),
             "epub-stdlib" if fmt == "epub" else "pdftotext", now_iso()),
        )
        conn.execute("DELETE FROM chunks WHERE book_id=?", (book_id,))

        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            vectors = embed_batch(batch)
            for i, (chunk, vec) in enumerate(zip(batch, vectors)):
                cid = f"{book_id}_{start + i:06d}"
                conn.execute(
                    "INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?,?)",
                    (cid, book_id, title[:400], author[:200], "", start + i, chunk, pack(vec)),
                )
        conn.execute(
            "INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')"
        )
        conn.commit()
        done += 1

        if idx % 10 == 0:
            rate = done / max(0.001, time.time() - started)
            print(f"  {idx}/{len(order)}  {done} ok, {failed} failed  "
                  f"{rate:.2f} books/s  {time.time()-started:.0f}s", flush=True)

    elapsed = time.time() - started
    stats = conn.execute(
        "SELECT (SELECT count(*) FROM books), (SELECT count(*) FROM chunks)"
    ).fetchone()
    conn.commit()
    conn.close()
    print(f"\nDone. Indexed {done} books, {failed} failed, {elapsed:.0f}s.")
    print(f"Database: {stats[0]} books, {stats[1]} chunks -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
