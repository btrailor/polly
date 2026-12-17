#!/usr/bin/env python3
"""Write a promotion-ready.json marker for a new conductor-router version."""

import argparse
import json
import pathlib


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--score", type=float, required=True)
    parser.add_argument("--threshold", type=float, default=90.0)
    parser.add_argument("--timestamp", required=True)
    parser.add_argument("--dataset", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    marker = {
        "model": f"conductor-router-{args.version}:latest",
        "version": args.version,
        "acceptable_score": args.score,
        "threshold": args.threshold,
        "promotion_ready": args.score >= args.threshold,
        "trained_at": args.timestamp,
        "dataset": args.dataset,
        "suggestion": (
            f"Promote conductor-router-{args.version}:latest to the live Conductor default."
        ),
    }

    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(marker, f, indent=2)

    print(f"Wrote promotion marker to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
