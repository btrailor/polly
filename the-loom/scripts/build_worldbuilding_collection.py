#!/usr/bin/env python3
"""
Worldbuilding Suite — Phase 1: Bridge extracted worldbuilding books into
the Polly Knowledge Skill as a new `worldbuilding` collection.

Reads extracted texts from the Loom's worldbuilding extraction directory,
chunks them (750-word target, 150-word overlap — same as chunk.py),
embeds with BAAI/bge-large-en via sentence-transformers (1024-dim),
and writes to worldbuilding.db + worldbuilding.faiss using GraphStore + FaissIndex.

Pattern follows loom_bridge.py but reads from local extraction dirs
instead of the Loom SQLite DB.
"""

import json
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Knowledge Skill source for GraphStore + FaissIndex + embedder
KNOWLEDGE_SRC = Path.home() / ".openclaw/skills/knowledge/src"
sys.path.insert(0, str(KNOWLEDGE_SRC))

from graph_store import GraphStore
from embedder import FaissIndex, EMBEDDING_DIM, embed_texts, load_model

# Paths
EXTRACTION_DIR = (
    Path.home()
    / ".openclaw/workspace/projects/the-loom/index/extracted/worldbuilding"
)
OUTPUT_DIR = Path.home() / ".openclaw/skills/knowledge"
COLLECTION = "worldbuilding"

# Chunking parameters (same as chunk.py)
TARGET_WORDS = 750
OVERLAP_WORDS = 150
BATCH_SIZE = 32


# ---------------------------------------------------------------------------
# Chunking (adapted from chunk.py)
# ---------------------------------------------------------------------------

def split_text_into_paragraphs(text: str) -> list[str]:
    text = text.replace("\x0c", "\n\n")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    return [p for p in paras if len(p.split()) > 3 and any(c.isalpha() for c in p)]


def find_chapter_for_offset(offset: int, chapters: list[dict]) -> str:
    for ch in chapters:
        if ch["start_offset"] <= offset < ch["end_offset"]:
            return ch.get("title") or ""
    if chapters:
        last = chapters[-1]
        if offset >= last["start_offset"]:
            return last.get("title") or ""
    return ""


def chunk_book(book_id: str, meta: dict, text: str) -> list[dict]:
    chunks = []
    chunk_index = 0
    start_offset = 0
    paragraphs = split_text_into_paragraphs(text)
    if not paragraphs:
        return chunks

    current_parts = []
    current_words = 0

    for para in paragraphs:
        pw = len(para.split())

        if current_parts and current_words + pw > TARGET_WORDS:
            _emit_chunk(chunks, book_id, meta, current_parts, start_offset, chunk_index)
            chunk_index += 1
            chunk_text = "\n\n".join(current_parts)
            start_offset += len(chunk_text)
            # Overlap
            overlap_parts = []
            overlap_wc = 0
            for part in reversed(current_parts):
                w = len(part.split())
                if overlap_wc + w > OVERLAP_WORDS and overlap_parts:
                    break
                overlap_parts.insert(0, part)
                overlap_wc += w
            current_parts = overlap_parts
            current_words = overlap_wc
            if current_parts:
                start_offset -= len("\n\n".join(current_parts))

        if not current_parts and pw > TARGET_WORDS:
            _emit_chunk(chunks, book_id, meta, [para], start_offset, chunk_index)
            chunk_index += 1
            start_offset += len(para)
            current_parts = []
            current_words = 0
        else:
            current_parts.append(para)
            current_words += pw

    if current_parts and current_words >= 50:
        _emit_chunk(chunks, book_id, meta, current_parts, start_offset, chunk_index)

    return chunks


def _emit_chunk(chunks, book_id, meta, parts, start_offset, chunk_index):
    chunk_text = "\n\n".join(parts)
    end_offset = start_offset + len(chunk_text)
    ch_title = find_chapter_for_offset(start_offset, meta.get("chapters", []))
    chunks.append({
        "chunk_id": f"{book_id}_{chunk_index:06d}",
        "book_id": book_id,
        "title": meta.get("title", ""),
        "author": meta.get("author", ""),
        "chapter": ch_title,
        "chunk_index": chunk_index,
        "start_offset": start_offset,
        "end_offset": end_offset,
        "text": chunk_text,
    })


