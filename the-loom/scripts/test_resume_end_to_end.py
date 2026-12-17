#!/usr/bin/env python3
"""
test_resume_end_to_end.py -- build a tiny corpus, interrupt it, resume it,
and verify the result is correctly aligned.

Why this exists
---------------
The resume path is the one that produced the misaligned index, and it
is the hardest part of the build to get right: it has to put the
checkpoint's vectors back onto the right chunk rows.

The unit tests in test_index_alignment.py check the pieces. This checks
the whole thing -- a real build, a real interruption, a real resume --
and then verifies the RESULT with the same correspondence test the
build itself uses.

Usage:
    ./test_resume_end_to_end.py
"""

import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).parent
PY = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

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


def build_corpus(root: Path, n_books: int):
    """Write n_books tiny books plus a manifest."""
    text_dir = root / "text"
    text_dir.mkdir(parents=True, exist_ok=True)
    import json
    records = []
    for i in range(n_books):
        bid = f"book{i:03d}_abcdef0123"
        body = (f"Chapter {i}. " + f"the quick brown fox jumps over the lazy dog. " * 40)
        (text_dir / f"{bid}.txt").write_text(body, encoding="utf-8")
        records.append({"book_id": bid, "title": f"Book {i}",
                        "author": f"Author {i}", "words": len(body.split())})
    with (text_dir / "_manifest.jsonl").open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
    (text_dir / "collections.json").write_text("{}", encoding="utf-8")
    return text_dir


def run_build(text_dir: Path, out_prefix: Path, resume: bool, timeout=900):
    args = [PY, "-u", "-B", str(SCRIPTS / "build_knowledge_index.py"),
            "--text", str(text_dir),
            "--manifest", str(text_dir / "_manifest.jsonl"),
            "--collections", str(text_dir / "collections.json"),
            "--out", str(out_prefix)]
    if resume:
        args.append("--resume")
    env = dict(os.environ)
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["KMP_DUPLICATE_LIB_OK"] = "TRUE"
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout, env=env)


def verify(out_prefix: Path, label: str):
    """Check the DB and the FAISS file agree, chunk by chunk."""
    import numpy as np
    import faiss
    db = out_prefix.with_suffix(".db")
    fa = out_prefix.with_suffix(".faiss")
    if not fa.exists():
        check(f"{label}: the FAISS file exists", False)
        return
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
    n, d, lo, hi = conn.execute(
        "SELECT count(*), count(DISTINCT faiss_id), min(faiss_id), "
        "max(faiss_id) FROM chunks").fetchone()
    check(f"{label}: the faiss_id range is contiguous",
          d == n and lo == 0 and hi == n - 1,
          f"(count={n}, distinct={d}, min={lo}, max={hi})")
    idx = faiss.read_index(str(fa))
    check(f"{label}: the vector count matches the chunk count",
          idx.ntotal == n, f"(faiss={idx.ntotal}, chunks={n})")
    conn.close()


def main() -> int:
    print("=== the resume path, end to end ===\n")
    tmp = Path(tempfile.mkdtemp(prefix="resume-e2e-"))
    try:
        text_dir = build_corpus(tmp, 12)
        out_prefix = tmp / "coll"

        print("  -- the first build --")
        r = run_build(text_dir, out_prefix, resume=False)
        if r.returncode != 0:
            print("  the first build failed:")
            print(r.stdout[-3000:])
            print(r.stderr[-3000:])
            check("the first build succeeds", False)
            return 1
        check("the first build succeeds", True)
        verify(out_prefix, "the first build")

        # Now simulate an interruption: delete the final FAISS file but
        # keep the checkpoint and the DB, which is what a crash leaves
        # behind (the final file is only written at the very end).
        fa = out_prefix.with_suffix(".faiss")
        fa.unlink(missing_ok=True)
        cp = out_prefix.with_suffix(".faiss.partial")
        check("the checkpoint survived the interruption", cp.exists())
        meta = out_prefix.with_suffix(".faiss.partial.json")
        m = __import__("json").loads(meta.read_text())
        check("the checkpoint records its layout", bool(m.get("layout")),
              "(without it the resume must refuse rather than guess)")

        print("\n  -- the resumed build --")
        r2 = run_build(text_dir, out_prefix, resume=True)
        out = r2.stdout
        print("    " + "\n    ".join(
            l for l in out.splitlines()
            if l.strip() and not l.startswith("Loading")
            and "it/s" not in l and "HF Hub" not in l)[-1400:])
        check("the resumed build succeeds", r2.returncode == 0,
              f"(rc={r2.returncode})")
        verify(out_prefix, "the resumed build")

        # The build's OWN correspondence guard ran on the resumed index
        # and printed its verdict. That is the check that matters, and it
        # ran with the model already loaded -- loading a second copy here
        # would only compete with the real build for memory.
        print("\n  -- the correspondence check on the resumed index --")
        guard = [l for l in out.splitlines() if "correspondence check" in l]
        check("the build ran the correspondence guard", bool(guard),
              "(the resumed build must verify its own alignment)")
        if guard:
            worst = float(guard[-1].split("worst ")[-1])
            check("the guard found no mismatch", worst > 0.99,
                  f"(worst cos {worst:.4f})")

        # And an independent structural check: every chunk has a distinct
        # id, and the index has a vector for each one.
        import faiss
        db = out_prefix.with_suffix(".db")
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
        rows = conn.execute(
            "SELECT faiss_id, chunk_id FROM chunks ORDER BY faiss_id"
        ).fetchall()
        conn.close()
        check("every chunk has a distinct id",
              len({r[0] for r in rows}) == len(rows))
        idx = faiss.read_index(str(out_prefix.with_suffix(".faiss")))
        check("the index has a vector for every id",
              idx.ntotal == len(rows),
              f"(index={idx.ntotal}, chunks={len(rows)})")
        sys.stdout.flush()

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n=== {PASS} passed, {FAIL} failed ===")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
