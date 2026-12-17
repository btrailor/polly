#!/usr/bin/env python3
"""
The Loom — Phase 1 embedding + SQLite index build.
Reads all chunks.jsonl files, embeds via local Ollama nomic-embed-text,
and writes to index/loom-rag.db.
Idempotent: skips chunks already present in DB.
"""

import argparse
import json
import struct
import time
from pathlib import Path

import numpy as np
import requests

LOCAL_INDEX = Path(__file__).resolve().parent.parent / "index"
DB_PATH = LOCAL_INDEX / "loom-rag.db"
# 2026-07-19: migrated off Ollama to a dedicated llama-server embedding
# instance (port 4212, 0.32GB resident, same nomic GGUF = identical vectors).
# Ollama's shared daemon was 500ing under RAM contention with big models.
OLLAMA_URL = "http://localhost:11434/v1/embeddings"
MODEL = "nomic-embed-text"
BATCH_SIZE = 24  # tuned for local Ollama throughput
DIM = 768


SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    book_id TEXT PRIMARY KEY,
    title TEXT,
    author TEXT,
    format TEXT,
    source_path TEXT,
    calibre_path TEXT,
    extracted_path TEXT,
    extraction_method TEXT,
    extraction_date TEXT,
    warnings TEXT
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    book_id TEXT REFERENCES books(book_id),
    title TEXT,
    author TEXT,
    chapter TEXT,
    chunk_index INTEGER,
    start_offset INTEGER,
    end_offset INTEGER,
    text TEXT,
    embedding BLOB,
    embedding_model TEXT,
    extraction_date TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text,
    title,
    author,
    chapter,
    content='chunks',
    content_rowid='rowid'
);

CREATE INDEX IF NOT EXISTS idx_chunks_book ON chunks(book_id);
"""


def init_db():
    LOCAL_INDEX.mkdir(parents=True, exist_ok=True)
    import sqlite3

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def list_chunk_files():
    extracted = LOCAL_INDEX / "extracted"
    return sorted(extracted.rglob("chunks.jsonl"))


def load_chunks(path: Path) -> list[dict]:
    chunks = []
    if not path.exists():
        # A directory under index/extracted/ that is not a book (e.g. the
        # "worldbuilding" container dir). Not an error — just no chunks.
        return chunks
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                chunks.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return chunks


def embed_batch(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    embeddings = []
    for text in texts:
        # Ollama nomic-embed-text has a context limit. Truncate to avoid 500s.
        # nomic-embed-text supports 8192 tokens; ~32 chars/token → ~260K chars, but
        # some chunks are so large they cause Ollama to error. Cap at 8000 chars.
        safe_text = text[:8000]
        payload = {"model": MODEL, "input": safe_text}
        for attempt in range(3):
            try:
                resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
                resp.raise_for_status()
                emb = resp.json()["data"][0]["embedding"]
                embeddings.append(emb)
                break
            except Exception as e:
                if attempt == 2:
                    raise RuntimeError(f"llama-server embedding failed after retries: {e}")
                time.sleep(1)
    return embeddings


def pack_embedding(vec: list[float]) -> bytes:
    arr = np.asarray(vec, dtype=np.float32)
    return arr.astype(np.float32).tobytes()


def unpack_embedding(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def load_book_meta(book_dir: Path) -> dict:
    p = book_dir / "meta.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def embed_book(book_dir: Path, conn) -> tuple[int, int]:
    import sqlite3

    meta = load_book_meta(book_dir)
    book_id = str(meta.get("book_id", book_dir.name))
    # Not a book: container dirs (e.g. "worldbuilding") have no meta.json.
    if not meta:
        return 0, 0
    chunks = load_chunks(book_dir / "chunks.jsonl")
    if not chunks:
        return 0, 0

    cur = conn.cursor()
    cur.execute("SELECT book_id FROM books WHERE book_id=?", (book_id,))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO books VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                book_id,
                meta.get("title"),
                meta.get("author"),
                meta.get("format"),
                meta.get("source_path"),
                meta.get("calibre_path"),
                meta.get("extracted_path"),
                meta.get("extraction_method"),
                meta.get("extraction_date"),
                meta.get("warnings"),
            ),
        )

    # Skip chunks already in DB
    cur.execute("SELECT chunk_id FROM chunks WHERE book_id=?", (book_id,))
    existing_ids = {r[0] for r in cur.fetchall()}
    to_embed = [c for c in chunks if c["chunk_id"] not in existing_ids]
    if not to_embed:
        return 0, len(chunks)

    inserted = 0
    for i in range(0, len(to_embed), BATCH_SIZE):
        batch = to_embed[i : i + BATCH_SIZE]
        texts = [c["text"] for c in batch]
        try:
            embs = embed_batch(texts)
        except Exception as e:
            print(f"[embed fail] book {book_id} batch {i}: {e}")
            continue
        for c, emb in zip(batch, embs):
            blob = pack_embedding(emb)
            cur.execute(
                "INSERT INTO chunks (chunk_id, book_id, title, author, chapter, chunk_index, start_offset, end_offset, text, embedding, embedding_model, extraction_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    c["chunk_id"],
                    book_id,
                    c.get("title"),
                    c.get("author"),
                    c.get("chapter"),
                    c.get("chunk_index"),
                    c.get("start_offset"),
                    c.get("end_offset"),
                    c.get("text"),
                    blob,
                    MODEL,
                    meta.get("extraction_date"),
                ),
            )
            inserted += 1
        conn.commit()
    return inserted, len(chunks)


def main():
    parser = argparse.ArgumentParser(description="Embed chunks for The Loom")
    parser.add_argument("--limit", type=int, default=0, help="Only process N books (0 = all)")
    parser.add_argument("--book-id", type=str, default="", help="Only process a single book id")
    args = parser.parse_args()

    init_db()
    import sqlite3

    conn = sqlite3.connect(DB_PATH)

    book_dirs = sorted([d for d in (LOCAL_INDEX / "extracted").iterdir() if d.is_dir()])
    if args.book_id:
        book_dirs = [d for d in book_dirs if d.name == args.book_id]
    if args.limit:
        book_dirs = book_dirs[: args.limit]

    total_inserted = 0
    total_chunks = 0
    start = time.time()
    for idx, book_dir in enumerate(book_dirs):
        try:
            inserted, nchunks = embed_book(book_dir, conn)
            total_inserted += inserted
            total_chunks += nchunks
            if inserted:
                print(f"[embedded] {book_dir.name}: +{inserted}/{nchunks} chunks", flush=True)
        except Exception as e:
            print(f"[fail] {book_dir.name}: {e}", flush=True)
        if (idx + 1) % 10 == 0:
            elapsed = time.time() - start
            print(f"  ... {idx+1}/{len(book_dirs)} books, {total_inserted} chunks, {elapsed:.0f}s elapsed", flush=True)

    conn.close()
    elapsed = time.time() - start
    print(f"\nDone. Inserted {total_inserted} new chunks; total indexed {total_chunks}; elapsed {elapsed:.1f}s")


if __name__ == "__main__":
    main()
