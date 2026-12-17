#!/usr/bin/env python3
"""
Validate a Syntaxis Worker training dataset JSONL file.

Checks:
- Each line is valid JSON.
- Each example has a "messages" list with at least system/user/assistant roles.
- Required metadata fields are present: domain, task, source, id.
- Domain is one of: loom, aleph, norns, story-idea.
- Assistant content is non-empty.
- Chat-template compatibility: messages follow role order and required keys.

Usage:
    python3 validate_worker_dataset.py datasets/train/syntaxis-worker-v1.jsonl
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

VALID_DOMAINS = {"loom", "aleph", "norns", "story-idea"}
VALID_TASKS = {
    "generate_scene", "revise_scene", "summarize_continuity", "corpus_style_passage",
    "explain_corpus_match", "explain_operator", "write_function_summary",
    "troubleshoot_build", "add_operator_steps", "explain_focus_model",
    "generate_script", "explain_parameter", "revise_script", "describe_engine_behavior",
    "capture_idea", "build_world_domain", "write_structure_beat", "revise_premise",
    "list_world_domains", "generate", "unknown",
}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Path to the JSONL dataset")
    parser.add_argument("--strict-tasks", action="store_true",
                        help="Fail if a task is not in the known task list")
    parser.add_argument("--max-len", type=int, default=32768,
                        help="Warn on examples with total message length exceeding this")
    return parser.parse_args(argv)


def validate_example(example: dict, line_no: int, strict_tasks: bool, max_len: int) -> list[str]:
    errors = []
    if not isinstance(example, dict):
        errors.append(f"line {line_no}: example is not a JSON object")
        return errors

    if "messages" not in example:
        errors.append(f"line {line_no}: missing 'messages' field")
        return errors

    messages = example.get("messages")
    if not isinstance(messages, list) or len(messages) < 3:
        errors.append(f"line {line_no}: 'messages' must be a list with at least 3 entries")
        return errors

    roles = [m.get("role") for m in messages]
    contents = [m.get("content") for m in messages]
    for i, (role, content) in enumerate(zip(roles, contents), 1):
        if role not in {"system", "user", "assistant"}:
            errors.append(f"line {line_no}: message {i} has invalid role {role!r}")
        if not isinstance(content, str):
            errors.append(f"line {line_no}: message {i} content is not a string")

    if roles[0] != "system":
        errors.append(f"line {line_no}: first message must be system, got {roles[0]!r}")
    if roles[-1] != "assistant":
        errors.append(f"line {line_no}: last message must be assistant, got {roles[-1]!r}")

    metadata = example.get("metadata")
    if not isinstance(metadata, dict):
        errors.append(f"line {line_no}: missing or invalid 'metadata' object")
        return errors

    for key in ("domain", "task", "source", "id"):
        if key not in metadata:
            errors.append(f"line {line_no}: metadata missing required key '{key}'")

    domain = metadata.get("domain")
    if domain and domain not in VALID_DOMAINS:
        errors.append(f"line {line_no}: invalid domain {domain!r}")

    task = metadata.get("task")
    if task and task not in VALID_TASKS:
        msg = f"line {line_no}: unknown task {task!r}"
        if strict_tasks:
            errors.append(msg)
        else:
            print(f"WARN: {msg}")

    assistant_content = contents[-1] if roles[-1] == "assistant" else ""
    if not assistant_content or len(assistant_content.strip()) == 0:
        errors.append(f"line {line_no}: assistant content is empty")

    total_len = sum(len(c or "") for c in contents)
    if total_len > max_len:
        errors.append(f"line {line_no}: total message length {total_len} exceeds max {max_len}")

    return errors


def main(argv=None) -> int:
    args = parse_args(argv)
    if not args.dataset.exists():
        print(f"ERROR: dataset not found: {args.dataset}", file=sys.stderr)
        return 1

    total = 0
    valid = 0
    errors: list[str] = []
    domain_counts: Counter = Counter()
    task_counts: Counter = Counter()
    source_counts: Counter = Counter()

    with args.dataset.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                example = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"line {lineno}: invalid JSON: {e}")
                continue

            line_errors = validate_example(example, lineno, args.strict_tasks, args.max_len)
            if line_errors:
                errors.extend(line_errors)
            else:
                valid += 1
                metadata = example.get("metadata", {})
                domain_counts[metadata.get("domain", "unknown")] += 1
                task_counts[metadata.get("task", "unknown")] += 1
                source_counts[metadata.get("source", "unknown")] += 1

    print(f"Validated {args.dataset}")
    print(f"Total examples: {total}")
    print(f"Valid examples: {valid}")
    print(f"Invalid examples: {total - valid}")
    if errors:
        print("\nErrors:")
        for err in errors[:50]:
            print(f"  - {err}")
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more")

    print("\nPer-domain counts:")
    for domain, count in sorted(domain_counts.items()):
        print(f"  {domain}: {count}")

    print("\nTop tasks:")
    for task, count in task_counts.most_common(10):
        print(f"  {task}: {count}")

    print("\nPer-source counts:")
    for source, count in sorted(source_counts.items()):
        print(f"  {source}: {count}")

    return 0 if valid == total and not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
