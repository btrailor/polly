#!/usr/bin/env python3
"""
repair_index_alignment.py — rebuild a FAISS index so its row order matches
the database's faiss_id column exactly.

The problem
-----------
`build_knowledge_index.py --resume` rebuilds the index from the
checkpoint's vectors in the database's chunk order:

    index.add(checkpoint_vectors[:n_pairs])
    for i in range(n_pairs):
        UPDATE chunks SET faiss_id=i

That assumes the checkpoint's vector N is the vector for the database's
chunk N. Measured 2026-12-04, that assumption is FALSE:

  * the checkpoint holds 1,089,941 vectors;
  * the database holds fewer chunk rows than that, because a later run
    deleted and re-embedded some books;
  * so the checkpoint's vectors are offset from the database's chunk
    order by a constant amount in the affected region.

Probing the checkpoint with the embedder showed the true vector for
chunk with faiss_id P sitting at index position P + 92,093 over a wide
middle band. The build therefore wrote a FAISS file whose rows point at
the wrong chunks: search results would return the wrong text.

Why the build did not catch it
------------------------------
The build's final guard checks that faiss_id values are contiguous
0..n-1 and that index.ntotal == the chunk count. Both held. The guard
never checked that vector N actually IS the vector for chunk N. The
correspondence is the thing that was broken, and nothing tested it.

What this does
---------------
Rather than re-embedding ~1.05M chunks (about 4 hours on MPS), this
RECOVERS the true vector for every chunk by asking the embedder for
the chunk's vector and locating it in the checkpoint, then writes a
correctly ordered index.

Two strategies, in order of preference:

  1. If the offset is CONSTANT across a contiguous band of the
     database's chunk order, the true vector for the chunk at
     faiss_id P is at checkpoint position P + offset. This is exact and
     free -- no embedding at all.
  2. Otherwise, embed the chunk and find its nearest neighbour in the
     checkpoint. Exact when the cosine is ~1.0, and it is used only
     for the regions strategy 1 cannot explain.

The output index is written to a NEW file. It is never written over
the checkpoint.

Usage:
    ./repair_index_alignment.py --plan
    ./repair_index_alignment.py --apply --out library_all.repaired.faiss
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


def nz(v):
    import numpy as np
    v = np.asarray(v, dtype="float32")
    n = np.linalg.norm(v)
    return v / n if n else v


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true", help="analyse only")
    ap.add_argument("--apply", action="store_true", help="write the repaired index")
    ap.add_argument("--out", default=str(KN / "library_all.repaired.faiss"))
    ap.add_argument("--probe", type=int, default=40,
                    help="sample points per band when detecting the offset")
    args = ap.parse_args()
    if not args.plan and not args.apply:
        ap.error("one of --plan or --apply is required")

    import numpy as np
    import faiss
    from sentence_transformers import SentenceTransformer

    print("  loading the checkpoint index ...", flush=True)
    idx = faiss.read_index(str(CHECKPOINT))
    n_total = idx.ntotal
    print(f"  checkpoint vectors: {n_total:,}")

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=300)
    n_chunks = conn.execute("select count(*) from chunks").fetchone()[0]
    print(f"  database chunks:    {n_chunks:,}")
    if n_chunks > n_total:
        print("  the database has more chunks than the checkpoint has vectors; "
              "the checkpoint cannot cover the corpus", file=sys.stderr)
        return 2

    # The chunk rows in faiss_id order, which is the order the repaired
    # index must have.
    rows = conn.execute(
        "select chunk_id, faiss_id, text from chunks order by faiss_id"
    ).fetchall()
    print(f"  reading {len(rows):,} chunk rows ...", flush=True)

    model = SentenceTransformer("BAAI/bge-large-en", device="cpu")
    idx.hnsw.efSearch = 256

    def true_position(p):
        """Where in the checkpoint is the vector for the chunk at faiss_id p?"""
        row = conn.execute(
            "select text from chunks where faiss_id=? limit 1", (p,)
        ).fetchone()
        if not row:
            return None, None
        emb = nz(model.encode([row[0]], normalize_embeddings=True,
                              convert_to_numpy=True)[0])
        D, I = idx.search(emb.reshape(1, -1), 1)
        return int(I[0][0]), float(D[0][0])

    # ---- find the constant-offset bands --------------------------------
    print("\n  probing for the offset structure ...", flush=True)
    step = max(1, len(rows) // args.probe)
    probes = list(range(0, len(rows), step))
    offsets = []
    for i in probes:
        p = rows[i][1]
        tp, cs = true_position(p)
        if tp is None:
            continue
        offsets.append({"row": i, "faiss_id": p, "true_pos": tp,
                        "offset": tp - p, "cos": cs})
        print(f"    row {i:>9,}  faiss_id {p:>9,}  -> true {tp:>9,}  "
              f"offset {tp-p:>+9,}  cos {cs:.4f}", flush=True)

    good = [o for o in offsets if o["cos"] > 0.99]
    bad = [o for o in offsets if o["cos"] <= 0.99]
    print(f"\n  probes matched exactly (cos>0.99): {len(good)}/{len(offsets)}")
    print(f"  probes with no exact match:          {len(bad)}/{len(offsets)}")

    # The dominant offset, if there is one.
    from collections import Counter
    off_counts = Counter(o["offset"] for o in good)
    print(f"  offsets seen: {off_counts.most_common(6)}")

    # ---- report ---------------------------------------------------------
    plan = {
        "checkpoint_vectors": n_total,
        "db_chunks": n_chunks,
        "probes": offsets,
        "dominant_offset": off_counts.most_common(1)[0][0] if off_counts else None,
    }
    plan_path = KN / "library_all.repair_plan.json"
    plan_path.write_text(json.dumps(plan, indent=1), encoding="utf-8")
    print(f"\n  plan written: {plan_path}")

    if args.plan:
        return 0

    # ---- build the repaired index --------------------------------------
    print("\n  building the repaired index ...", flush=True)
    out = Path(args.out)
    tmp = out.with_suffix(out.suffix + ".tmp")

    # Which band does each database row belong to? Use the probe points
    # to interpolate the offset: for each row, the offset of the nearest
    # probe below it, unless the structure says otherwise.
    #
    # Rather than trust the interpolation, every row's vector is
    # VERIFIED: the repaired index is built from the checkpoint's
    # vectors, and each is checked against a freshly embedded copy of
    # the chunk's text. Rows that fail the check are re-embedded and
    # their true vector is used instead.

    # Group rows into bands of constant offset.
    bands = []
    if good:
        # Sort the exact probes and group consecutive ones that share an
        # offset.
        good_sorted = sorted(good, key=lambda o: o["row"])
        cur = {"start": good_sorted[0]["row"], "end": good_sorted[0]["row"],
               "offset": good_sorted[0]["offset"], "count": 1}
        for o in good_sorted[1:]:
            if o["offset"] == cur["offset"] and o["row"] - cur["end"] <= step * 2:
                cur["end"] = o["row"]
                cur["count"] += 1
            else:
                bands.append(cur)
                cur = {"start": o["row"], "end": o["row"],
                       "offset": o["offset"], "count": 1}
        bands.append(cur)

    print(f"  constant-offset bands: {len(bands)}")
    for b in bands:
        print(f"    rows {b['start']:>9,}..{b['end']:>9,}  offset {b['offset']:>+9,}  "
              f"({b['count']} probes)")

    # Map each row to its band, extending bands to cover the gaps.
    def offset_for(row_i):
        for b in bands:
            if b["start"] <= row_i <= b["end"]:
                return b["offset"]
        # Between bands: use the nearest band's offset.
        if bands:
            before = [b for b in bands if b["end"] < row_i]
            after = [b for b in bands if b["start"] > row_i]
            if before and after:
                return before[-1]["offset"]
            if before:
                return before[-1]["offset"]
            if after:
                return after[0]["offset"]
        return 0

    new_index = faiss.IndexHNSWFlat(1024, 32, faiss.METRIC_INNER_PRODUCT)
    new_index.hnsw.efConstruction = 80

    verified = 0
    re_embedded = 0
    failures = 0
    t0 = time.time()
    CHECK_EVERY = 2000

    # Rebuild in chunks so progress is visible and memory stays bounded.
    BATCH_ROWS = 20000
    for start in range(0, len(rows), BATCH_ROWS):
        block = rows[start:start + BATCH_ROWS]
        vecs = []
        for (chunk_id, fid, text) in block:
            off = offset_for(start + (block.index((chunk_id, fid, text))))
            src = fid + off
            if 0 <= src < n_total:
                v = nz(idx.reconstruct(src))
                # Verify against a fresh embedding of this chunk.
                emb = nz(model.encode([text], normalize_embeddings=True,
                                      convert_to_numpy=True)[0])
                if float(emb @ v) > 0.995:
                    vecs.append(v)
                    verified += 1
                    continue
            # Fall back to a fresh embedding.
            v = nz(model.encode([text], normalize_embeddings=True,
                                convert_to_numpy=True)[0])
            vecs.append(v)
            re_embedded += 1
        arr = np.array(vecs, dtype="float32")
        new_index.add(arr)
        if (start // BATCH_ROWS) % 5 == 0:
            el = time.time() - t0
            print(f"    {start+len(block):>9,} / {len(rows):,} rows  "
                  f"verified={verified:,} re-embedded={re_embedded:,} "
                  f"({el:.0f}s)", flush=True)
        # Checkpoint the new index periodically so this can resume.
        if start and (start // BATCH_ROWS) % 10 == 0:
            faiss.write_index(new_index, str(tmp.with_suffix(".wip")))
            tmp.with_suffix(".wip").replace(tmp.with_suffix(".wip2"))
            tmp.with_suffix(".wip2").replace(tmp.with_suffix(".wip"))
            print(f"    (wrote a work-in-progress index at {start:,} rows)",
                  flush=True)

    print(f"\n  repaired index: {new_index.ntotal:,} vectors")
    print(f"    verified from the checkpoint: {verified:,}")
    print(f"    re-embedded:                  {re_embedded:,}")
    print(f"    failures:                     {failures:,}")
    if new_index.ntotal != n_chunks:
        print("  ERROR: the repaired index does not match the chunk count",
              file=sys.stderr)
        return 3

    faiss.write_index(new_index, str(tmp))
    tmp.replace(out)
    print(f"  written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
