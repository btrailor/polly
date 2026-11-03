#!/usr/bin/env python3
"""
growth_inventory.py — Record the state of a pack and its staging queue.

Runs as the FIRST `script` step of the `lexicographer-growth` flow. Its job
is to capture the BEFORE picture, so that the flow's single infer step (and
the human reading the run output) can tell what actually changed.

Usage:
  growth_inventory.py --pack <pack-dir>
"""
import argparse
import json
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True, help="pack directory")
    args = ap.parse_args()

    pack = Path(os.path.expanduser(args.pack)).resolve()
    manifest_path = pack / "pack.json"
    if not manifest_path.exists():
        print(f"no pack.json at {pack}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text())
    entries = manifest.get("entries", [])
    live_ids = [e.get("id") for e in entries]

    # The live pack's crowding distribution is the baseline a reviewer should
    # compare against: the live module entries sit near 0.15.
    staging = pack / "staging"
    staged = []
    if staging.exists():
        for f in sorted(staging.glob("candidate-*.json")):
            try:
                d = json.loads(f.read_text())
            except Exception:
                continue
            staged.append({
                "id": d.get("id"),
                "score": round(float(d.get("score", 0)), 3),
                "approved": bool(d.get("approved")),
            })

    pending = [s for s in staged if s["id"] not in set(live_ids)]
    approved_not_live = [s for s in pending if s["approved"]]

    out = {
        "pack": manifest.get("packId", pack.name),
        "version": manifest.get("version"),
        "liveEntries": len(entries),
        "liveIds": live_ids,
        "stagedTotal": len(staged),
        "stagedPending": len(pending),
        "approvedNotLive": [s["id"] for s in approved_not_live],
        "promotionThreshold": (manifest.get("governance") or {}).get(
            "promotionThreshold"),
        "reviewPolicy": (manifest.get("governance") or {}).get("reviewPolicy"),
    }
    print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
