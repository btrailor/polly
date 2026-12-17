#!/usr/bin/env python3
"""
Evaluation harness for the Syntaxis Worker v1 model.

Loads a per-domain eval set of prompts with expected output characteristics,
calls the served worker model via /v1/chat/completions, and scores outputs
with lightweight checks:
  - JSON parseability if expected
  - Presence of required sections/headers
  - Word-count range
  - Prohibited patterns

Results are written to datasets/eval/ as a timestamped JSONL file.

Usage:
  # Default Ollama endpoint
  python3 eval_worker.py --sample 10

  # Full eval set
  python3 eval_worker.py --full

  # Override endpoint or model
  python3 eval_worker.py --sample 5 \
      --base-url http://127.0.0.1:11434/v1 \
      --model syntaxis-worker-v1:latest
"""

import argparse
import json
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

try:
    import requests
    HAS_REQUESTS = True
except Exception:
    HAS_REQUESTS = False

DEFAULT_BASE_URL = os.environ.get("SYNTAXIS_WORKER_BASE_URL", "http://127.0.0.1:11434/v1")
DEFAULT_MODEL = os.environ.get("SYNTAXIS_WORKER_MODEL", "syntaxis-worker-v1:latest")
DEFAULT_OUTPUT_DIR = Path("~/.openclaw/workspace/projects/syntaxis/worker/datasets/eval").expanduser()
DEFAULT_SAMPLE_SIZE = 20
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 2048
DEFAULT_SEED = 42


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Evaluate the Syntaxis Worker v1 model against hand-written domain prompts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sample 5                 # quick smoke test
  %(prog)s                            # evaluate default subset
  %(prog)s --full                     # evaluate all prompts
  BASE_URL=http://127.0.0.1:8889/v1 %(prog)s --sample 5
