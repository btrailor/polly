#!/usr/bin/env python3
"""
analyze_checkpoint_layout.py -- work out how the checkpoint's vectors map
onto the database's chunk rows.

Why
---
The resume path in build_knowledge_index.py rebuilds the FAISS index from
the checkpoint's vectors in the database's chunk order. That assumes the
checkpoint's vector N is the vector for the database's chunk N. Measured
2026-12-04, that assumption is false: the checkpoint and the database
disagree, and the build's final guard (which only checks that faiss_id
values are contiguous) does not catch it.

This script finds the TRUE position of each book's vectors inside the
checkpoint, so the index can be repaired in minutes instead of
re-embedding the whole corpus.

Method
------
1. Embed one chunk per book and locate it in the checkpoint with a
   FAISS search. That gives the book's base position.
2. Verify that the book's chunks are CONTIGUOUS in the checkpoint by
   embedding a few more chunks per book and checking that they land at
   base + chunk_index.
3. Report the fraction of books for which contiguity holds.

A book whose chunks are contiguous can be mapped by arithmetic. A book
whose chunks are NOT contiguous must be located chunk by chunk.

Usage:
    ./analyze_checkpoint_layout.py --out layout.json
"""

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

KN = Path.home() / ".openclaw/skills/knowledge"
DB_PATH = KN / "library_all.db"
CHECKPOINT = KN / "library_all.faiss.partial"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(KN / "library_all.layout.json"))
    ap.add_argument("--samples", type=int, default=3,
                    help="extra chunks per book used to verify contiguity")
    args = ap.parse_args()

    import numpy as np
    import faiss
    from sentence_transformers import SentenceTransformer

    print("  loading the checkpoint ...", flush=True)
    idx = faiss.read_index(str(CHECKPOINT))
    n_total = idx.ntotal
    idx.hnsw.efSearch = 256
    print(f"  checkpoint vectors: {n_total:,}")

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=300)

    # Every book that has chunks, with its chunk rows in chunk_index order.
    books = conn.execute("""
        SELECT note_id, count(*), min(faiss_id), max(faiss_id)
        FROM chunks GROUP BY note_id ORDER BY min(faiss_id)
    """).fetchall()
    print(f"  books with chunks: {len(books):,}")

    # The chunk rows of every book, fetched in one pass.
    rows = conn.execute("""
        SELECT note_id, chunk_index, faiss_id, text
        FROM chunks ORDER BY note_id, chunk_index
    """).fetchall()
    by_book = {}
    for note_id, ci, fid, text in rows:
        by_book.setdefault(note_id, []).append((ci, fid, text))
    print(f"  chunk rows: {len(rows):,}")

    # Books whose faiss_ids are NOT consecutive: these were re-inserted
    # after the index rebuild, so their ids sit at the end of the range.
    non_contig = sum(1 for nid, n, lo, hi in books if hi - lo + 1 != n)
    print(f"  books whose faiss_id block is not consecutive: {non_contig:,}")

    model = SentenceTransformer("BAAI/bge-large-en", device="cpu")

    def locate(texts):
        embs = model.encode(texts, normalize_embeddings=True,
                            convert_to_numpy=True)
        embs = embs / np.linalg.norm(embs, axis=1, keepdims=True)
        D, I = idx.search(embs, 1)
        return I[:, 0], D[:, 0]

    t0 = time.time()
    layout = {}
    contiguous = 0
    not_contiguous = 0
    unresolved = 0
    batch_n = 200

    note_ids = [b[0] for b in books]
    for start in range(0, len(note_ids), batch_n):
        block = note_ids[start:start + batch_n]
        # One query per book: its FIRST chunk.
        firsts = [by_book[n][0] for n in block]
        pos, cos = locate([f[2] for f in firsts])
        for n, p, cc, (ci, fid, text) in zip(block, pos, cos, firsts):
            base = int(p)
            entry = {"base": base, "cos": float(cc), "n": len(by_book[n]),
                     "contiguous": None}
            if cc <= 0.99:
                entry["contiguous"] = False
                unresolved += 1
                layout[str(n)] = entry
                continue
            # Verify contiguity with a few more chunks of this book.
            blist = by_book[n]
            picks = sorted({0, len(blist) // 2, len(blist) - 1})
            picks = [p_ for p_ in picks if p_ < len(blist)]
            q = [blist[p_][2] for p_ in picks]
            if q:
                p2, c2 = locate(q)
                ok = True
                for p_, pp, cc2 in zip(picks, p2, c2):
                    if cc2 <= 0.99 or int(pp) != base + p_:
                        ok = False
                        break
                entry["contiguous"] = ok
            if entry["contiguous"]:
                contiguous += 1
            else:
                not_contiguous += 1
            layout[str(n)] = entry
        if (start // batch_n) % 5 == 0:
            el = time.time() - t0
            print(f"    {start+len(block):>7,} / {len(note_ids):,} books  "
                  f"contiguous={contiguous:,} not={not_contiguous:,} "
                  f"unresolved={unresolved:,}  ({el:.0f}s)", flush=True)

    total = len(note_ids)
    print(f"\n  contiguous books:    {contiguous:,}/{total:,}")
    print(f"  not contiguous:      {not_contiguous:,}")
    print(f"  unresolved (no hit): {unresolved:,}")

    out = Path(args.out)
    out.write_text(json.dumps(layout, indent=0), encoding="utf-8")
    print(f"  layout written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
