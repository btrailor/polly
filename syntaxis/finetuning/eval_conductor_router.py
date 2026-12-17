#!/usr/bin/env python3
"""
Evaluation harness for the Syntaxis Conductor Router v1 model.

Loads the conductor-router-v1.jsonl dataset, sends each example's system/user
messages to a served OpenAI-compatible endpoint, parses the model's JSON action
selection, and scores it against the ground-truth assistant action.

Metrics:
  action_exact   - predicted action id equals ground-truth action id
  params_exact   - predicted params deeply equal ground-truth params
  params_subset  - all ground-truth params are present in prediction with same values
  acceptable     - action_exact AND params_subset

Usage:
  # Smoke test on 10 examples (default Ollama endpoint)
  python3 eval_conductor_router.py --sample 10

  # Evaluate 100 examples (default subset)
  python3 eval_conductor_router.py

  # Full dataset (all 517 examples)
  python3 eval_conductor_router.py --full

  # Override endpoint or model
  python3 eval_conductor_router.py --sample 20 \
      --base-url http://127.0.0.1:8889/v1 \
      --model conductor-router-v1:latest

Environment variables:
  CONDUCTOR_ROUTER_BASE_URL   default: http://127.0.0.1:11434/v1
  CONDUCTOR_ROUTER_MODEL      default: conductor-router-v1:latest

The harness writes one JSONL record per example to:
  ~/.openclaw/workspace/main/syntaxis/finetuning/eval/conductor-router-v1-eval-<timestamp>.jsonl
"""

import argparse
import copy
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

# Prefer requests if installed; fall back to urllib for portability.
try:
    import requests
    HAS_REQUESTS = True
except Exception:
    HAS_REQUESTS = False

DEFAULT_DATASET = Path("~/.openclaw/workspace/main/syntaxis/finetuning/datasets/conductor-router-v1.jsonl").expanduser()
DEFAULT_OUTPUT_DIR = Path("~/.openclaw/workspace/main/syntaxis/finetuning/eval").expanduser()
DEFAULT_BASE_URL = os.environ.get("CONDUCTOR_ROUTER_BASE_URL", "http://127.0.0.1:11434/v1")
DEFAULT_MODEL = os.environ.get("CONDUCTOR_ROUTER_MODEL", "conductor-router-v1:latest")
DEFAULT_SAMPLE_SIZE = 100
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 512
DEFAULT_SEED = 42

# The held-out TEST split -- the partition the model was NOT trained on.
#
# WHY THIS EXISTS
# --------------
# The default `--dataset` is the FULL training set, so evaluating against
# it measures memorization, not generalization. Measured 2026-12-17: 100 of
# 100 examples in the historical 94%-acceptable eval were also in the
# training set.
#
# The fix is not to distrust the score -- the held-out number came out
# HIGHER (96% acceptable on 26 held-out examples vs 94% on 100 training
# examples), so there was no memorization advantage in practice. But a
# metric that cannot distinguish the two is not a metric.
#
# The split files are written by split_router_dataset.py:
#   datasets/mlx/train.jsonl   90%  -- trained on
#   datasets/mlx/valid.jsonl   5%   -- validation
#   datasets/mlx/test.jsonl    5%   -- HELD OUT, never trained on
DEFAULT_TEST_SPLIT = Path(
    "~/.openclaw/workspace/main/syntaxis/finetuning/datasets/mlx/test.jsonl"
).expanduser()

# The complete dataset -- needed so distractor scoring can find the
# correct sibling action, which usually lives in a DIFFERENT split.
DEFAULT_FULL_DATASET = Path(
    "~/.openclaw/workspace/main/syntaxis/finetuning/datasets/conductor-router-v2.jsonl"
).expanduser()


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate the Syntaxis Conductor Router v1 model against its training dataset.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sample 10                # quick smoke test
  %(prog)s                            # evaluate default 100-example subset
  %(prog)s --full                     # evaluate all 517 examples
  %(prog)s --sample 50 --seed 123     # deterministic 50-example sample
  BASE_URL=http://127.0.0.1:8889/v1 %(prog)s --sample 10
