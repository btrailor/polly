#!/usr/bin/env python3
"""
Combine per-domain worker example JSONL files into a single training dataset.

- Adds domain/task metadata if missing.
- Shuffles deterministically.
- Deduplicates by a content hash of the assistant content plus key metadata.
- Prints per-domain and total counts.
- Writes the combined file and optionally copies it to the NAS dataset location.

Usage:
    python3 combine_worker_dataset.py \
        --inputs datasets/raw/loom.jsonl datasets/raw/aleph.jsonl \
                 datasets/raw/norns.jsonl datasets/raw/story-idea.jsonl \
        --out datasets/train/syntaxis-worker-v1.jsonl \
        --nas-copy /Volumes/polly-workspace/models/syntaxis/syntaxis-worker-v1/datasets/syntaxis-worker-v1.jsonl
"""

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_INPUTS = [
    "datasets/raw/loom.jsonl",
    "datasets/raw/aleph.jsonl",
    "datasets/raw/norns.jsonl",
    "datasets/raw/story-idea.jsonl",
]
DEFAULT_OUT = Path("datasets/train/syntaxis-worker-v1.jsonl")
DEFAULT_NAS_COPY = Path("/Volumes/polly-workspace/models/syntaxis/syntaxis-worker-v1/datasets/syntaxis-worker-v1.jsonl")
DEFAULT_SEED = 42


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", type=Path, default=[Path(p) for p in DEFAULT_INPUTS])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--nas-copy", type=Path, default=DEFAULT_NAS_COPY)
    parser.add_argument("--no-nas-copy", action="store_true")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--min-assistant-len", type=int, default=10,
                        help="Drop examples whose assistant content is shorter than this")
    return parser.parse_args(argv)


def load_examples(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Input dataset not found: {path}")
    examples = []
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                examples.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"WARN: skipping malformed line {lineno} in {path}: {e}")
    return examples


def content_hash(example: dict) -> str:
    """Stable hash for deduplication."""
    messages = example.get("messages", [])
    user = next((m.get("content", "") for m in messages if m.get("role") == "user"), "")
    assistant = next((m.get("content", "") for m in messages if m.get("role") == "assistant"), "")
    metadata = example.get("metadata", {})
    key = json.dumps({
        "user": user,
        "assistant": assistant,
        "domain": metadata.get("domain"),
        "task": metadata.get("task"),
    }, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def normalize_example(example: dict, source_file: Path | None = None) -> dict:
    """Ensure required fields and stable shape."""
    if "messages" not in example or not isinstance(example["messages"], list):
        raise ValueError("Example missing messages list")
    if len(example["messages"]) < 3:
        raise ValueError("Example does not contain at least system/user/assistant messages")

    metadata = example.get("metadata", {})
    if not metadata.get("domain") and source_file:
        # Derive domain from filename if possible.
        stem = source_file.stem
        for d in ("loom", "aleph", "norns", "story-idea"):
            if d in stem:
                metadata["domain"] = d
                break
    if not metadata.get("task"):
        metadata["task"] = "generate"
    if not metadata.get("source"):
        metadata["source"] = "synthetic"
    if not metadata.get("id"):
        metadata["id"] = content_hash(example)

    example["metadata"] = metadata
    return example


def dedupe(examples: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for ex in examples:
        h = content_hash(ex)
        if h in seen:
            continue
        seen.add(h)
        out.append(ex)
    return out


def main(argv=None) -> int:
    args = parse_args(argv)
    all_examples: list[dict] = []
    per_source: Counter = Counter()

    for path in args.inputs:
        try:
            rows = load_examples(path)
        except FileNotFoundError as e:
            print(f"ERROR: {e}")
            return 1
        for row in rows:
            try:
                normalized = normalize_example(row, source_file=path)
                assistant = next((m.get("content", "") for m in normalized["messages"] if m.get("role") == "assistant"), "")
                if len(assistant) < args.min_assistant_len:
                    continue
                all_examples.append(normalized)
                domain = normalized.get("metadata", {}).get("domain", "unknown")
                per_source[domain] += 1
            except ValueError as e:
                print(f"WARN: dropping malformed example from {path}: {e}")

    print(f"Loaded {len(all_examples)} examples from {len(args.inputs)} files")
    print("Per-domain (pre-dedupe):")
    for domain, count in sorted(per_source.items()):
        print(f"  {domain}: {count}")

    deduped = dedupe(all_examples)
    print(f"After deduplication: {len(deduped)} examples ({len(all_examples) - len(deduped)} removed)")

    rng = random.Random(args.seed)
    rng.shuffle(deduped)

    # Recalculate per-domain counts post-shuffle.
    final_counts: Counter = Counter(ex.get("metadata", {}).get("domain", "unknown") for ex in deduped)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for ex in deduped:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"Wrote combined dataset to {args.out}")
    print("Final per-domain counts:")
    for domain, count in sorted(final_counts.items()):
        print(f"  {domain}: {count}")
    print(f"Total: {len(deduped)}")

    if not args.no_nas_copy:
        nas_copy = args.nas_copy
        nas_copy.parent.mkdir(parents=True, exist_ok=True)
        with nas_copy.open("w", encoding="utf-8") as f:
            for ex in deduped:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        print(f"Copied dataset to {nas_copy}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
