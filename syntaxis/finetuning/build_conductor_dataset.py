#!/usr/bin/env python3
"""Derive ground-truth labels for conductor traces and emit a training dataset.

WHY THIS EXISTS
---------------
The conductor writes a trace per step -- goal, action menu, what the model
picked, the gates, the outcome. That trace file is described in the code as
"the raw material for the next retraining round", but two things stopped it
from ever being usable:

  1. NOTHING CONSUMED IT. The trace writer existed; the reader did not.
     Measured 2026-12-18: 9 traces, all from one run on 2026-12-15.

  2. THERE WAS NO LABEL. The trace records `parsed_action` (what the model
     chose) and `ground_truth` (always null -- the parameter is accepted
     and never populated). Without a label there is nothing to score, so
     there is nothing to train on.

This script supplies the label.

WHERE THE LABEL COMES FROM
--------------------------
Each domain manifest declares every action with its `triggers` -- the
natural-language phrases that should select that action. The goal in a
trace is matched against those triggers, so the correct action for a step
is DERIVED, not guessed.

  matched a trigger of action X   -> ground truth is X
  matched nothing                 -> ground truth is null, and the step is
                                     dropped (an unmatched goal may simply
                                     need a different action, and a wrong
                                     label is worse than no label)

MATCHING
--------
Trigger phrases are matched against the goal, case-insensitively, on word
boundaries. A trigger only counts when it appears in the goal as a whole
phrase -- "review state" must not match "review the state of the matrix".

WHERE THE SCORE IS WRITTEN
---------------------------
Each trace becomes one JSONL row with the score attached:

  score      1 if the model's action matched the derived truth
  scored     true/false
  correct    true/false

Rows with no derived truth are skipped, and the counts are reported so a
shrinking yield is visible rather than silent.

Usage:
    python3 build_conductor_dataset.py                       # all traces
    python3 build_conductor_dataset.py --min-scores 100
    python3 build_conductor_dataset.py --out datasets/x.jsonl
"""

import argparse
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_TRACES_DIR = HERE / "datasets" / "real-traces"
DEFAULT_OUT = HERE / "datasets" / "conductor-traces-labeled.jsonl"
DEFAULT_DOMAINS = HERE.parent / "conductor" / "domains"


def load_manifests(domains_dir: pathlib.Path) -> dict:
    """Map domain id -> {action_id: [triggers]}."""
    out = {}
    if not domains_dir.exists():
        return out
    for d in sorted(domains_dir.iterdir()):
        mf = d / "manifest.json"
        if not mf.exists():
            continue
        try:
            m = json.loads(mf.read_text())
        except Exception:
            continue
        triggers = {}
        for a in m.get("actions", []):
            trig = a.get("triggers") or []
            if trig:
                triggers[a["id"]] = trig
        if triggers:
            out[d.name] = triggers
    return out


def normalize(text: str) -> str:
    """Lowercase and collapse punctuation to single spaces."""
    text = (text or "").lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def derive_truth(goal: str, triggers: dict) -> tuple:
    """Return (action_id, matched_trigger) for a goal, or (None, None).

    Longest trigger wins, so "review story state" beats "review state"
    when both appear. Ties are broken alphabetically so the result is
    deterministic.
    """
    g = normalize(goal)
    if not g:
        return None, None
    best = None
    best_len = -1
    for action_id, phrases in triggers.items():
        for phrase in phrases:
            p = normalize(phrase)
            if not p:
                continue
            # Whole-phrase match on word boundaries.
            if re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", g):
                if len(p) > best_len:
                    best = (action_id, phrase)
                    best_len = len(p)
                elif len(p) == best_len and best and action_id < best[0]:
                    best = (action_id, phrase)
    return best if best else (None, None)


def build(trace_path: pathlib.Path, manifests: dict) -> list:
    """Derive labels for one trace file and return the labeled rows."""
    rows = []
    with trace_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                t = json.loads(line)
            except Exception:
                continue

            domain = t.get("domain")
            triggers = manifests.get(domain, {})
            if not triggers:
                continue

            # The goal is what the step is trying to achieve. On later
            # steps it is restated as "Step N. Goal: <goal>".
            goal = t.get("goal", "")
            user_msg = t.get("user_message", "")
            m = re.search(r"Step\s+\d+\.\s*Goal:\s*(.+)", user_msg, re.S)
            if m:
                goal = m.group(1).strip()

            truth, matched = derive_truth(goal, triggers)
            if not truth:
                continue

            picked = t.get("parsed_action")
            correct = picked == truth

            rows.append({
                "timestamp": t.get("timestamp"),
                "domain": domain,
                "goal": goal,
                "step": t.get("step"),
                "system_prompt": t.get("system_prompt"),
                "user_message": t.get("user_message"),
                "model_response": t.get("model_response"),
                "parsed_action": picked,
                "parsed_params": t.get("parsed_params") or {},
                "reasoning": t.get("reasoning"),
                "ground_truth": truth,
                "matched_trigger": matched,
                "outcome": t.get("outcome"),
                "gate_results": t.get("gate_results") or [],
                "scored": True,
                "correct": correct,
                "score": 1 if correct else 0,
            })
    return rows