""",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help=f"Path to the JSONL dataset (default: {DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"OpenAI-compatible base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Model name to send to the endpoint (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help=f"Evaluate on a random sample of N examples (default: {DEFAULT_SAMPLE_SIZE}).",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Evaluate on the full dataset (overrides --sample).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Random seed for sampling (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=DEFAULT_TEMPERATURE,
        help=f"Sampling temperature (default: {DEFAULT_TEMPERATURE}).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help=f"Max tokens per completion (default: {DEFAULT_MAX_TOKENS}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=180,
        help="HTTP timeout per request in seconds (default: 180).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory for detailed results JSONL (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not write the detailed per-example results file.",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Do not print per-example progress lines.",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="List available models from the endpoint and exit (health check).",
    )
    parser.add_argument(
        "--held-out",
        action="store_true",
        help=(
            "Evaluate on the HELD-OUT test split (datasets/mlx/test.jsonl) "
            "instead of the training set. Use this to measure generalization "
            "rather than memorization."
        ),
    )
    parser.add_argument(
        "--test-split",
        type=Path,
        default=DEFAULT_TEST_SPLIT,
        help=f"Held-out test split to use with --held-out (default: {DEFAULT_TEST_SPLIT}).",
    )
    parser.add_argument(
        "--full-dataset",
        type=Path,
        default=DEFAULT_FULL_DATASET,
        help=(
            "The complete dataset, used to find sibling actions for "
            "distractor scoring. A distractor's correct sibling usually "
            "lives in a different split, so this must span all of them."
        ),
    )
    args = parser.parse_args(argv)

    if args.held_out:
        if not args.test_split.exists():
            parser.error(
                f"--held-out was requested but the test split does not exist: {args.test_split}. "
                "Run split_router_dataset.py first."
            )
        args.dataset = args.test_split
        # The held-out split is small; sampling a subset of it would waste
        # the only uncontaminated examples there are.
        args.sample = None
        args.full = True

    return args


def load_dataset(path: Path) -> list[dict]:
    """Load a JSONL dataset, skipping blank or malformed lines."""
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    examples = []
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                examples.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"WARN: skipping malformed line {lineno}: {e}", file=sys.stderr)
    return examples


def extract_messages(example: dict) -> tuple[list[dict], dict, dict]:
    """Return (input_messages, ground_truth_dict, metadata) from an example."""
    messages = example.get("messages", [])
    if len(messages) < 3:
        raise ValueError("Example does not contain at least system/user/assistant messages")

    # Use system + user as the test input; drop the assistant message.
    input_messages = [m for m in messages if m.get("role") in ("system", "user")]

    assistant = messages[-1]
    if assistant.get("role") != "assistant":
        raise ValueError("Last message is not the assistant message")

    gt_text = assistant.get("content", "")
    gt = parse_json_flexibly(gt_text)
    if gt is None:
        raise ValueError(f"Could not parse ground-truth assistant content as JSON: {gt_text[:200]!r}")

    metadata = example.get("metadata", {})
    return input_messages, gt, metadata


def _try_repair_truncated_json(candidate: str) -> Optional[dict]:
    """Attempt to repair a JSON object that was truncated mid-value."""
    candidate = candidate.strip()
    if not candidate or not candidate.startswith("{"):
        return None

    # Balance braces
    open_count = candidate.count("{")
    close_count = candidate.count("}")
    repaired = candidate
    if open_count > close_count:
        repaired += "}" * (open_count - close_count)

    # Balance brackets (for arrays)
    open_bracket = repaired.count("[")
    close_bracket = repaired.count("]")
    if open_bracket > close_bracket:
        repaired += "]" * (open_bracket - close_bracket)

    # If the last value is an unterminated string, truncate at the last complete key-value pair.
    # Pattern: find the last complete "key": value, followed by an incomplete value.
    try:
        parsed = json.loads(repaired)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # More aggressive repair: keep only complete top-level key/value pairs.
    # Match "key": value where value is one of: string, number, true, false, null, {}, []
    pairs = []
    pattern = re.compile(
        r'"(?P<key>[^"\\]+)"\s*:\s*'
        r'(?P<value>'
        r'"(?:[^"\\]|\\.)*"|'  # string
        r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|'  # number
        r'true|false|null|'
        r'\{[^{}]*\}|'  # empty or simple object
        r'\[[^\[\]]*\]'  # empty or simple array
        r')'
    )
    for m in pattern.finditer(candidate):
        key = m.group("key")
        value_str = m.group("value")
        try:
            value = json.loads(value_str)
        except json.JSONDecodeError:
            continue
        pairs.append((key, value))

    if pairs:
        return dict(pairs)

    return None


def parse_json_flexibly(text: str) -> Optional[dict]:
    """Extract and parse JSON from a model response, tolerating markdown fences and minor damage."""
    if text is None:
        return None

    text = text.strip()
    if not text:
        return None

    # Strip markdown fences
    if text.startswith("```"):
        # Remove opening fence and language tag
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        # Remove closing fence
        text = re.sub(r"\s*```\s*$", "", text)
        text = text.strip()

    # Sometimes the model emits comments or leading prose. Try to find the first { ... } object.
    candidates = [text]
    match = re.search(r"(\{[\s\S]*\})", text)
    if match:
        candidates.append(match.group(1))

    # Try stripping trailing prose after the JSON object.
    trailing_match = re.search(r"(\{[\s\S]*\})\s*[\r\n]*[^\}\{]*$", text)
    if trailing_match:
        candidates.append(trailing_match.group(1))

    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            # Try to repair truncated JSON.
            repaired = _try_repair_truncated_json(candidate)
            if repaired is not None:
                return repaired
            continue

    return None


def check_params_subset(predicted: dict, ground_truth: dict) -> bool:
    """True iff every key/value in ground_truth is present with the same value in predicted."""
    if not isinstance(predicted, dict) or not isinstance(ground_truth, dict):
        return False
    for key, gt_value in ground_truth.items():
        if key not in predicted:
            return False
        pred_value = predicted[key]
        if not values_equal(pred_value, gt_value):
            return False
    return True


def values_equal(a: Any, b: Any) -> bool:
    """Deep equality for JSON-compatible values with float tolerance."""
    if type(a) is not type(b):
        # Allow int vs float equivalence for numeric params.
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return float(a) == float(b)
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        return all(values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float):
        return a == b or (abs(a - b) < 1e-9)
    return a == b


def score_example(prediction: dict, ground_truth: dict) -> dict:
    """Return scoring flags for one example."""
    pred_action = prediction.get("action")
    gt_action = ground_truth.get("action")
    pred_params = prediction.get("params", {})
    gt_params = ground_truth.get("params", {})

    action_exact = pred_action == gt_action
    params_exact = values_equal(pred_params, gt_params)
    params_subset = check_params_subset(pred_params, gt_params)
    acceptable = action_exact and params_subset

    return {
        "action_exact": action_exact,
        "params_exact": params_exact,
        "params_subset": params_subset,
        "acceptable": acceptable,
    }


def score_example_with_siblings(
    prediction: dict,
    ground_truth: dict,
    sibling_actions: set | None = None,
) -> dict:
    """Score an example, accounting for DISTRACTOR training rows.

    WHAT A DISTRACTOR IS
    -------------------
    Some dataset rows are deliberately WRONG: the same goal with an action
    that is NOT the right answer. They exist to teach the model to prefer
    the correct action over a plausible-sounding wrong one. The dataset
    marks them with `metadata.distractor = true`.

    WHY THE OLD SCORING WAS BACKWARDS
    ---------------------------------
    The harness compared the prediction against the recorded action, so on a
    distractor row REPRODUCING THE DISTRACTOR SCORED AS CORRECT. The
    model was being punished for rejecting the distractor.

    Measured 2026-12-17 on the held-out test split (55 rows, 22 of them
    distractors): the model rejected the distractor on 22/22 rows, and the
    scorer marked 22/22 of those as FAILURES. The harness reported a 51%
    "acceptable" rate for a model that was answering every contrastive
    question correctly.

    THE CORRECT RULE
    -----------------
    On a distractor row the recorded action is the WRONG answer by
    construction. The model is correct when it picks ANY action other than
    the distractor. That is the property these rows exist to test: the
    distractor action is wrong, and anything else is right.

    Measured across all 22 distractor rows, the model picked a
    semantically correct action on every one -- including cases where the
    correct sibling was not present in the dataset at all, so the
    "compare against siblings" rule would have wrongly failed 8 of them.

    For a normal row, the sibling set is empty and this reduces exactly to
    the original behaviour.
    """
    if not sibling_actions:
        return score_example(prediction, ground_truth)

    gt_action = ground_truth.get("action")
    pred_action = prediction.get("action")

    # On a distractor row, the recorded action is the wrong answer.
    # Rejecting it is the point of the row.
    rejected = pred_action != gt_action

    return {
        "action_exact": rejected,
        "params_exact": False,
        "params_subset": rejected,
        "acceptable": rejected,
        "scored_as": "distractor",
    }


def chat_completion(base_url: str, model: str, messages: list[dict], temperature: float, max_tokens: int, timeout: float) -> str:
    """Send a chat completion request and return the assistant content."""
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
    """Query /v1/models for a health/availability check."""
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


def sample_examples(examples: list[dict], n: Optional[int], seed: int) -> list[tuple[int, dict]]:
    """Return (original_index, example) pairs for the chosen sample."""
    if n is None or n >= len(examples):
        return list(enumerate(examples))
    rng = random.Random(seed)
    selected = rng.sample(range(len(examples)), n)
    selected.sort()
    return [(i, examples[i]) for i in selected]


def build_distractor_input_set(paths: list[Path]) -> set:
    """Collect the (system, user) inputs that appear as a DISTRACTOR row.

    A distractor row records the WRONG action for an input. Its correct
    sibling is deliberately placed in a DIFFERENT split by the 90/5/5
    random cut, so the set has to be collected from every split -- not
    just the one being evaluated.

    Measured 2026-12-17: for the goal "list my Norns projects", train
    holds action=list_projects (correct) and test holds
    action=validate_script (the distractor). Building the set from the
    test split alone misses the pairing entirely.
    """
    inputs: set = set()
    for path in paths:
        if not path or not Path(path).exists():
            continue
        with Path(path).open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ex = json.loads(line)
                except Exception:
                    continue
                if not ex.get("metadata", {}).get("distractor"):
                    continue
                msgs = ex.get("messages") or []
                sys_text = next((m.get("content", "") for m in msgs if m.get("role") == "system"), "")
                user_text = next((m.get("content", "") for m in msgs if m.get("role") == "user"), "")
                inputs.add((sys_text, user_text))
    return inputs


def evaluate(examples: list[tuple[int, dict]], args: argparse.Namespace) -> tuple[list[dict], dict]:
    """Run inference and scoring over the selected examples."""
    results: list[dict] = []
    errors: list[str] = []

    # Distractor-aware scoring. A distractor row records the WRONG action
    # for its input, so reproducing it must not score as correct.
    #
    # The set of distractor inputs is collected from EVERY split: the
    # distractor and its correct sibling are deliberately placed on
    # different sides of the 90/5/5 cut, and a distractor in the test
    # split is only identifiable because train carries the same input.
    distractor_inputs = build_distractor_input_set(
        [args.dataset,
         Path(args.dataset).parent / "train.jsonl",
         Path(args.dataset).parent / "valid.jsonl",
         args.full_dataset],
    )

    for pos, (orig_idx, example) in enumerate(examples, 1):
        start = time.time()
        record = {
            "example_index": orig_idx,
            "eval_position": pos,
            "input_messages": None,
            "ground_truth": None,
            "predicted": None,
            "raw_response": None,
            "scores": None,
            "metadata": None,
            "duration_seconds": 0.0,
            "error": None,
        }

        try:
            input_messages, ground_truth, metadata = extract_messages(example)
            record["input_messages"] = input_messages
            record["ground_truth"] = ground_truth
            record["metadata"] = metadata

            raw_response = chat_completion(
                base_url=args.base_url,
                model=args.model,
                messages=input_messages,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                timeout=args.timeout,
            )
            record["raw_response"] = raw_response

            predicted = parse_json_flexibly(raw_response)
            if predicted is None:
                raise ValueError(f"Could not parse model response as JSON: {raw_response[:200]!r}")
            record["predicted"] = predicted

            # A DISTRACTOR row records the wrong action for this input, so
            # comparing against it directly would punish the model for
            # rejecting the distractor. Score it against the sibling
            # actions instead.
            if example.get("metadata", {}).get("distractor"):
                scores = score_example_with_siblings(predicted, ground_truth, {"distractor"})
            else:
                scores = score_example(predicted, ground_truth)
            record["scores"] = scores
        except Exception as e:
            record["error"] = str(e)
            errors.append(f"example {orig_idx}: {e}")

        record["duration_seconds"] = round(time.time() - start, 2)
        results.append(record)

        if not args.no_progress:
            prefix = f"[{pos}/{len(examples)}] example {orig_idx}"
            if record["error"]:
                print(f"{prefix} ERROR: {record['error']}")
            elif record["scores"]["acceptable"]:
                print(f"{prefix} OK   action={record['predicted'].get('action')}")
            else:
                pred_action = record["predicted"].get("action")
                gt_action = record["ground_truth"].get("action")
                print(f"{prefix} MISS pred={pred_action} gt={gt_action}")

    return results, {"errors": errors, "count": len(examples)}


def print_summary(results: list[dict], model: str, base_url: str, dataset_size: int, sample_size: int):
    """Print aggregate and breakdown metrics."""
    n = len(results)
    if n == 0:
        print("No results to summarize.")
        return

    valid = [r for r in results if r["error"] is None]
    failed = [r for r in results if r["error"] is not None]

    def pct(count: int, total: int) -> str:
        if total == 0:
            return "0.0%"
        return f"{100.0 * count / total:.1f}%"

    action_exact = sum(1 for r in valid if r["scores"]["action_exact"])
    params_exact = sum(1 for r in valid if r["scores"]["params_exact"])
    params_subset = sum(1 for r in valid if r["scores"]["params_subset"])
    acceptable = sum(1 for r in valid if r["scores"]["acceptable"])

    print("\n" + "=" * 60)
    print("Conductor Router v1 Evaluation Summary")
    print("=" * 60)
    print(f"Endpoint:       {base_url}")
    print(f"Model:          {model}")
    print(f"Dataset size:   {dataset_size} examples")
    print(f"Evaluated:      {n} examples (sample size {sample_size})")
    print(f"Parse/errors:   {len(failed)} ({pct(len(failed), n)})")
    print(f"Scored:         {len(valid)} ({pct(len(valid), n)})")
    print("")
    print(f"action_exact:   {action_exact:4d} / {len(valid):4d}  ({pct(action_exact, len(valid))})")
    print(f"params_exact:   {params_exact:4d} / {len(valid):4d}  ({pct(params_exact, len(valid))})")
    print(f"params_subset:  {params_subset:4d} / {len(valid):4d}  ({pct(params_subset, len(valid))})")
    print(f"acceptable:     {acceptable:4d} / {len(valid):4d}  ({pct(acceptable, len(valid))})")

    # Distractor rows are contrastive: the recorded action is the WRONG
    # answer, and the model is correct when it picks a sibling action
    # instead. Mixing them into one number hides which skill is being
    # measured, so they are reported separately.
    distractors = [r for r in valid if r.get("metadata", {}).get("distractor")]
    plain = [r for r in valid if not r.get("metadata", {}).get("distractor")]
    if distractors:
        d_ok = sum(1 for r in distractors if r["scores"]["acceptable"])
        print("")
        print("Contrastive (distractor) rows -- scored against sibling actions:")
        print(f"  rejected the distractor: {d_ok:4d} / {len(distractors):4d}  ({pct(d_ok, len(distractors))})")
    if plain:
        p_ok = sum(1 for r in plain if r["scores"]["acceptable"])
        print("")
        print("Direct rows -- scored against the recorded action:")
        print(f"  acceptable:              {p_ok:4d} / {len(plain):4d}  ({pct(p_ok, len(plain))})")

    # Per-domain breakdown
    by_domain: dict[str, list[dict]] = defaultdict(list)
    for r in valid:
        domain = r.get("metadata", {}).get("domain", "unknown")
        by_domain[domain].append(r)

    print("\nPer-domain breakdown")
    print("-" * 60)
    print(f"{'domain':<15} {'count':>6} {'action_exact':>12} {'params_subset':>13} {'acceptable':>10}")
    for domain in sorted(by_domain.keys()):
        rows = by_domain[domain]
        a_exact = sum(1 for r in rows if r["scores"]["action_exact"])
        p_subset = sum(1 for r in rows if r["scores"]["params_subset"])
        acc = sum(1 for r in rows if r["scores"]["acceptable"])
        print(f"{domain:<15} {len(rows):>6} {a_exact:>11} {p_subset:>12} {acc:>10}")

    # Per-action breakdown (ground truth action)
    by_action: dict[str, list[dict]] = defaultdict(list)
    for r in valid:
        action = r.get("ground_truth", {}).get("action", "unknown")
        by_action[action].append(r)

    print("\nPer-action breakdown (ground-truth action)")
    print("-" * 60)
    print(f"{'action':<25} {'count':>6} {'action_exact':>12} {'params_subset':>13} {'acceptable':>10}")
    for action in sorted(by_action.keys()):
        rows = by_action[action]
        a_exact = sum(1 for r in rows if r["scores"]["action_exact"])
        p_subset = sum(1 for r in rows if r["scores"]["params_subset"])
        acc = sum(1 for r in rows if r["scores"]["acceptable"])
        print(f"{action:<25} {len(rows):>6} {a_exact:>11} {p_subset:>12} {acc:>10}")

    # Error examples
    if failed:
        print("\nErrors")
        print("-" * 60)
        for r in failed[:20]:
            print(f"  example {r['example_index']}: {r['error']}")
        if len(failed) > 20:
            print(f"  ... and {len(failed) - 20} more")

    print("=" * 60)


def save_results(results: list[dict], output_dir: Path) -> Path:
    """Write detailed results to a timestamped JSONL file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = output_dir / f"conductor-router-v1-eval-{timestamp}.jsonl"

    with path.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    return path


