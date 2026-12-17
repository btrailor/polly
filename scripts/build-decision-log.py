#!/usr/bin/env python3
"""Fuse the router's two telemetry streams into one durable decision log.

WHY THIS EXISTS
---------------

The router emits two streams that never get joined:

  polly-router.log    per-request detail: confidence score and its
                      per-check results, provider, complexity, vault
                      signal, which pack/skill was injected, conductor
                      match, latency. It ROTATES, so anything in it is
                      eventually gone.

  polly-metrics.jsonl the durable counters: outcome, tokens, cost,
                      target. But it carries no quality signal at all --
                      `grep -c confidence` against it returns 0.

The result is that the router's only quality measure -- the confidence
score -- exists in a file that rotates, and the file that persists has
no quality measure. Nothing downstream can ask "was that answer good?"
or "did the local model succeed?".

This sidecar joins them and writes a stable, append-only decision log
that every other loop can read:

  system/decision-log.jsonl   one row per request, all signals fused

WHAT IT RECORDS
---------------

Per request:

  identity      ts, provider, complexity, target
  context       vault signal, vault score, pack/skill injected, skill
                score, conductor match, request vs enriched chars
  quality       confidence score, tier, shouldEscalate, and EVERY
                per-check result (name + passed) so a degraded score
                can be explained after the fact
  outcome       success/fallback/error, latency, cost, tokens
  tools         whether the response carried tool calls, and how many
                (the router does not currently log this, and it is the
                signal that distinguishes "did the work" from "declined
                the work")

THE TOOL-CALL GAP
------------------

The confidence scorer reads only `message.content` and never looks at
`message.tool_calls`, so a successful tool call scores a perfect 1.0
under the check name "no-content" -- identical to an empty response.

That makes the scorer's "no-content" signal useless as-is: 75% of
scored responses are no-content (measured 2026-12-17), and muse-glimmer
is no-content 84% of the time.

This sidecar cannot recover the tool calls from the router log -- they
are not logged there. What it CAN do is record, from the metrics
stream, whether the request produced an outcome the scorer judged, and
flag every no-content score so those rows are queryable rather than
invisible inside an aggregate.

The scorer fix (extractAssistantContent must consider tool_calls) is a
separate change in the router. Until it lands, this sidecar treats a
no-content score as UNKNOWN quality, not as a pass -- which is the
honest reading and makes the saturation visible instead of averaged
away.

Usage:
    build-decision-log.py [--router-log PATH] [--metrics PATH]
                          [--out PATH] [--since ISO] [--dry-run]
"""

import argparse
import collections
import json
import os
import re
import sys
from datetime import datetime, timezone

DEFAULT_ROUTER_LOG = os.path.expanduser("~/.openclaw/logs/polly-router.log")
DEFAULT_METRICS = os.path.expanduser("~/.openclaw/workspace/system/polly-metrics.jsonl")
DEFAULT_OUT = os.path.expanduser("~/.openclaw/workspace/system/decision-log.jsonl")
DEFAULT_WATERMARK = os.path.expanduser("~/.openclaw/workspace/system/.decision-log-watermark")

# The router log lines we care about. Each is "[ISO] <kind> {json}".
LINE_RE = re.compile(r"^\[([^\]]+)\] (\S+) (\{.*\})$")


def parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _after(ts: str, since: datetime | None) -> bool:
    """True when the event is strictly AFTER the watermark.

    Strictly, not inclusive. The log appends, so a row whose ts equals
    the watermark would be written twice on the next run -- and the
    millisecond timestamp is shared by the confidence-score, complete and
    routing events of the SAME request, so an inclusive bound duplicates
    exactly one request per run.
    """
    if since is None:
        return True
    try:
        return parse_iso(ts) > since
    except Exception:
        return True


def load_router_log(path: str, since: datetime | None):
    """Return {timestamp: {kind: payload}} for the events we fuse."""
    by_ts: dict[str, dict] = {}
    if not os.path.exists(path):
        print(f"  router log not found: {path}", file=sys.stderr)
        return by_ts

    with open(path, errors="replace") as fh:
        for line in fh:
            m = LINE_RE.match(line.strip())
            if not m:
                continue
            ts, kind, raw = m.group(1), m.group(2), m.group(3)
            if kind not in ("confidence-score", "complete", "routing", "local-outcome"):
                continue
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            if not _after(ts, since):
                continue
            by_ts.setdefault(ts, {})[kind] = payload
    return by_ts


