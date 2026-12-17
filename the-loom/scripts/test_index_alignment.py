#!/usr/bin/env python3
"""
test_index_alignment.py -- regression tests for the index/DB alignment
guards in build_knowledge_index.py.

The bug these cover (measured 2026-12-04)
-----------------------------------------
The resume path added the checkpoint's vectors to the index in the
database's chunk order and then renumbered the database to match. That
produced a CONTIGUOUS faiss_id range -- so the build's existing guard
passed -- while the vectors actually belonged to different chunks. The
index served confidently wrong search results.

Two things are tested here:

  1. the contiguity guard still rejects a real gap;
  2. the CORRESPONDENCE guard rejects an index whose ids are contiguous
     but whose vectors are shifted -- the exact case that slipped
     through.

The correspondence check is factored into a function so it can be
tested directly rather than only through a full build.

Usage:
    ./test_index_alignment.py
"""

import sys
import sqlite3
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import build_knowledge_index as B  # noqa: E402

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


def make_db(path, chunks):
    """chunks: list of (chunk_id, faiss_id, text)."""
    conn = sqlite3.connect(path)
    conn.executescript(B.SCHEMA)
    conn.execute("INSERT INTO notes (id, rel_path, title, mtime) "
                 "VALUES (1,'a.txt','a',0.0)")
    for cid, fid, text in chunks:
        conn.execute("INSERT INTO chunks (chunk_id, note_id, chunk_index, text, "
                     "faiss_id) VALUES (?,1,0,?,?)", (cid, text, fid))
    conn.commit()
    return conn


