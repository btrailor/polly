#!/usr/bin/env python3
"""
embed_index.py — stage 2 of the full-library index: chunk + embed on the MAC.

Stage 1 (`extract_to_text.py`) runs on the NAS and writes plain text files.
This stage reads that text, chunks it, embeds it with Ollama, and writes a
SQLite index with an FTS5 mirror.

Why the split (all measured 2026-12-01):
  - Extraction on the NAS: **2.01 s/book** (~5 h for 8,914 books).
  - Embedding on the NAS: **24.6 s each** (weak CPU) — unusable.
  - Embedding on the Mac: **0.009 s each** warm, and batched `/api/embed`
    runs at **5 ms/embedding** => ~2.5–3.5 h for the full library.
  - Moving the text back over SMB: **9.0 MB/s** => ~8 GB in ~15 min.

Usage:
    # after copying the staged text to the Mac
    ./embed_index.py --text ~/Documents/EbookLibrary/index/text \
        --manifest ~/Documents/EbookLibrary/index/text/_manifest.jsonl \
        --out ~/Documents/EbookLibrary/index/ebooks.db
"""

import argparse
import json
import os
import re
import sqlite3
import struct
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = "nomic-embed-text:latest"
CHUNK_WORDS = 750
CHUNK_OVERLAP = 150
BATCH = 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    book_id TEXT PRIMARY KEY, title TEXT, author TEXT, collection TEXT,
    format TEXT, path TEXT, words INTEGER, chunks INTEGER,
    extraction_method TEXT, extraction_date TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY, book_id TEXT, title TEXT, author TEXT,
    chunk_index INTEGER, text TEXT, embedding BLOB, faiss_id INTEGER
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text, title, author, content='chunks', content_rowid='rowid'
);

-- Keep the FTS mirror in sync with the content table on every write.
-- A single 'rebuild' at the end is not enough: this job runs for hours and
-- can be interrupted, which leaves the FTS shadow tables empty or partial
-- (observed 2026-12-01: chunks_fts_idx had 0 rows while chunks had 8,861,
-- so every search returned nothing). Triggers make the mirror correct
-- incrementally and interruption-safe.
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, text, title, author)
    VALUES (new.rowid, new.text, new.title, new.author);
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, text, title, author)
    VALUES ('delete', old.rowid, old.text, old.title, old.author);
END;
CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, text, title, author)
    VALUES ('delete', old.rowid, old.text, old.title, old.author);
    INSERT INTO chunks_fts(rowid, text, title, author)
    VALUES (new.rowid, new.text, new.title, new.author);
END;

CREATE INDEX IF NOT EXISTS idx_chunks_book ON chunks(book_id);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def chunk_text(text: str, target: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, target - overlap)
    out = []
    for start in range(0, len(words), step):
        piece = words[start:start + target]
        if not piece:
            break
        out.append(" ".join(piece))
        if start + target >= len(words):
            break
    return out


def embed_batch(texts: list[str]) -> list[list[float]]:
    payload = json.dumps({"model": MODEL, "input": texts}).encode()
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/embed", data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read())
    return data["embeddings"]


