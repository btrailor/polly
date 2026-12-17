#!/usr/bin/env python3
"""Split a Syntaxis Worker JSONL dataset into MLX train/valid/test JSONL files."""

import argparse
import json
import random
from pathlib import Path


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--train-ratio", type=float, default=0.90)
    parser.add_argument("--valid-ratio", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=3407)
    return parser.parse_args(argv)


def load_examples(path: Path) -> list[dict]:
    examples = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            examples.append(json.loads(line))
    return examples


def main() -> int:
    args = parse_args()
    random.seed(args.seed)
    examples = load_examples(args.dataset)

    # Balance domains within each split by interleaving then shuffling.
    by_domain: dict[str, list[dict]] = {}
    for ex in examples:
        domain = ex.get("metadata", {}).get("domain", "unknown")
        by_domain.setdefault(domain, []).append(ex)

    train, valid, test = [], [], []
    for domain, rows in by_domain.items():
        random.shuffle(rows)
        n = len(rows)
        n_train = int(n * args.train_ratio)
        n_valid = int(n * args.valid_ratio)
        train.extend(rows[:n_train])
        valid.extend(rows[n_train:n_train + n_valid])
        test.extend(rows[n_train + n_valid:])

    # Final global shuffle.
    random.shuffle(train)
    random.shuffle(valid)
    random.shuffle(test)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    splits = {
        "train.jsonl": train,
        "valid.jsonl": valid,
        "test.jsonl": test,
    }
    for fname, rows in splits.items():
        out_path = args.out_dir / fname
        with out_path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"Wrote {len(rows)} examples to {out_path}")

    print(
        f"Split complete: {len(train)} train / {len(valid)} valid / {len(test)} test "
        f"(from {len(examples)} total)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