# ---------------------------------------------------------------------------
# Indexing
# ---------------------------------------------------------------------------

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def build_collection():
    db_path = OUTPUT_DIR / f"{COLLECTION}.db"
    faiss_path = OUTPUT_DIR / f"{COLLECTION}.faiss"

    # Remove existing if rebuilding
    if db_path.exists():
        db_path.unlink()
    if faiss_path.exists():
        faiss_path.unlink()

    store = GraphStore(str(db_path))
    faiss_index = FaissIndex(str(faiss_path))
    faiss_index.build_new()

    # Load embedding model
    print("[embed] Loading BAAI/bge-large-en via sentence-transformers...")
    model = load_model()
    print("[embed] Model loaded.")

    # Find all extracted book directories
    book_dirs = sorted(
        [d for d in EXTRACTION_DIR.iterdir() if d.is_dir() and (d / "meta.json").exists()]
    )
    print(f"\nFound {len(book_dirs)} extracted books")

    total_chunks = 0
    total_embedded = 0
    all_texts = []
    all_chunk_metas = []

    # Phase 1: chunk all books
    for book_dir in book_dirs:
        meta = json.loads((book_dir / "meta.json").read_text(encoding="utf-8"))
        text = (book_dir / "full.txt").read_text(encoding="utf-8")
        book_id = meta["book_id"]
        chunks = chunk_book(book_id, meta, text)
        print(f"  [chunk] {book_id}: {len(chunks)} chunks ({meta.get('word_count', 0):,} words)")

        for chunk in chunks:
            all_texts.append(chunk["text"])
            all_chunk_metas.append(chunk)
            total_chunks += 1

    print(f"\nTotal chunks: {total_chunks}")

    # Phase 2: embed all chunks
    print(f"\n[embed] Embedding {total_chunks} chunks in batches of {BATCH_SIZE}...")
    t_start = time.time()

    # Embed in batches
    all_embeddings = []
    for i in range(0, len(all_texts), BATCH_SIZE):
        batch = all_texts[i : i + BATCH_SIZE]
        embs = embed_texts(model, batch, batch_size=BATCH_SIZE)
        all_embeddings.append(embs)
        embedded = min(i + BATCH_SIZE, len(all_texts))
        elapsed = time.time() - t_start
        print(
            f"  [embed] {embedded}/{total_chunks} chunks ({embedded/total_chunks*100:.1f}%) — {elapsed:.0f}s elapsed",
            flush=True,
        )

    import numpy as np
    all_embeddings_arr = np.vstack(all_embeddings)
    total_embedded = all_embeddings_arr.shape[0]
    print(f"[embed] Done. {total_embedded} embeddings, dim={all_embeddings_arr.shape[1]}")

    # Phase 3: add to FAISS
    print("\n[faiss] Adding vectors to FAISS index...")
    faiss_ids = faiss_index.add(all_embeddings_arr)
    faiss_index.save()
    print(f"[faiss] Saved {faiss_index.ntotal} vectors to {faiss_path}")

    # Phase 4: write to GraphStore
    print("\n[sqlite] Writing notes and chunks to GraphStore...")
    cursor = 0
    for book_dir in book_dirs:
        meta = json.loads((book_dir / "meta.json").read_text(encoding="utf-8"))
        book_id = meta["book_id"]
        book_chunks = [c for c in all_chunk_metas if c["book_id"] == book_id]

        if not book_chunks:
            continue

        # Create a synthetic note for the book
        note_data = {
            "rel_path": f"worldbuilding/{book_id}.md",
            "title": meta.get("title", book_id),
            "domain": "worldbuilding",
            "maturity": "mature",
            "tags": json.dumps(["worldbuilding", "ebook", "loom"]),
            "aliases": json.dumps([]),
            "created": now_iso(),
            "modified": now_iso(),
        }

        note_id = store.upsert_note(
            note_data["rel_path"],
            note_data,
            mtime=time.time(),
            chunk_count=len(book_chunks),
        )
        store.delete_chunks_for_note(note_id)

        for chunk in book_chunks:
            chunk_record = {
                "chunk_id": str(uuid.uuid4()),
                "chunk_index": chunk["chunk_index"],
                "section": chunk.get("chapter") or "",
                "chapter": chunk.get("chapter"),
                "author": chunk.get("author"),
                "heading": chunk.get("chapter") or "",
                "level": 1,
                "section_path": "",
                "text": chunk["text"],
                "token_estimate": len(chunk["text"].split()),
            }
            store.insert_chunk(note_id, chunk_record, faiss_ids[cursor])
            cursor += 1

    store.close()
    elapsed = time.time() - t_start
    print(f"\nDone. Collection '{COLLECTION}': {total_chunks} chunks, {total_embedded} vectors, {elapsed:.1f}s")

    # Return stats
    return {
        "collection": COLLECTION,
        "notes": len(book_dirs),
        "chunks": total_chunks,
        "vectors": total_embedded,
        "dimensions": EMBEDDING_DIM,
        "db_path": str(db_path),
        "faiss_path": str(faiss_path),
        "elapsed_seconds": elapsed,
    }


if __name__ == "__main__":
    stats = build_collection()

    # Update collections.json
    collections_path = OUTPUT_DIR / "collections.json"
    existing = json.loads(collections_path.read_text(encoding="utf-8"))

    # Add worldbuilding to collections
    if "worldbuilding" not in existing.get("collections", {}):
        existing["collections"]["worldbuilding"] = [
            str(EXTRACTION_DIR)
        ]

    # Update or add stats
    stats_list = existing.get("stats", [])
    stats_list = [s for s in stats_list if s.get("collection") != "worldbuilding"]
    stats_list.append({
        "collection": "worldbuilding",
        "notes": stats["notes"],
        "chunks": stats["chunks"],
        "vectors": stats["vectors"],
        "db_path": stats["db_path"],
        "faiss_path": stats["faiss_path"],
    })
    existing["stats"] = stats_list
    existing["built_at"] = datetime.now(timezone.utc).isoformat()

    collections_path.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n[collections.json] Updated with worldbuilding collection")