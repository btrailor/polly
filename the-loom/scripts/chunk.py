#!/usr/bin/env python3
"""
The Loom — Phase 1 chunking.
Reads full.txt from each extracted book and writes chunks to chunks.jsonl.
Idempotent: skips books whose chunks.jsonl already has content.
"""

import argparse
import json
import re
from pathlib import Path

LOCAL_INDEX = Path(__file__).resolve().parent.parent / "index"
LOCAL_EXTRACTED = LOCAL_INDEX / "extracted"

TARGET_WORDS = 750  # ~1000 tokens heuristic
OVERLAP_WORDS = 150  # ~200 tokens heuristic


def split_text_into_paragraphs(text: str) -> list[str]:
    # PDFs often have form-feed page breaks; treat them as paragraph breaks.
    text = text.replace("\x0c", "\n\n")
    # Also replace any remaining single \r or \r\n with \n.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Split on blank lines (two or more newlines).
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    # Filter tiny noise paragraphs that are just line numbers / page numbers / short artifacts.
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

    current_parts: list[str] = []
    current_words = 0

    for para in paragraphs:
        pw = len(para.split())

        # If adding this paragraph exceeds target and we have content, flush first.
        if current_parts and current_words + pw > TARGET_WORDS:
            _emit_chunk(chunks, book_id, meta, current_parts, start_offset, chunk_index)
            chunk_index += 1
            chunk_text = "\n\n".join(current_parts)
            start_offset += len(chunk_text)
            # Set overlap from the tail of what we just emitted.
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
            # Adjust start_offset back by the overlap text length.
            if current_parts:
                start_offset -= len("\n\n".join(current_parts))

        # Now add the paragraph. If it alone exceeds target, it becomes its own chunk.
        if not current_parts and pw > TARGET_WORDS:
            _emit_chunk(chunks, book_id, meta, [para], start_offset, chunk_index)
            chunk_index += 1
            start_offset += len(para)
            current_parts = []
            current_words = 0
        else:
            current_parts.append(para)
            current_words += pw

    # Flush remainder.
    if current_parts and current_words >= 50:
        _emit_chunk(chunks, book_id, meta, current_parts, start_offset, chunk_index)

    return chunks


def _emit_chunk(chunks: list, book_id: str, meta: dict, parts: list[str], start_offset: int, chunk_index: int):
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


def chunk_book_dir(book_dir: Path) -> tuple[int, int]:
    meta_path = book_dir / "meta.json"
    text_path = book_dir / "full.txt"
    chunks_path = book_dir / "chunks.jsonl"
    if not meta_path.exists() or not text_path.exists():
        return 0, 0

    # If already chunked, skip.
    if chunks_path.exists() and chunks_path.stat().st_size > 0:
        return 0, 1

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    text = text_path.read_text(encoding="utf-8")
    chunks = chunk_book(book_dir.name, meta, text)

    if chunks:
        chunks_path.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks) + "\n", encoding="utf-8")
        return len(chunks), 0
    return 0, 0


def main():
    parser = argparse.ArgumentParser(description="Chunk extracted books for The Loom")
    parser.add_argument("--limit", type=int, default=0, help="Only process N books (0 = all)")
    args = parser.parse_args()

    book_dirs = sorted([d for d in LOCAL_EXTRACTED.iterdir() if d.is_dir()])
    if args.limit:
        book_dirs = book_dirs[: args.limit]

    total_new = 0
    total_skipped = 0
    for idx, book_dir in enumerate(book_dirs):
        new, skipped = chunk_book_dir(book_dir)
        total_new += new
        total_skipped += skipped
        if new:
            print(f"[chunked] {book_dir.name}: +{new} chunks", flush=True)
        elif skipped:
            pass  # silent skip
        else:
            print(f"[empty] {book_dir.name}: no chunks", flush=True)
        if (idx + 1) % 10 == 0:
            print(f"  ... processed {idx + 1}/{len(book_dirs)} books", flush=True)

    print(f"\nDone. New chunks: {total_new}; skipped: {total_skipped}")


if __name__ == "__main__":
    main()
