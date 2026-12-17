#!/usr/bin/env python3
"""Split a conductor-router JSONL dataset into MLX train/valid/test JSONL files.

Usage:
    python3 split_router_dataset.py \
        --dataset datasets/conductor-router-v2.jsonl \
        --out-dir /Volumes/polly-workspace/models/syntaxis/conductor-router-v2/datasets/mlx \
        --seed 3407

The split excludes distractor examples from the training/validation sets and
puts them in the test set so the eval harness can measure contrastive
performance if desired. By default 90% of positive examples go to train, 5%
to valid, and 5% to test.
"""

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
    positives = [ex for ex in examples if not ex.get("metadata", {}).get("distractor")]
    distractors = [ex for ex in examples if ex.get("metadata", {}).get("distractor")]

    random.shuffle(positives)
    n = len(positives)
    n_train = int(n * args.train_ratio)
    n_valid = int(n * args.valid_ratio)
    # remainder goes to test
    train = positives[:n_train]
    valid = positives[n_train : n_train + n_valid]
    test = positives[n_train + n_valid :] + distractors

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
        f"(from {len(positives)} positives + {len(distractors)} distractors)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
