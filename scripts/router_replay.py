#!/usr/bin/env python3
"""Replay curated traffic through the Polly Router and report routing verdicts.

WHY THIS EXISTS
---------------
The router's routing decisions were, until 2026-12-18, unlearnable: the
decision log recorded what the router decided and whether the request
succeeded, but nothing said whether the DECISION was right. A request
that succeeded only after the chain escalated was indistinguishable from
one that succeeded on the first provider.

The router now records `routeVerdict` (`good` / `fallback` / `bad`) and
`attempts` on every routing decision. This harness generates traffic
DESIGNED to produce fallbacks -- the interesting case -- so the router's
policy can be measured against known-hard inputs rather than whatever
happens to arrive.

WHAT IT DOES

For each curated case it:
  1. sends the request to the router
  2. reads back the routing decision the router recorded
  3. compares the verdict to what the case EXPECTED
  4. writes a per-case result row

The cases live in `router-traffic-cases.json`. They are chosen to probe
the boundaries the router actually has:

  - LIGHT requests that should stay local
  - MEDIUM/HEAVY requests that should escalate
  - agentic tool-use requests (the router excludes weak tool callers)
  - requests whose context does or does not fit the local models

WHAT IT DOES NOT DO

It does not train anything and it does not change router configuration.
It measures. A case that produces `fallback` when it expected `good` is
a candidate for a routing-policy change; a case that produces `fallback`
when it expected `fallback` is the router working as designed.

Usage:
    python3 router_replay.py                    # run all cases
    python3 router_replay.py --sample 10        # run a subset
    python3 router_replay.py --dry-run          # print the cases only
    python3 router_replay.py --out results.jsonl
"""

import argparse
import collections
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_CASES = HERE / "router-traffic-cases.json"
DEFAULT_OUT = HERE / "router-replay-results.jsonl"
DEFAULT_ROUTER = os.environ.get("POLLY_ROUTER_URL", "http://127.0.0.1:4200")

# The router's METRICS file -- this is where the routing decision is
# recorded, with its verdict.
#
# NOT the router log. The log's "routing" event carries complexity,
# target and the skill/vault signals, but NOT the verdict -- that is
# written to the metrics JSONL by recordRoutingDecision.
#
# Measured 2026-12-18: the first version of this harness read the log
# and every case came back with verdict=None, because the field was
# never going to be there.
ROUTER_METRICS = pathlib.Path(
    os.environ.get(
        "POLLY_ROUTER_METRICS",
        os.path.expanduser("~/.openclaw/workspace/system/polly-metrics.jsonl"),
    )
)


def http_post_json(url, payload, timeout=120):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def read_tail(path, lines=400):
    """Return the last N lines of a log file, tolerating a missing file."""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            return f.readlines()[-lines:]
    except FileNotFoundError:
        return []


def parse_routing_decisions(lines):
    """Extract routing_decision events from metrics JSONL lines."""
    out = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("event") != "routing_decision":
            continue
        out.append(d)
    return out


