# Agent Operations Pack — CHANGELOG

## 0.2.0 — 2026-12-12

Folded 2 candidates from Scan 2 (Dec 9) into existing skills.

**Folded:**

| Candidate | Folded into | Change |
|-----------|-------------|--------|
| #7 (unbounded shell scans on large logs/dirs, medium, recurrence 1) | agent-ops-shell-discipline | New section: "Bounding output on unknown-size inputs" + new DO NOT about unbounded grep/ls/find/cat |
| #9 (serial verification loop before delegation, low, recurrence 2) | agent-ops-tool-protocol | New section: "Verification budget before delegation" + new DO NOT about >5 sequential verification rounds |

**Inject budget:** 9,763 chars total body (was 7,946), 3,301 chars largest entry (was 2,395). Still well under 60K total / 20K per-file caps.

**Still open:** Candidates #6 (missing REGISTRY.md) and #8 (Docker volume path) — both single low-confidence observations, awaiting recurrence.

**Status:** TESTED (fold_back check passes, all 4 [same]). Not yet VERIFIED (no A/B run).

## 0.1.0 — 2026-12-07

Initial pack created from Scan 1 of the cross-agent self-improvement loop.

**Source:** 6 candidates extracted from scanning 6 gateway sessions
(media-engineer, code-architect, main) across ~2 weeks of activity.

**Entries (4):**

| Entry | Source candidates | Confidence |
|-------|-------------------|------------|
| agent-ops-tool-protocol | #2 (sessions_spawn schema fumbling, recurrence=2), #3 (small model raw JSON emission) | high |
| agent-ops-shell-discipline | #4 (chained command output confusion) | low |
| agent-ops-api-introspection | #1 (API endpoint guessing without docs) | medium |
| agent-ops-macos-ops | #5 (mdfind instead of ls for app discovery) | low |

**Inject budget:** 7,946 chars total body, 2,395 chars largest entry.
Well under 60K total / 20K per-file caps.

**Candidate #6** (missing REGISTRY.md not flagged) was not folded
into a skill — it is a single low-confidence observation about one
session. Recorded in the inbox for future recurrence tracking.

**Not yet validated:** No A/B test has been run. The pack is
TESTED (loads clean, fold_back check passes) but not VERIFIED
(no A/B against a bare model). This is the honest status — a pack
built from observed failures, installed and synced, but awaiting its
first validation run.
