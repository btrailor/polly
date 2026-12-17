#!/usr/bin/env python3
"""
monitor_library_all_build.py -- watch the library_all build and report its
state to a log, so the progress is visible without polling.

It does three things:
  1. reports the build's progress, rate and ETA at an interval
  2. verifies every checkpoint the build writes -- the layout map must
     map back onto the chunk rows exactly, or the resume path would
     misalign the index
  3. exits when the build does

Usage:
    ./monitor_library_all_build.py --interval 300
"""

import argparse
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

KN = Path.home() / ".openclaw/skills/knowledge"
DB = KN / "library_all.db"
CKPT = KN / "library_all.faiss.partial"
META = KN / "library_all.faiss.partial.json"
LOG = Path("/tmp/library_all_monitor.log")
TOTAL_BOOKS = 9230


def say(msg: str) -> None:
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def build_running() -> bool:
    return os.system("pgrep -f build_knowledge_index.py >/dev/null 2>&1") == 0


def read_state():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=120)
    try:
        row = conn.execute(
            "SELECT count(*), count(DISTINCT faiss_id), min(faiss_id), "
            "max(faiss_id) FROM chunks").fetchone()
        n = conn.execute("SELECT count(*) FROM notes").fetchone()[0]
        first = conn.execute("SELECT min(created) FROM notes").fetchone()[0]
        cut = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
        recent = conn.execute(
            "SELECT count(*) FROM notes WHERE created > ?", (cut,)).fetchone()[0]
    finally:
        conn.close()
    return n, row, first, recent


def verify_checkpoint() -> str:
    """Replay the resume path against the checkpoint's layout map."""
    if not META.exists():
        return "no checkpoint yet"
    m = json.loads(META.read_text(encoding="utf-8"))
    lay = m.get("layout") or {}
    vectors = int(m.get("vectors") or 0)
    if not lay:
        return f"the checkpoint records NO layout ({vectors:,} vectors) -- a resume would refuse it"
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=180)
    try:
        rows = conn.execute(
            "SELECT note_id, chunk_id FROM chunks ORDER BY note_id, chunk_index"
        ).fetchall()
    finally:
        conn.close()
    by_book = {}
    for nid, cid in rows:
        by_book.setdefault(nid, []).append(cid)
    mapped = 0
    bad = []
    unmapped = 0
    for nid, cids in by_book.items():
        info = lay.get(str(nid))
        base = int(info.get("base", -1)) if info else -1
        if base < 0 or base + len(cids) > vectors:
            unmapped += 1
            continue
        if base != mapped:
            bad.append((nid, base, mapped))
        mapped += len(cids)
    if bad:
        return (f"MISMATCH: {len(bad)} books map to the wrong position "
                f"(first: {bad[0]})")
    return (f"OK: {len(lay):,} books, {mapped:,} vectors mapped onto ids "
            f"0..{mapped-1:,}, {vectors-mapped:,} unused, {unmapped} books "
            f"to re-embed")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interval", type=int, default=300)
    args = ap.parse_args()

    from datetime import timedelta
    globals()["timedelta"] = timedelta

    say("the build monitor started")
    last_ckpt = None
    while True:
        if not build_running():
            say("the build has exited")
            say("the final checkpoint: " + verify_checkpoint())
            break
        try:
            n, row, first, recent = read_state()
            chunks, distinct, lo, hi = row
            aligned = distinct == chunks and lo == 0 and hi == chunks - 1
            elapsed = 0.0
            if first:
                elapsed = (datetime.now(timezone.utc) -
                           datetime.fromisoformat(first)).total_seconds()
            rate = chunks / elapsed if elapsed else 0
            eta = (TOTAL_BOOKS - n) / (n / elapsed) / 3600 if elapsed and n else 0
            say(f"{n:,}/{TOTAL_BOOKS} books | {chunks:,} chunks | "
                f"aligned={aligned} | {rate:.1f} chunks/s | ETA {eta:.1f} h | "
                f"recent {recent/20:.1f} books/min")
            if META.exists():
                stamp = META.stat().st_mtime
                if last_ckpt != stamp:
                    last_ckpt = stamp
                    say("  checkpoint: " + verify_checkpoint())
        except Exception as exc:
            say(f"  (could not read the state: {type(exc).__name__}: {exc})")
        time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