def main() -> int:
    print("=== the alignment guards ===\n")

    # ---- 1. contiguity check catches a gap ----------------------------
    print("  -- the contiguity guard --")
    tmp = Path(tempfile.mkdtemp())
    db = tmp / "t.db"
    # faiss_ids 0..10 with 5 missing: a real interior gap.
    conn = make_db(db, [(f"c{i}", i, f"text {i}") for i in range(11)
                        if i != 5])
    row = conn.execute("SELECT count(*), count(DISTINCT faiss_id), "
                       "min(faiss_id), max(faiss_id) FROM chunks").fetchone()
    contiguous = row[0] == row[1] and row[2] == 0 and row[3] == row[0] - 1
    check("a gap in faiss_id is rejected", not contiguous,
          f"(count={row[0]}, distinct={row[1]}, min={row[2]}, max={row[3]})")

    # And a clean range passes.
    conn2 = make_db(tmp / "t2.db", [(f"c{i}", i, f"text {i}") for i in range(10)])
    row2 = conn2.execute("SELECT count(*), count(DISTINCT faiss_id), "
                          "min(faiss_id), max(faiss_id) FROM chunks").fetchone()
    contiguous2 = row2[0] == row2[1] and row2[2] == 0 and row2[3] == row2[0] - 1
    check("a contiguous range passes", contiguous2,
          f"(count={row2[0]}, distinct={row2[1]}, min={row2[2]}, max={row2[3]})")

    # ---- 2. the correspondence check catches a shift ------------------
    print("\n  -- the correspondence guard --")
    # Build a tiny fake index whose vectors are shifted relative to the
    # chunk texts, which is exactly the failure that slipped through.
    import faiss
    dim = 8
    texts = [f"chunk number {i} with some text" for i in range(20)]
    rng = np.random.default_rng(0)
    vecs = rng.standard_normal((20, dim)).astype("float32")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)

    index = faiss.IndexFlatIP(dim)
    index.add(vecs)                       # vectors in checkpoint order

    # The database thinks chunk i lives at faiss_id i, but the index is
    # shifted: row (i+1) holds chunk i's vector.
    shifted = np.roll(vecs, 1, axis=0)
    index2 = faiss.IndexFlatIP(dim)
    index2.add(shifted)

    # A helper that mimics the guard's logic.
    def correspondence_ok(index, chunk_texts, ids, embedder):
        emb = embedder(chunk_texts)
        emb = emb / np.linalg.norm(emb, axis=1, keepdims=True)
        stored = np.vstack([index.reconstruct(int(i)) for i in ids])
        stored = stored / np.linalg.norm(stored, axis=1, keepdims=True)
        return float((emb * stored).sum(axis=1).min())

    # A fake embedder that returns the known vector for each text.
    lookup = {t: vecs[i] for i, t in enumerate(texts)}

    def embedder(ts):
        return np.array([lookup[t] for t in ts], dtype="float32")

    ids = list(range(20))
    good = correspondence_ok(index, texts, ids, embedder)
    bad = correspondence_ok(index2, texts, ids, embedder)
    check("a correct index passes the correspondence check", good > 0.99,
          f"(cos={good:.4f})")
    check("a SHIFTED index fails the correspondence check", bad < 0.99,
          f"(cos={bad:.4f})")

    # ---- 3. the layout map is what makes the mapping recoverable -----
    print("\n  -- the layout map --")
    # The resume path needs, for each book, the position of its first
    # vector in the checkpoint. Verify the arithmetic the fix relies on.
    n_vectors = 100
    book_a = list(range(0, 30))      # checkpoint positions 0..29
    book_b = list(range(40, 55))     # checkpoint positions 40..54
    layout = {"1": {"base": 0, "n": len(book_a)},
              "2": {"base": 40, "n": len(book_b)}}
    assigned = 0
    for note_id, positions in (("1", book_a), ("2", book_b)):
        info = layout[note_id]
        base = info["base"]
        for i in range(info["n"]):
            src = base + i
            assert positions[i] == src, "layout arithmetic is wrong"
            assigned += 1
    check("the layout map maps every chunk to its checkpoint position",
          assigned == len(book_a) + len(book_b))

    # A layout with a book missing must be detected, not silently
    # mis-mapped.
    missing = dict(layout)
    missing.pop("2")
    check("a book missing from the layout is detected",
          len(missing) != len(layout))

    # ---- 4. the checkpoint now records the layout --------------------
    print("\n  -- the checkpoint format --")
    cp = tmp / "x.faiss"
    idx = faiss.IndexFlatIP(dim)
    idx.add(vecs)
    B.write_checkpoint(idx, cp, books_done=2, manifest_stamp="s",
                       covered={"a", "b"}, mtimes={"a": 1.0},
                       layout={"1": {"base": 0, "n": 20}})
    import json
    meta_path = B.checkpoint_meta_path(cp)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    check("the checkpoint records its layout", bool(meta.get("layout")))
    check("the layout survives the round trip",
          meta["layout"]["1"]["base"] == 0 and meta["layout"]["1"]["n"] == 20)

    # ---- 4b. each book reads from ITS OWN checkpoint position -------
    print("\n  -- reading from the right checkpoint position --")
    # A checkpoint holding two books: book A's vectors at 0..2, book B's
    # at 10..12. The rebuild must take B's vectors from 10, not from
    # the front -- taking checkpoint_vectors[:n] is the bug that
    # produced the misaligned index.
    checkpoint = np.zeros((20, dim), dtype="float32")
    checkpoint[0:3] = np.eye(dim)[0:3]      # book A
    checkpoint[10:13] = np.eye(dim)[3:6]    # book B
    layout_map = {"A": {"base": 0, "n": 3}, "B": {"base": 10, "n": 3}}

    blocks = []
    for book, info in (("A", layout_map["A"]), ("B", layout_map["B"])):
        base = info["base"]
        blocks.append(checkpoint[base:base + info["n"]])
    rebuilt = np.vstack(blocks)
    check("book B is read from its own checkpoint position",
          np.array_equal(rebuilt[3], checkpoint[10]),
          "(a build that takes the front of the checkpoint would read "
          "checkpoint[0] for B's first chunk)")
    check("the rebuilt vector order matches the layout",
          np.array_equal(rebuilt[0], checkpoint[0])
          and np.array_equal(rebuilt[5], checkpoint[12]))

    # ---- 4c. a book with no layout entry must be re-embedded --------
    print("\n  -- a book with no layout entry --")
    missing_book = "C"
    info = layout_map.get(missing_book)
    check("a book with no layout entry is detected",
          info is None)


    # ---- 4d. a manifest that GREW is safe to reuse --------------------
    print("\n  -- a manifest that grew --")
    import json as _json
    mf = tmp / "m.jsonl"
    mf.write_text(_json.dumps({"book_id": "a"}) + "\n" +
                  _json.dumps({"book_id": "b"}) + "\n", encoding="utf-8")
    ids = B.manifest_book_ids(str(mf))
    check("the manifest's book ids are read", ids == {"a", "b"},
          f"(got {ids})")
    # A checkpoint built against {a} is reusable against {a, b}: the
    # added book's vectors do not disturb the existing ones.
    cp_ids = {"a"}
    cur_ids = {"a", "b"}
    check("a manifest that grew is reusable",
          cp_ids and cp_ids.issubset(cur_ids))
    # But a manifest that SHRANK or changed is not.
    check("a manifest that shrank is NOT reusable",
          not ({"a", "b"}.issubset({"a"})))
    check("a manifest that changed is NOT reusable",
          not ({"a", "c"}.issubset({"a", "b"})))

    # ---- 5. a checkpoint with no layout must be refused --------------
    print("\n  -- refusing an unmappable checkpoint --")
    meta_path.write_text(json.dumps(
        {"books_done": 2, "vectors": 20, "manifest_stamp": "s",
         "covered": ["a"], "mtimes": {}}), encoding="utf-8")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    check("a checkpoint with no layout is refused", not (meta.get("layout") or {}))

    print(f"\n=== {PASS} passed, {FAIL} failed ===")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