def run_case(case, router_url, dry_run=False):
    """Send one case and return its observed routing behaviour."""
    payload = {
        "model": case.get("model", "auto"),
        "messages": case["messages"],
    }
    if case.get("tools"):
        payload["tools"] = case["tools"]
    if case.get("max_tokens"):
        payload["max_tokens"] = case["max_tokens"]
    if case.get("stream") is not None:
        payload["stream"] = case["stream"]

    if dry_run:
        return {
            "case": case["id"],
            "dry_run": True,
            "expected": case.get("expect_verdict"),
        }

    started = time.time()
    error = None
    body = ""
    try:
        body = http_post_json(
            f"{router_url.rstrip('/')}/v1/chat/completions", payload,
            timeout=case.get("timeout", 120),
        )
    except urllib.error.HTTPError as e:
        error = f"HTTP {e.code}"
        try:
            error += f": {e.read().decode('utf-8')[:200]}"
        except Exception:
            pass
    except Exception as e:
        error = str(e)

    return {
        "case": case["id"],
        "label": case.get("label"),
        "expected": case.get("expect_verdict"),
        "expect_target": case.get("expect_target"),
        "error": error,
        "elapsed_s": round(time.time() - started, 2),
        "response_bytes": len(body),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", type=pathlib.Path, default=DEFAULT_CASES)
    ap.add_argument("--router-url", default=DEFAULT_ROUTER)
    ap.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    ap.add_argument("--sample", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--seed", type=int, default=3407)
    args = ap.parse_args()

    if not args.cases.exists():
        print(f"ERROR: cases file not found: {args.cases}", file=sys.stderr)
        return 1

    cases = json.loads(args.cases.read_text())
    if isinstance(cases, dict):
        cases = cases.get("cases", [])
    if not cases:
        print("ERROR: no cases found", file=sys.stderr)
        return 1

    if args.sample is not None and args.sample < len(cases):
        import random
        rng = random.Random(args.seed)
        cases = rng.sample(cases, args.sample)
        cases.sort(key=lambda c: c["id"])

    print(f"router replay: {len(cases)} cases against {args.router_url}")
    print("")

    if args.dry_run:
        for c in cases:
            goal = next((m.get("content", "") for m in reversed(c["messages"])
                         if m.get("role") == "user"), "")
            print(f"  {c['id']:34} {c.get('label',''):26} expect={c.get('expect_verdict','?')}")
            print(f"      goal: {goal[:88]}")
        return 0

    # Snapshot the log so we only read lines written by THIS run.
    metrics_before = len(read_tail(ROUTER_METRICS, 5000))

    results = []
    for c in cases:
        r = run_case(c, args.router_url)
        # Record the START time of the request. The router's metrics
        # event is written when the request finishes, so the matching
        # decision is the first one at or after this timestamp. Matching
        # by INDEX is fragile: any other traffic during the run (a
        # health check, a cron) shifts the alignment and every case
        # gets the wrong verdict.
        r["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
        results.append(r)
        status = "ok" if not r.get("error") else f"ERR {r['error'][:50]}"
        print(f"  {r['case']:34} {r['elapsed_s']:>6}s  {status}")

    # Read back the routing decisions the router recorded for these runs.
    tail = read_tail(ROUTER_METRICS, 5000)
    new_lines = tail[metrics_before:] if len(tail) > metrics_before else tail
    decisions = parse_routing_decisions(new_lines)

    print("")
    print(f"routing decisions observed: {len(decisions)}")
    verdicts = collections.Counter(d.get("routeVerdict") for d in decisions)
    targets = collections.Counter(d.get("target") for d in decisions)
    print(f"  verdicts: {dict(verdicts)}")
    print(f"  targets : {dict(targets)}")

    # Join each case to the routing decision recorded for it.
    #
    # Match on time, not index: the first decision at or after the
    # request started. A case that produced no decision (the request
    # failed before routing) is left without a verdict rather than
    # silently inheriting a neighbour's.
    by_case = []
    used = set()
    for r in results:
        d = None
        started = r.get("started_at", "")
        for idx, cand in enumerate(decisions):
            if idx in used:
                continue
            if cand.get("ts", "") >= started:
                d = cand
                used.add(idx)
                break
        row = dict(r)
        if d:
            row["observed_verdict"] = d.get("routeVerdict")
            row["observed_target"] = d.get("target")
            row["observed_complexity"] = d.get("complexity")
            row["observed_provider"] = d.get("provider")
            row["attempts"] = d.get("attempts")
            if r.get("expected") and d.get("routeVerdict") != r["expected"]:
                row["MISMATCH"] = True
        by_case.append(row)

    with args.out.open("a", encoding="utf-8") as f:
        for row in by_case:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    mismatches = [r for r in by_case if r.get("MISMATCH")]
    print("")
    print(f"results written to {args.out}")
    print(f"  cases run        : {len(by_case)}")
    print(f"  verdict mismatches: {len(mismatches)}")
    for r in mismatches:
        print(f"    {r['case']}: expected {r.get('expected')}, got {r.get('observed_verdict')}"
              f" (target {r.get('observed_target')}, attempts {r.get('attempts')})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
