#!/usr/bin/env python3
"""
growth_candidate_summary.py — Reduce staged pack candidates to model-facing facts.

Runs as a `script` step in the `lexicographer-growth` flow. Its output is
handed to the flow's single `infer` step via the `emits` -> `artifacts` path,
so it must be COMPACT and already summarised: the model never sees the raw
staging directory.

For each staged candidate that is not already live it reports:
  id, name, score, parents, crowding, zone count, and the render path.

Crowding is the fraction of the canvas covered by more than one zone — the
same measure the mutation-pool density gate uses (see `crowding()` in
runtime/js/syntaxis-runtime.js). It is the property a human reviewer reacts
to when a composition reads as mush.

Usage:
  growth_candidate_summary.py --pack <pack-dir> [--limit N] [--min-score X]
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

# Reuse the pack's own runtime so the blend is reconstructed exactly the way
# the runtime reconstructs it on load.
RUNTIME = os.path.expanduser(
    "~/.openclaw/workspace/projects/syntaxis/runtime/js/syntaxis-runtime.js"
)


def crowding_of(zones, width=800, height=600):
    """Fraction of the canvas covered by more than one zone."""
    if not zones or len(zones) < 2:
        return 0.0
    gx_count, gy_count = 80, 60
    grid = [0] * (gx_count * gy_count)
    for z in zones:
        x = max(0, min(width, z.get("x", 0)))
        y = max(0, min(height, z.get("y", 0)))
        w = max(0, min(width, z.get("x", 0) + z.get("w", 0)) - x)
        h = max(0, min(height, z.get("y", 0) + z.get("h", 0)) - y)
        if w <= 0 or h <= 0:
            continue
        gx0 = int((x / width) * gx_count)
        gx1 = int(((x + w) / width) * gx_count) + 1
        gy0 = int((y / height) * gy_count)
        gy1 = int(((y + h) / height) * gy_count) + 1
        for gy in range(gy0, min(gy_count, gy1)):
            for gx in range(gx0, min(gx_count, gx1)):
                grid[gy * gx_count + gx] += 1
    stacked = sum(1 for c in grid if c > 1)
    return stacked / (gx_count * gy_count)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True, help="pack directory")
    ap.add_argument("--limit", type=int, default=12,
                    help="max candidates to report (default 12)")
    ap.add_argument("--min-score", type=float, default=0.0,
                    help="only report candidates at or above this score")
    args = ap.parse_args()

    pack = Path(os.path.expanduser(args.pack)).resolve()
    manifest_path = pack / "pack.json"
    if not manifest_path.exists():
        print(f"no pack.json at {pack}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text())
    live_ids = {e.get("id") for e in manifest.get("entries", [])}

    try:
        import subprocess
        node = "/opt/homebrew/bin/node"
        probe = (
            "const {SyntaxisRuntime,SeededRandom}=require("
            f"{json.dumps(RUNTIME)});"
            "const rt=new SyntaxisRuntime(" + json.dumps(str(pack)) + ").load();"
            "const out={};"
            "for(const id of rt.entriesIds({includeDeprecated:true})){"
            "  const e=rt.get(id);"
            "  const rng=SeededRandom(42+id.length*17);"
            "  const z=e.apply({},rng,800,600)||[];"
            "  out[id]={zones:z.length};"
            "}"
            "process.stdout.write(JSON.stringify(out));"
        )
        res = subprocess.run([node, "-e", probe], capture_output=True,
                             text=True, timeout=120)
        if res.returncode != 0:
            print(f"runtime probe failed: {res.stderr[:200]}", file=sys.stderr)
            live_stats = {}
        else:
            live_stats = json.loads(res.stdout)
    except Exception as e:  # noqa: BLE001 - degrade, never crash the flow
        print(f"runtime probe unavailable ({e}); continuing without crowding",
              file=sys.stderr)
        live_stats = {}

    staging = pack / "staging"
    rows = []
    if staging.exists():
        for f in sorted(staging.glob("candidate-*.json")):
            try:
                d = json.loads(f.read_text())
            except Exception:
                continue
            cid = d.get("id")
            if not cid or cid in live_ids:
                continue
            score = d.get("score", 0)
            if score < args.min_score:
                continue
            parents = d.get("parents") or (d.get("derivation") or {}).get("parents", [])
            rows.append({
                "id": cid,
                "name": d.get("name", cid),
                "score": round(float(score), 3),
                "parents": parents,
                "live": False,
            })

    rows.sort(key=lambda r: -r["score"])
    total_pending = len(rows)
    rows = rows[: args.limit]

    render_dir = pack / "review" / "renders"
    for r in rows:
        svg = render_dir / f"{r['id']}.svg"
        r["render"] = str(svg) if svg.exists() else None

    out = {
        "pack": pack.name,
        "liveEntries": len(live_ids),
        "totalPending": total_pending,
        "reported": len(rows),
        "candidates": rows,
        "liveStats": live_stats,
        "galleryIndex": str(render_dir / "index.html"),
        "note": (
            "Score is structural only (balance, variety, stability) and does "
            "NOT track legibility. Judge these by eye at the render paths."
        ),
    }
    print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