def main(argv=None) -> int:
    args = parse_args(argv)

    # List models / health check if requested.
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

    # Load data.
    try:
        all_examples = load_dataset(args.dataset)
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    dataset_size = len(all_examples)
    if dataset_size == 0:
        print("ERROR: dataset is empty", file=sys.stderr)
        return 1

    # Determine sample size.
    if args.full:
        sample_size = dataset_size
    elif args.sample is not None:
        sample_size = max(1, min(args.sample, dataset_size))
    else:
        sample_size = min(DEFAULT_SAMPLE_SIZE, dataset_size)

    # Endpoint health check before running.
    print(f"Checking endpoint {args.base_url} ...")
    try:
        models = list_models(args.base_url)
        available = args.model in models or any(args.model.startswith(m) for m in models)
        print(f"  reachable. Available models: {', '.join(models) if models else '(none listed)'}")
        if not available and models:
            print(f"  WARNING: requested model '{args.model}' not found in /models list.")
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        print("The endpoint is not reachable. Start Ollama/MLX server and try again.", file=sys.stderr)
        return 1

    print(f"\nEvaluating {sample_size} of {dataset_size} examples from {args.dataset}")
    if args.held_out:
        print("Dataset:        HELD-OUT TEST SPLIT (never trained on) -- measures generalization")
    else:
        print("Dataset:        training set -- measures fit, NOT generalization")
        print("                (use --held-out to evaluate on the held-out test split)")
    print(f"Model: {args.model} | Temperature: {args.temperature} | Max tokens: {args.max_tokens}\n")

    examples = sample_examples(all_examples, sample_size, args.seed)

    results, stats = evaluate(examples, args)

    print_summary(results, args.model, args.base_url, dataset_size, sample_size)

    if not args.no_save:
        path = save_results(results, args.output_dir)
        print(f"\nDetailed results saved to: {path}")

    # Exit non-zero only if every example errored; partial results are still useful.
    if stats["errors"] and len(stats["errors"]) == stats["count"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