def pack(vec) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", required=True, help="Directory of staged .txt files")
    ap.add_argument("--manifest", required=True, help="_manifest.jsonl from stage 1")
    ap.add_argument("--out", required=True, help="Output SQLite database")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--collections", default="", help="Optional JSON mapping book_id -> collection")
    ap.add_argument("--faiss", default="", help="Also write a FAISS index here (for the Knowledge API)")
    args = ap.parse_args()

    text_dir = Path(args.text)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    collections = {}
    if args.collections:
        cpath = Path(args.collections)
        if cpath.exists():
            collections = json.loads(cpath.read_text(encoding="utf-8"))

    conn = sqlite3.connect(str(out_path))
    conn.executescript(SCHEMA)
    conn.commit()

    books = []
    with open(args.manifest, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    books.append(json.loads(line))
                except ValueError:
                    continue

    if args.limit:
        books = books[:args.limit]

    print(f"Books: {len(books)}")
    done = failed = skipped = 0
    chunks_total = 0
    faiss_id = 0
    faiss_index = None
    if args.faiss:
        import faiss
        import numpy as np
        faiss_index = faiss.IndexHNSWFlat(768, 32, faiss.METRIC_INNER_PRODUCT)
        faiss_index.hnsw.efConstruction = 80
    started = time.time()

    for idx, book in enumerate(books, 1):
        bid = book["book_id"]
        if args.resume and conn.execute("SELECT 1 FROM books WHERE book_id=?", (bid,)).fetchone():
            skipped += 1
            continue

        txt_path = text_dir / f"{bid}.txt"
        if not txt_path.exists():
            failed += 1
            continue
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        chunks = chunk_text(text)
        if not chunks:
            failed += 1
            continue

        conn.execute(
            "INSERT OR REPLACE INTO books VALUES (?,?,?,?,?,?,?,?,?,?)",
            (bid, book.get("title", "")[:400], book.get("author", "")[:200],
             collections.get(bid, ""), book.get("format", ""), book.get("path", ""),
             book.get("words", 0), len(chunks), book.get("extraction_method", ""),
             book.get("extraction_date", now_iso())),
        )
        conn.execute("DELETE FROM chunks WHERE book_id=?", (bid,))

        for start in range(0, len(chunks), BATCH):
            batch = chunks[start:start + BATCH]
            vecs = embed_batch(batch)
            if faiss_index is not None:
                # Normalise so inner product == cosine, matching the
                # Knowledge Skill's own embedder.
                arr = np.array(vecs, dtype="float32")
                norms = np.linalg.norm(arr, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                faiss_index.add(arr / norms)
            for i, (chunk, vec) in enumerate(zip(batch, vecs)):
                conn.execute(
                    "INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?,?)",
                    (f"{bid}_{start + i:06d}", bid, book.get("title", "")[:400],
                     book.get("author", "")[:200], start + i, chunk, pack(vec), faiss_id),
                )
                faiss_id += 1
        chunks_total += len(chunks)
        conn.commit()
        done += 1

        if idx % 25 == 0:
            elapsed = time.time() - started
            rate = done / max(0.001, elapsed)
            print(f"  {idx}/{len(books)}  {done} ok, {failed} failed, {skipped} skipped  "
                  f"{chunks_total:,} chunks  {rate:.2f} books/s  "
                  f"ETA {(len(books)-idx)/max(0.01,rate)/60:.0f} min", flush=True)

    # Verify the FTS mirror matches the content table, and repair it if not.
    # An interrupted run (or an index built before the triggers existed) can
    # leave the mirror empty or partial, which makes every search silently
    # return nothing.
    n_chunks = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    try:
        n_fts = conn.execute("SELECT count(*) FROM chunks_fts").fetchone()[0]
    except sqlite3.Error:
        n_fts = 0
    if n_fts != n_chunks:
        print(f"  FTS mirror out of sync ({n_fts} vs {n_chunks}) — rebuilding", flush=True)
        conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
        conn.commit()
        n_fts = conn.execute("SELECT count(*) FROM chunks_fts").fetchone()[0]
        print(f"  FTS rebuilt: {n_fts} rows", flush=True)
    else:
        print(f"  FTS mirror in sync ({n_fts} rows)", flush=True)

    if faiss_index is not None:
        faiss.write_index(faiss_index, args.faiss)
        print(f"FAISS index: {faiss_index.ntotal} vectors -> {args.faiss}")

    total = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    nbooks = conn.execute("SELECT count(*) FROM books").fetchone()[0]
    conn.close()
    elapsed = time.time() - started
    print(f"\nDone. {done} books indexed, {failed} failed, {skipped} skipped, {elapsed/60:.0f} min.")
    print(f"Index: {nbooks} books, {total:,} chunks -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