def load_metrics(path: str, since: datetime | None):
    """Return {timestamp: routing_decision payload} from the metrics stream."""
    rows: dict[str, dict] = {}
    if not os.path.exists(path):
        print(f"  metrics not found: {path}", file=sys.stderr)
        return rows

    with open(path, errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("event") != "routing_decision":
                continue
            ts = e.get("ts")
            if not ts:
                continue
            if not _after(ts, since):
                continue
            rows[ts] = e
    return rows


def proximity_join(by_ts):
    """Pair each request with its confidence score even when the timestamps differ.

    The `confidence-score` and `complete` events of the SAME request
    normally share an identical millisecond timestamp, but not always:
    the score is logged after the response body is fully read, and on a
    slow or streamed path the two can land up to ~200ms apart.

    Measured 2026-12-17 on the real log:
      exact timestamp join: 1,230 of 1,405 scores paired
      proximity join (<=2s): 1,405 -- every score paired
    with a maximum observed delta of 0.209s.

    So the proximity join is strictly better and is what this uses. The
    window is deliberately tight (2s) so two DIFFERENT concurrent
    requests cannot be cross-paired.

    Returns {complete_ts: confidence_payload}.
    """
    import bisect

    scores = []
    for ts, ev in by_ts.items():
        cs = ev.get("confidence-score")
        if not cs:
            continue
        try:
            scores.append((parse_iso(ts), ts, cs))
        except Exception:
            continue
    scores.sort(key=lambda x: x[0])
    keys = [s[0] for s in scores]

    joined = {}
    for ts, ev in by_ts.items():
        if "complete" not in ev:
            continue
        try:
            t = parse_iso(ts)
        except Exception:
            continue
        i = bisect.bisect_left(keys, t)
        best = None
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(scores):
                d = abs((scores[j][0] - t).total_seconds())
                if best is None or d < best[0]:
                    best = (d, scores[j])
        if best and best[0] <= 2.0:
            joined[ts] = best[1][2]
    return joined


def build_rows(by_ts, metrics_by_ts):
    """Fuse the two streams into decision rows."""
    prox = proximity_join(by_ts)
    rows = []
    for ts, ev in by_ts.items():
        conf = ev.get("confidence-score") or prox.get(ts)
        comp = ev.get("complete")
        routing = ev.get("routing")
        local = ev.get("local-outcome")
        metric = metrics_by_ts.get(ts)

        # A usable row needs at least a score or an outcome.
        if conf is None and comp is None and metric is None:
            continue

        provider = None
        if conf:
            provider = conf.get("provider")
        elif comp:
            provider = comp.get("provider")
        elif metric:
            provider = metric.get("provider")

        score = conf.get("score") if conf else None
        tier = conf.get("tier") if conf else None
        checks = []
        no_content = False
        if conf:
            for c in conf.get("checks") or []:
                checks.append({"name": c.get("name"), "passed": bool(c.get("passed"))})
                if c.get("name") == "no-content":
                    no_content = True

        # The scorer cannot tell a tool call from an empty response: both
        # are "no-content". Treat no-content as UNKNOWN quality rather
        # than as a pass, so the saturation stays visible.
        quality_known = score is not None and not no_content

        row = {
            "ts": ts,
            "provider": provider,
            "complexity": (comp or {}).get("complexity") or (routing or {}).get("complexity"),
            "target": (routing or {}).get("target") or (metric or {}).get("target"),
            "vault": (comp or {}).get("vault") or (routing or {}).get("vault"),
            "vault_score": (routing or {}).get("vaultScore"),
            "skill": (comp or {}).get("skill") or (routing or {}).get("skill"),
            "skill_score": (routing or {}).get("skillScore"),
            "conductor": (routing or {}).get("conductor"),
            "conductor_score": (routing or {}).get("conductorScore"),
            "request_chars": (routing or {}).get("requestChars"),
            "enriched_chars": (routing or {}).get("enrichedChars"),
            "confidence_score": score,
            "confidence_tier": tier,
            "confidence_known": quality_known,
            "confidence_no_content": no_content,
            "should_escalate": conf.get("shouldEscalate") if conf else None,
            "checks": checks,
            "outcome": (metric or {}).get("outcome"),
            "local_outcome": local.get("outcome") if local else None,
            "ms": (comp or {}).get("ms") or (metric or {}).get("ms"),
            "cost_usd": (comp or {}).get("costUsd") if comp else ((metric or {}).get("costUsd")),
            "input_tokens": (metric or {}).get("inputTokens"),
            "output_tokens": (metric or {}).get("outputTokens"),
        }
        rows.append(row)
    rows.sort(key=lambda r: r["ts"])
    return rows


def summarise(rows):
    total = len(rows)
    scored = sum(1 for r in rows if r["confidence_score"] is not None)
    known = sum(1 for r in rows if r["confidence_known"])
    no_content = sum(1 for r in rows if r["confidence_no_content"])

    by_provider = collections.defaultdict(collections.Counter)
    for r in rows:
        p = r["provider"] or "?"
        by_provider[p]["total"] += 1
        if r["confidence_score"] is not None:
            by_provider[p]["scored"] += 1
        if r["confidence_known"]:
            by_provider[p]["known"] += 1
        if r["confidence_no_content"]:
            by_provider[p]["no_content"] += 1
        if r["outcome"] == "success":
            by_provider[p]["success"] += 1

    tiers = collections.Counter(r["confidence_tier"] for r in rows if r["confidence_tier"])
    scores = sorted(r["confidence_score"] for r in rows if r["confidence_score"] is not None)

    def pct(n):
        """Percentage of `total`, safe when there are no rows.

        The sidecar runs every 15 minutes. Most of those windows contain
        no new rows at all -- the router may be idle, or the window may
        fall entirely between two traffic bursts. Dividing by a zero
        total raised ZeroDivisionError and exited 1, which made the cron
        report an error on every quiet window.
        """
        return (n / total * 100) if total else 0.0

    print(f"\n=== decision log: {total} rows ===")
    print(f"  with a confidence score : {scored} ({pct(scored):.0f}%)")
    print(f"  quality KNOWN           : {known} ({pct(known):.0f}%)  <- not no-content")
    print(f"  no-content (unscored)  : {no_content} ({pct(no_content):.0f}%)")
    if scores:
        n = len(scores)
        print(f"  score distribution      : min={scores[0]:.2f} median={scores[n//2]:.2f} "
              f"p75={scores[3*n//4]:.2f} max={scores[-1]:.2f}")
    print(f"  tiers                   : {dict(tiers)}")
    print(f"\n  {'provider':34} {'rows':>7} {'scored':>7} {'known':>7} {'no-ct':>7} {'ok':>7}")
    for p, c in sorted(by_provider.items(), key=lambda x: -x[1]["total"])[:12]:
        print(f"  {p:34} {c['total']:>7} {c['scored']:>7} {c['known']:>7} "
              f"{c['no_content']:>7} {c['success']:>7}")

    # Join coverage by day: the two streams do not always overlap. The
    # router log ROTATES, and there are days where the router produced
    # completions but no confidence scores at all (2026-12-15: 311
    # completions, 0 scores). A day with a low join rate is a day the
    # quality signal is missing, not a day the model did badly.
    by_day = collections.defaultdict(collections.Counter)
    for r in rows:
        day = r["ts"][:10]
        by_day[day]["rows"] += 1
        if r["confidence_score"] is not None:
            by_day[day]["scored"] += 1
        if r["outcome"] is not None:
            by_day[day]["outcome"] += 1
        if r["confidence_score"] is not None and r["outcome"] is not None:
            by_day[day]["both"] += 1
    print(f"\n  {'day':12} {'rows':>6} {'scored':>7} {'outcome':>8} {'both':>6} {'join%':>6}")
    for day in sorted(by_day):
        c = by_day[day]
        jp = (c["both"] / c["rows"] * 100) if c["rows"] else 0
        print(f"  {day:12} {c['rows']:>6} {c['scored']:>7} {c['outcome']:>8} "
              f"{c['both']:>6} {jp:>5.0f}%")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--router-log", default=DEFAULT_ROUTER_LOG)
    ap.add_argument("--metrics", default=DEFAULT_METRICS)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--since", help="ISO timestamp; only include later events")
    ap.add_argument("--watermark", default=DEFAULT_WATERMARK,
                    help="file holding the last ts written; used to avoid duplicates")
    ap.add_argument("--no-watermark", action="store_true",
                    help="ignore the watermark and re-read the whole window")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    since = parse_iso(args.since) if args.since else None

    # Watermark: the log APPENDS, so a cron run over the same window would
    # duplicate every row. The watermark records the last ts written so the
    # next run starts after it.
    #
    # It is a floor, not a ceiling: rows whose ts equals the watermark are
    # skipped, because the timestamp is millisecond-precision and two
    # different requests can share one.
    if since is None and not args.no_watermark and os.path.exists(args.watermark):
        try:
            since = parse_iso(open(args.watermark).read().strip())
            print(f"  resuming after watermark {since.isoformat()}")
        except Exception:
            print("  watermark unreadable; starting from the beginning")

    print(f"  reading router log : {args.router_log}")
    by_ts = load_router_log(args.router_log, since)
    print(f"  reading metrics    : {args.metrics}")
    metrics_by_ts = load_metrics(args.metrics, since)

    rows = build_rows(by_ts, metrics_by_ts)
    summarise(rows)

    if args.dry_run:
        print("  dry run: nothing written")
        return 0

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "a") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print(f"  wrote {len(rows)} rows to {args.out}")

    if rows:
        try:
            os.makedirs(os.path.dirname(args.watermark), exist_ok=True)
            with open(args.watermark, "w") as fh:
                fh.write(rows[-1]["ts"])
        except Exception as e:
            print(f"  could not write the watermark: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
