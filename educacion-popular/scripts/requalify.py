#!/usr/bin/env python3
"""Re-run QA (and emit) over already-translated techniques.

Used after a QA-gate fix: the translations themselves are fine, only the
check was wrong, so the outputs do not need redoing. This re-evaluates the
existing translations against the corrected checks and re-emits the markdown
for anything that now passes.

Usage:
    python3 scripts/requalify.py [--book <slug>]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
PIPELINE = PROJECT / "scripts" / "pipeline.py"


def run(args, timeout=900):
    proc = subprocess.run(
        [sys.executable, str(PIPELINE), *args],
        capture_output=True, text=True, timeout=timeout, cwd=str(PROJECT),
    )
    return proc.returncode, proc.stdout, proc.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="tecnicas-participativas")
    args = ap.parse_args()

    out_dir = PROJECT / "output" / args.book
    if not out_dir.exists():
        raise SystemExit(f"no outputs at {out_dir}")

    jsons = sorted(out_dir.glob("*.en.json"))
    print(f"re-qualifying {len(jsons)} translated techniques\n")

    now_pass, still_fail = [], []
    for j in jsons:
        page_id = j.name[: -len(".en.json")]
        rc, out, err = run(["--book", args.book, "qa", "--input", str(j)])
        if rc == 0:
            rc2, out2, err2 = run(
                ["--book", args.book, "emit", "--input", str(j), "--page-id", page_id]
            )
            if rc2 == 0:
                now_pass.append(page_id)
                continue
            err = err2
            rc = rc2
        still_fail.append((page_id, out.strip()[-500:] or err.strip()[-500:]))

    print(f"now passing: {len(now_pass)}   still failing: {len(still_fail)}\n")
    for page_id in now_pass:
        print(f"  PASS  {page_id}")
    for page_id, detail in still_fail:
        print(f"  FAIL  {page_id}")
        for line in detail.splitlines():
            if line.strip().startswith("-") or "Overall" in line:
                print(f"        {line.strip()}")

    out = PROJECT / "notes" / f"REQUALIFY-{args.book}.json"
    out.write_text(
        json.dumps(
            {"pass": now_pass, "fail": [{"page_id": p, "detail": d} for p, d in still_fail]},
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\n-> {out}")


if __name__ == "__main__":
    main()