def to_training_row(trace: dict) -> dict:
    """Convert a labeled trace into the training dataset's row format.

    The training rows use:
        {"messages": [{"role": ..., "content": ...}, ...],
         "metadata": {...}}

    The trace already has the same shape -- the conductor's system
    prompt is the training row's system message, and the step's user
    message is the training row's user message. The assistant message is
    the DERIVED ground truth, not what the model picked.

    That last part is the point: a row that taught the model what it
    already said would reinforce a wrong answer. A row built from the
    derived truth teaches the RIGHT answer.

    Only correct rows are emitted as training data by default. A row
    where the model was wrong is a candidate for a CONTRASTIVE example
    (the wrong action as the recorded target), which is how the existing
    dataset teaches the model to reject a plausible wrong answer -- but
    that is a deliberate step, not something to do silently here.
    """
    truth_params = trace.get("truth_params") or {}
    assistant = {
        "action": trace["ground_truth"],
        "params": truth_params,
        "reasoning": trace.get("truth_reasoning")
        or ("Goal matches the trigger for this action."),
    }
    return {
        "messages": [
            {"role": "system", "content": trace.get("system_prompt", "")},
            {"role": "user", "content": trace.get("user_message", "")},
            {"role": "assistant", "content": json.dumps(assistant, indent=2)},
        ],
        "metadata": {
            "domain": trace.get("domain"),
            "domain_name": trace.get("domain"),
            "goal": trace.get("goal"),
            "selected_action": trace["ground_truth"],
            "step": trace.get("step"),
            "synthetic": False,
            "source": "real_trace_derived_ground_truth",
            "matched_trigger": trace.get("matched_trigger"),
            "model_picked": trace.get("parsed_action"),
            "was_correct": trace.get("correct"),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traces-dir", type=pathlib.Path, default=DEFAULT_TRACES_DIR)
    ap.add_argument("--domains-dir", type=pathlib.Path, default=DEFAULT_DOMAINS)
    ap.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    ap.add_argument("--min-scores", type=int, default=0,
                    help="exit non-zero if fewer than this many scored rows")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.traces_dir.exists():
        print(f"ERROR: traces dir not found: {args.traces_dir}", file=sys.stderr)
        return 1

    manifests = load_manifests(args.domains_dir)
    if not manifests:
        print(f"ERROR: no domain manifests found in {args.domains_dir}", file=sys.stderr)
        return 1
    print(f"loaded {len(manifests)} domain manifest(s): {', '.join(sorted(manifests))}")

    trace_files = sorted(args.traces_dir.glob("conductor-traces-*.jsonl"))
    if not trace_files:
        print(f"ERROR: no trace files in {args.traces_dir}", file=sys.stderr)
        return 1

    all_rows = []
    total_traces = 0
    for tf in trace_files:
        rows = build(tf, manifests)
        total_traces += sum(1 for _ in tf.open("r", encoding="utf-8"))
        print(f"  {tf.name}: {len(rows)} labeled of {total_traces} traces so far")
        all_rows.extend(rows)

    if not all_rows:
        print("")
        print("ERROR: no traces could be labeled.")
        print("  Either the goals do not match any manifest trigger, or the")
        print("  trace files are empty. A trace with no derivable truth is")
        print("  DROPPED rather than labeled with a guess -- a wrong label")
        print("  is worse than no label.")
        return 1

    correct = sum(1 for r in all_rows if r["correct"])
    by_domain = collections.Counter(r["domain"] for r in all_rows)
    by_action = collections.Counter(r["ground_truth"] for r in all_rows)

    print("")
    print(f"labeled rows: {len(all_rows)}")
    print(f"  correct: {correct}/{len(all_rows)} ({100.0*correct/len(all_rows):.0f}%)")
    print(f"  by domain: {dict(by_domain)}")
    print(f"  by truth action: {dict(by_action)}")

    # Where the model disagreed, ranked -- these are the training signal.
    wrong = collections.Counter(
        (r["ground_truth"], r["parsed_action"])
        for r in all_rows if not r["correct"]
    )
    if wrong:
        print("")
        print("  most common confusions (truth -> picked):")
        for (truth, picked), n in wrong.most_common(8):
            print(f"    {truth} -> {picked}: {n}")

    if args.dry_run:
        print("")
        print("dry run: nothing written")
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for r in all_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("")
    print(f"wrote {len(all_rows)} labeled rows to {args.out}")

    # Emit the training rows: the same steps, but with the DERIVED truth
    # as the assistant message.
    if not args.dry_run:
        train_rows = [to_training_row(r) for r in all_rows if r.get("correct")]
        train_out = args.out.with_name(args.out.stem + "-training.jsonl")
        with train_out.open("w", encoding="utf-8") as f:
            for r in train_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"wrote {len(train_rows)} training rows to {train_out}")
        if len(train_rows) < len(all_rows):
            print(f"  ({len(all_rows) - len(train_rows)} rows where the model was wrong"
                  f" are labeled but NOT emitted as training data)")

    if len(all_rows) < args.min_scores:
        print(f"ERROR: only {len(all_rows)} scored rows, wanted {args.min_scores}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
