#!/usr/bin/env python3
"""
recover_checkpoint_layout.py -- work out where each book's vectors live
inside the checkpoint, so a misaligned index can be repaired instead of
rebuilt.

Why
---
build_knowledge_index.py --resume rebuilds the FAISS index by adding the
checkpoint's vectors in the database's chunk order. That assumes the
checkpoint's vector N belongs to the database's chunk N.

Measured 2026-12-04, that assumption is false. The checkpoint holds
1,089,941 vectors; the database holds fewer chunk rows, because a later
run deleted and re-embedded some books. The result was an index whose
faiss_id values were perfectly contiguous -- so the build's own guard
passed -- while its vectors pointed at the wrong chunks.

The checkpoint's vectors are, however, all still there and still
correct. They are just in a different order than the database's chunk
rows.

Method
------
FAISS numbers vectors implicitly by add order, and a book's chunks are
added contiguously, so each book's vectors occupy a contiguous run in the
checkpoint. This finds that run:

  1. embed chunk 0, chunk 1 and the last chunk of every book;
  2. locate them in the checkpoint with a batched FAISS search;
  3. a book is CONTIGUOUS when its chunk 1 lands at base+1 and its last
     chunk lands at base+n-1.

Everything is batched: one embedding call per group and one search call
per group, rather than a search per book. A per-book search took over
two minutes for a few hundred books; this does all of them in minutes.

Usage:
    ./recover_checkpoint_layout.py            # analyse and report
    ./recover_checkpoint_layout.py --write    # also write a repaired checkpoint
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
    ap.add_argument("--device", default="mps")
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--write", action="store_true",
                    help="write a repaired checkpoint in the new format")
    ap.add_argument("--repaired", default=str(KN / "library_all.repaired.faiss"))
    args = ap.parse_args()

    import numpy as np
    import faiss
    from sentence_transformers import SentenceTransformer

    print("  loading the checkpoint ...", flush=True)
    idx = faiss.read_index(str(CHECKPOINT))
    n_total = idx.ntotal
    idx.hnsw.efSearch = 512
    print(f"  checkpoint vectors: {n_total:,}")

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=300)
    rows = conn.execute(
        "SELECT note_id, chunk_index, faiss_id, text FROM chunks "
        "ORDER BY note_id, chunk_index").fetchall()
    by_book = {}
    for note_id, ci, fid, text in rows:
        by_book.setdefault(note_id, []).append((ci, fid, text))
    print(f"  books with chunks: {len(by_book):,}   chunk rows: {len(rows):,}")

    model = SentenceTransformer("BAAI/bge-large-en", device=args.device)
    print(f"  embedder device: {args.device}", flush=True)

    def embed(texts):
        out = []
        for off in range(0, len(texts), args.batch):
            v = model.encode(texts[off:off + args.batch],
                             normalize_embeddings=True, convert_to_numpy=True)
            out.append(v)
        v = np.vstack(out)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    def search(embs):
        out_i = np.zeros((embs.shape[0], 8), dtype="int64")
        out_d = np.zeros((embs.shape[0], 8), dtype="float32")
        for off in range(0, embs.shape[0], 512):
            D, I = idx.search(embs[off:off + 512], 8)
            out_i[off:off + 512] = I
            out_d[off:off + 512] = D
        return out_i, out_d

    note_ids = sorted(by_book)
    picks = []
    for n in note_ids:
        blist = by_book[n]
        idxs = sorted({0, min(1, len(blist) - 1), len(blist) - 1})
        picks.append(idxs)

    t0 = time.time()
    print("  embedding the probe chunks ...", flush=True)
    flat = []
    for n, idxs in zip(note_ids, picks):
        for i in idxs:
            flat.append(by_book[n][i][2])
    print(f"    {len(flat):,} chunks to embed", flush=True)
    embs = embed(flat)
    print(f"    embedded in {time.time()-t0:.0f}s", flush=True)

    print("  locating them in the checkpoint ...", flush=True)
    t1 = time.time()
    I, D = search(embs)
    print(f"    searched in {time.time()-t1:.0f}s", flush=True)

    # Assemble per-book results.
    layout = {}
    contiguous = 0
    broken = 0
    unresolved = 0
    cursor = 0
    for bi, n in enumerate(note_ids):
        blist = by_book[n]
        idxs = picks[bi]
        base = None
        ok = True
        for i in idxs:
            slot = cursor + idxs.index(i)
            pos = int(I[slot][0])
            cos = float(D[slot][0])
            if cos <= 0.99:
                ok = False
                break
            if i == 0:
                base = pos
            elif base is not None and pos != base + i:
                ok = False
                break
        cursor += len(idxs)
        if base is None or not ok:
            unresolved += 1
            layout[str(n)] = {"base": -1, "n": len(blist), "ok": False}
        else:
            contiguous += 1
            layout[str(n)] = {"base": base, "n": len(blist), "ok": True}

    total = len(note_ids)
    print(f"\n  contiguous books: {contiguous:,}/{total:,}")
    print(f"  not contiguous:   {unresolved:,}")
    print(f"  elapsed: {time.time()-t0:.0f}s")

    out = Path(args.out)
    out.write_text(json.dumps(layout, indent=0), encoding="utf-8")
    print(f"  layout written: {out}")

    if not args.write:
        return 0

    if contiguous < total * 0.95:
        print("  too many books are not contiguous to repair reliably; "
              "rebuild instead", file=sys.stderr)
        return 2

    # ---- write the repaired checkpoint ---------------------------------
    print("\n  building the repaired checkpoint ...", flush=True)
    new_index = faiss.IndexHNSWFlat(1024, 32, faiss.METRIC_INNER_PRODUCT)
    new_index.hnsw.efConstruction = 80

    # The build script iterates books in (note_id, chunk_index) order and
    # assigns faiss_id from one running counter, so the repaired index
    # must be built in exactly that order.
    new_layout = {}
    new_base = 0
    vecs = []
    for n in note_ids:
        info = layout[str(n)]
        if not info["ok"]:
            continue
        src = info["base"]
        nb = info["n"]
        block = np.vstack([idx.reconstruct(src + i) for i in range(nb)])
        block = block / np.linalg.norm(block, axis=1, keepdims=True)
        vecs.append(block)
        new_layout[str(n)] = {"base": new_base, "n": nb}
        new_base += nb
    arr = np.vstack(vecs)
    print(f"    adding {arr.shape[0]:,} vectors ...", flush=True)
    new_index.add(arr)
    print(f"    repaired index: {new_index.ntotal:,} vectors", flush=True)

    if new_index.ntotal != new_base:
        print("  ERROR: the repaired index does not match the mapped chunks",
              file=sys.stderr)
        return 3

    rep = Path(args.repaired)
    tmp = rep.with_suffix(rep.suffix + ".tmp")
    faiss.write_index(new_index, str(tmp))
    tmp.replace(rep)
    print(f"  written: {rep}")

    # Write the new-format checkpoint metadata next to the old
    # checkpoint so the build script can resume from it.
    meta = json.loads((KN / "library_all.faiss.partial.json").read_text(
        encoding="utf-8"))
    meta["vectors"] = int(new_index.ntotal)
    meta["layout"] = new_layout
    meta["covered"] = sorted(meta.get("covered", []))
    (KN / "library_all.repaired.meta.json").write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(f"  metadata written: {KN / 'library_all.repaired.meta.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