""",
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL,
                        help=f"OpenAI-compatible base URL (default: {DEFAULT_BASE_URL})")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"Model name (default: {DEFAULT_MODEL})")
    parser.add_argument("--sample", type=int, default=None,
                        help=f"Random sample size (default: {DEFAULT_SAMPLE_SIZE})")
    parser.add_argument("--full", action="store_true", help="Evaluate all prompts")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--no-save", action="store_true")
    parser.add_argument("--no-progress", action="store_true")
    parser.add_argument("--list-models", action="store_true")
    return parser.parse_args(argv)


def hand_written_eval_prompts() -> list[dict]:
    """Return a small set of per-domain eval prompts with expected characteristics."""
    return [
        {
            "domain": "loom",
            "task": "generate_scene",
            "messages": [
                {"role": "system", "content": "You are a fiction-writing assistant for The Loom. Draft a scene with YAML frontmatter and Markdown body. Include sensory detail and scene-level structure."},
                {"role": "user", "content": "Project: Quarry (quarry)\nScene: 9 of 12\nTarget words: ~500\nPOV: alice\nSeed: tense mood; setting: a shuttered foundry at night; action: exchange a dangerous package; sensory palette: oil, rust, distant thunder.\n\nDraft the scene."},
            ],
            "checks": {
                "word_count_min": 80,
                "word_count_max": 800,
                "required_sections": ["---", "scene:", "project:"],
                "required_patterns": ["foundry"],
                "prohibited_patterns": ["\n\n\n\n"],
                "json": False,
            },
        },
        {
            "domain": "loom",
            "task": "revise_scene",
            "messages": [
                {"role": "system", "content": "You are a fiction-writing assistant for The Loom. Revise a scene against feedback and return the revised scene with a change note."},
                {"role": "user", "content": "Project: Quarry (quarry)\nScene: 3\nFeedback: make the dialogue sharper and cut the exposition.\n\nReturn the revised scene."},
            ],
            "checks": {
                "word_count_min": 50,
                "required_patterns": ["Change note", "revision"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
        {
            "domain": "aleph",
            "task": "add_operator_steps",
            "messages": [
                {"role": "system", "content": "You are an embedded-systems assistant for Aleph. Describe how to add a BEES operator with exact files and changes."},
                {"role": "user", "content": "I want to add a new operator called SMOOTH with source file op_smooth.c and enum id eOpSmooth. List the files to edit and the changes to make."},
            ],
            "checks": {
                "required_sections": ["op_enum.h", "op.c", "op.h"],
                "required_patterns": ["eOpSmooth", "op_smooth"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
        {
            "domain": "aleph",
            "task": "troubleshoot_build",
            "messages": [
                {"role": "system", "content": "You are an embedded-systems assistant for Aleph. Identify build-error causes and suggest the smallest corrective step."},
                {"role": "user", "content": "Build command: make bees\nError: link budget exceeded by 2048 bytes\n\nWhat is the likely cause and the smallest next step?"},
            ],
            "checks": {
                "required_patterns": ["link", "budget", "reduce"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
        {
            "domain": "norns",
            "task": "generate_script",
            "messages": [
                {"role": "system", "content": "You are a creative-coding assistant for monome Norns. Write valid Lua 5.3 scripts using params, enc, key, and redraw."},
                {"role": "user", "content": "Script name: softcut_looper\nTitle: Softcut Looper\nEngine: none\nBrief: Two-voice softcut looper with rate, level, and feedback mapped to encoders.\n\nWrite the complete Norns Lua script."},
            ],
            "checks": {
                "required_sections": ["function init", "function enc", "function redraw"],
                "required_patterns": ["params:add"],
                "prohibited_patterns": ["undefined"],
                "json": False,
            },
        },
        {
            "domain": "norns",
            "task": "explain_parameter",
            "messages": [
                {"role": "system", "content": "You are a creative-coding assistant for monome Norns. Explain parameters and engine commands clearly."},
                {"role": "user", "content": "In the Norns script softcut_looper, what does the rate parameter do?"},
            ],
            "checks": {
                "word_count_min": 20,
                "required_patterns": ["rate", "params"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
        {
            "domain": "story-idea",
            "task": "capture_idea",
            "messages": [
                {"role": "system", "content": "You are a story-development assistant. Turn raw ideas into structured premise briefs with logline, conflict, stakes, and possible opening."},
                {"role": "user", "content": "Capture the following story idea as a premise brief.\n\nIdea: A city where memories can be mortgaged starts calling in its debts.\nSuggested title: The Memory Exchange\nSlug: the-memory-exchange\nForm: novel"},
            ],
            "checks": {
                "required_sections": ["Logline", "Stakes", "Possible opening"],
                "required_patterns": ["memory", "debt"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
        {
            "domain": "story-idea",
            "task": "build_world_domain",
            "messages": [
                {"role": "system", "content": "You are a story-development assistant. Write grounded world-bible domain entries."},
                {"role": "user", "content": "Story: The Memory Exchange (the-memory-exchange)\nPremise: A city where memories can be mortgaged starts calling in its debts.\nWorld-bible domain: societies\nDomain purpose: Factions, classes, and governance\n\nWrite the world-bible entry for societies."},
            ],
            "checks": {
                "required_sections": ["##", "###"],
                "required_patterns": ["factions", "governance"],
                "prohibited_patterns": [],
                "json": False,
            },
        },
    ]


def word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def check_output(output: str, checks: dict) -> dict:
    scores = {"parseable_json": None, "word_count_ok": None, "sections_ok": None,
              "patterns_ok": None, "prohibited_ok": None, "passed": True}

    if checks.get("json"):
        try:
            json.loads(output)
            scores["parseable_json"] = True
        except json.JSONDecodeError:
            scores["parseable_json"] = False
            scores["passed"] = False
    else:
        scores["parseable_json"] = None

    wc = word_count(output)
    if "word_count_min" in checks or "word_count_max" in checks:
        ok = True
        if "word_count_min" in checks and wc < checks["word_count_min"]:
            ok = False
        if "word_count_max" in checks and wc > checks["word_count_max"]:
            ok = False
        scores["word_count_ok"] = ok
        if not ok:
            scores["passed"] = False
    else:
        scores["word_count_ok"] = None

    missing_sections = []
    for sec in checks.get("required_sections", []):
        if sec not in output:
            missing_sections.append(sec)
    scores["sections_ok"] = len(missing_sections) == 0
    scores["missing_sections"] = missing_sections
    if missing_sections:
        scores["passed"] = False

    missing_patterns = []
    for pat in checks.get("required_patterns", []):
        if not re.search(pat, output, re.IGNORECASE):
            missing_patterns.append(pat)
    scores["patterns_ok"] = len(missing_patterns) == 0
    scores["missing_patterns"] = missing_patterns
    if missing_patterns:
        scores["passed"] = False

    prohibited = []
    for pat in checks.get("prohibited_patterns", []):
        if re.search(pat, output, re.IGNORECASE):
            prohibited.append(pat)
    scores["prohibited_ok"] = len(prohibited) == 0
    scores["prohibited_matches"] = prohibited
    if prohibited:
        scores["passed"] = False

    scores["word_count"] = wc
    return scores


def chat_completion(base_url: str, model: str, messages: list[dict], temperature: float,
                    max_tokens: int, timeout: float) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }

    if HAS_REQUESTS:
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.ConnectionError as e:
            raise RuntimeError(f"Cannot connect to model endpoint at {url}: {e}") from e
        except requests.exceptions.Timeout as e:
            raise RuntimeError(f"Request to {url} timed out after {timeout}s") from e
        except requests.exceptions.HTTPError as e:
            raise RuntimeError(f"Endpoint returned HTTP {resp.status_code}: {resp.text[:300]}") from e
    else:
        import urllib.request
        import urllib.error
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise RuntimeError(f"Cannot reach model endpoint at {url}: {e}") from e
        except Exception as e:
            raise RuntimeError(f"Model request failed: {e}") from e

    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError(f"Empty choices in response: {json.dumps(data)[:300]}")
    content = choices[0].get("message", {}).get("content", "")
    if content is None or content.strip() == "":
        raise RuntimeError("Model returned empty content")
    return content.strip()


def list_models(base_url: str, timeout: float = 10) -> list[str]:
    url = base_url.rstrip("/") + "/models"
    try:
        if HAS_REQUESTS:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
        else:
            import urllib.request
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise RuntimeError(f"Could not list models at {url}: {e}") from e
    models = data.get("data") or []
    return [m.get("id", str(m)) for m in models]


def sample_prompts(prompts: list[dict], n: Optional[int], seed: int) -> list[tuple[int, dict]]:
    if n is None or n >= len(prompts):
        return list(enumerate(prompts))
    rng = random.Random(seed)
    selected = rng.sample(range(len(prompts)), n)
    selected.sort()
    return [(i, prompts[i]) for i in selected]


def evaluate(prompts: list[tuple[int, dict]], args: argparse.Namespace) -> tuple[list[dict], dict]:
    results = []
    errors = []
    for pos, (orig_idx, prompt) in enumerate(prompts, 1):
        start = time.time()
        record = {
            "example_index": orig_idx,
            "eval_position": pos,
            "domain": prompt.get("domain"),
            "task": prompt.get("task"),
            "messages": prompt.get("messages"),
            "raw_response": None,
            "checks": prompt.get("checks"),
            "scores": None,
            "duration_seconds": 0.0,
            "error": None,
        }
        try:
            raw = chat_completion(
                base_url=args.base_url,
                model=args.model,
                messages=prompt["messages"],
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                timeout=args.timeout,
            )
            record["raw_response"] = raw
            record["scores"] = check_output(raw, prompt.get("checks", {}))
        except Exception as e:
            record["error"] = str(e)
            errors.append(f"example {orig_idx}: {e}")
        record["duration_seconds"] = round(time.time() - start, 2)
        results.append(record)
        if not args.no_progress:
            prefix = f"[{pos}/{len(prompts)}] example {orig_idx}"
            if record["error"]:
                print(f"{prefix} ERROR: {record['error']}")
            elif record["scores"]["passed"]:
                print(f"{prefix} PASS domain={record['domain']} task={record['task']}")
            else:
                print(f"{prefix} FAIL domain={record['domain']} task={record['task']}")
    return results, {"errors": errors, "count": len(prompts)}


def print_summary(results: list[dict], model: str, base_url: str, total: int, sample_size: int):
    n = len(results)
    if n == 0:
        print("No results to summarize.")
        return
    valid = [r for r in results if r["error"] is None]
    failed = [r for r in results if r["error"] is not None]
    passed = [r for r in valid if r["scores"]["passed"]]

    def pct(count, total):
        if total == 0:
            return "0.0%"
        return f"{100.0 * count / total:.1f}%"

    print("\n" + "=" * 60)
    print("Syntaxis Worker v1 Evaluation Summary")
    print("=" * 60)
    print(f"Endpoint:       {base_url}")
    print(f"Model:          {model}")
    print(f"Eval prompts:   {total}")
    print(f"Evaluated:      {n} (sample size {sample_size})")
    print(f"Errors:         {len(failed)} ({pct(len(failed), n)})")
    print(f"Passed:         {len(passed)} / {len(valid)}  ({pct(len(passed), len(valid))})")

    by_domain = defaultdict(list)
    for r in valid:
        by_domain[r.get("domain", "unknown")].append(r)

    print("\nPer-domain breakdown")
    print("-" * 60)
    print(f"{'domain':<15} {'count':>6} {'passed':>10}")
    for domain in sorted(by_domain.keys()):
        rows = by_domain[domain]
        p = sum(1 for r in rows if r["scores"]["passed"])
        print(f"{domain:<15} {len(rows):>6} {p:>10}")

    by_task = defaultdict(list)
    for r in valid:
        by_task[r.get("task", "unknown")].append(r)

    print("\nPer-task breakdown")
    print("-" * 60)
    print(f"{'task':<25} {'count':>6} {'passed':>10}")
    for task in sorted(by_task.keys()):
        rows = by_task[task]
        p = sum(1 for r in rows if r["scores"]["passed"])
        print(f"{task:<25} {len(rows):>6} {p:>10}")

    if failed:
        print("\nErrors")
        print("-" * 60)
        for r in failed[:10]:
            print(f"  example {r['example_index']}: {r['error']}")
        if len(failed) > 10:
            print(f"  ... and {len(failed) - 10} more")

    print("=" * 60)


def save_results(results: list[dict], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = output_dir / f"syntaxis-worker-v1-eval-{timestamp}.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


def main(argv=None) -> int:
    args = parse_args(argv)

    if args.list_models:
        try:
            models = list_models(args.base_url)
            print(f"Models available at {args.base_url}:")
            for m in models:
                print(f"  - {m}")
            return 0
        except RuntimeError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    prompts = hand_written_eval_prompts()
    total = len(prompts)
    if total == 0:
        print("ERROR: no eval prompts defined", file=sys.stderr)
        return 1

    if args.full:
        sample_size = total
    elif args.sample is not None:
        sample_size = max(1, min(args.sample, total))
    else:
        sample_size = min(DEFAULT_SAMPLE_SIZE, total)

    print(f"Checking endpoint {args.base_url} ...")
    try:
        models = list_models(args.base_url)
        print(f"  reachable. Models: {', '.join(models) if models else '(none listed)'}")
        if args.model not in models and models:
            print(f"  WARNING: requested model '{args.model}' not in /models list.")
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"\nEvaluating {sample_size} of {total} prompts | Model: {args.model}\n")
    selected = sample_prompts(prompts, sample_size, args.seed)
    results, stats = evaluate(selected, args)
    print_summary(results, args.model, args.base_url, total, sample_size)

    if not args.no_save:
        path = save_results(results, args.output_dir)
        print(f"\nDetailed results saved to: {path}")

    if stats["errors"] and len(stats["errors"]) == stats["count"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
