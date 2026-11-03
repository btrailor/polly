# Polly Architecture Briefing — July 5, 2026

## What the report proposed
The overnight architecture report merged Brett’s 8 sticky-list items and 6 Week 1 research tracks into a 12-component "progressive autonomy" architecture for OpenClaw, complete with data flows, schemas, APIs, metrics, and a 16-week roadmap.

## Why it was rejected
The audit found it was not reliable as an engineering plan:
- **Fabricated data:** benchmark scores, sample counts, test dates, and capability matrices were invented and presented as measured results.
- **Additive-only:** the 12 components displaced only research tracks, not any running OpenClaw process.
- **Contradicted Week 1:** it promoted `Polly-Σ` compression and a second metric (PRC) that Week 1 explicitly said should wait.
- **Wrong scope:** `CONTINUATION.md` called for a single proof-of-concept vertical slice, not architecture-at-large.

## The reframed question
What is **local-first actually for** in Brett’s OpenClaw setup, and under what conditions is local execution preferable to cloud execution?

## What the experimental plan proposes to measure
- **Reliability:** first-attempt success rate of local vs. cloud models.
- **Latency:** response-time distributions, including cold-start and warm-cache cases.
- **Cost:** per-request and monthly cloud cost at current and 10x volume.
- **Coverage:** which task categories local models can handle acceptably.
- **Sovereignty value:** when Brett would prefer a slower/capable-local result over a faster cloud result.

The plan runs at least 2 weeks of live-traffic logging or 100+ controlled requests per model tier, then delivers a benchmark harness, results, and a one-page recommendation with no unlabeled numbers.

## Decision needed now
**Authorize the measurement sprint.** The audit killed the architecture report; the experimental plan is the replacement. Brett should choose one of:
1. Run the 2-week benchmark/measurement program now.
2. Pick a different first question to answer before any new Polly components are designed.

Either choice unblocks work. Choosing nothing leaves the project stalled between a rejected architecture and an unstarted experiment.
