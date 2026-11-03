# Pattern Detection False-Positive Audit — `memory/dreaming/light`

**Date:** 2026-07-25  
**Scope:** All `memory/dreaming/light` candidates from 2026-04-25 through 2026-07-25  
**Auditor:** main  
**Purpose:** Measure how noisy the existing dreaming candidate stream is for *pattern extraction*, and test whether the proposed confidence/review gates from the R4 brief actually separate good pattern candidates from noise.

---

## 1. Executive summary

- **7,045 candidate entries** were emitted by the light-dreaming pipeline over 91 days.
- Only **82 (1.16%)** contained language that looked like a *pattern proposal* (skill, procedure, cron, workflow, reusable rule, or system improvement).
- **Confidence scores are not calibrated for pattern detection.** The stream is dominated by two source-type scores — `0.58` for session-corpus excerpts and `0.62` for memory-note excerpts. Only **70 candidates (1.0%)** scored ≥0.7, and **none scored ≥0.8**.
- A **≥0.8 confidence gate would have rejected every pattern-like candidate in this dataset**, including the ones that were later implemented.
- Among the 82 pattern-like candidates, roughly **half were accepted/implemented** and **half were pending or ignored**, giving an estimated **pattern-like precision of ~50%**.
- If a "false positive" means *any candidate that is not a pattern proposal*, the false-positive rate is **~98.8%**.

**Bottom line:** the current `memory/dreaming/light` stream is a memory-promotion stream, not a pattern-detection stream. The R4 gates should rely on a *pattern-proposal classifier* plus outcome feedback, not on the raw `confidence` field.

---

## 2. Methodology

1. **Parsed** every `memory/dreaming/light/YYYY-MM-DD.md` file.
2. **Extracted** each `- Candidate:` block, capturing `confidence`, `evidence`, and the candidate text.
3. **Classified** candidates as *pattern-like* using a conservative keyword set focused on actionable system change (skill, procedure, cron, workflow, pattern, template, reusable, deprecate, migrate, `tension-audit`, `self-improving`, `skill-curator`, `.patterns/`, `memory/dreaming`, etc.).
4. **Filtered out** obvious noise with an anti-keyword set (heartbeat/status messages, dream-diary poetry, reflection themes, cron job tables, generic assistant/user turn summaries).
5. **Labeled outcomes** for the 82 pattern-like candidates by checking whether the proposed concept now exists in the workspace, appears in a cron script, or was explicitly completed in recent work.
6. **Did not** use the candidate `confidence` field as a label input, so the calibration analysis is independent of the score.

### Known limitations
- Outcome labels are heuristic; some could be wrong if a concept was implemented under a different name.
- The keyword classifier may miss pattern proposals phrased unusually, and may include a small number of status/cron snippets.
- The dreaming pipeline was not designed for pattern extraction, so treating its full output as "pattern candidates" overstates the false-positive rate.

---

## 3. Aggregate statistics

### 3.1 Candidate volume and confidence distribution

| Metric | Value |
|--------|-------|
| Files scanned | 91 |
| Total candidates | 7,045 |
| All `status` values | `staged` only (7,045) |
| Average confidence | 0.586 |
| Median confidence | 0.58 |
| Min / max confidence | 0.37 / 1.00 |

| Confidence band | Count | % of total |
|-------------------|-------|------------|
| < 0.50 | 16 | 0.2% |
| 0.50 – 0.60 | 6,120 | 86.9% |
| 0.60 – 0.70 | 839 | 11.9% |
| 0.70 – 0.80 | 69 | 1.0% |
| 0.80 – 0.90 | 0 | 0.0% |
| 0.90 – 1.00 | 0 | 0.0% |
| = 1.00 | 1 | 0.0% |

### 3.2 Pattern-like candidates

| Metric | Value |
|--------|-------|
| Pattern-like candidates | 82 |
| % of all candidates | 1.16% |
| Confidence range | 0.58 – 0.73 |
| Pattern-like candidates ≥0.8 | 0 |

---

## 4. Outcome labels for pattern-like candidates

The 82 pattern-like entries collapse into roughly **15 unique ideas** when deduplicated. The table below labels each unique idea.

| # | Idea | First seen | Conf | Outcome | Rationale |
|---|------|------------|------|---------|-----------|
| 1 | Bloom Pipeline Stage 2 should produce an **SOP / reusable-procedure note** from imported docs | 2026-05-07 | 0.58 | **Partial / existing** | Bloom Pipeline exists and produces vault notes; explicit SOP-note extraction is not clearly separated. |
| 2 | **Migrate Polly Router to Knowledge Skill and deprecate QMD** | 2026-05-23 | 0.58 | **Accepted** | Knowledge Skill is live; QMD references have been removed from workspace code. |
| 3 | Add an **orchestration layer** tying cron/agents/memory/tools to life domains | 2026-05-22 | 0.58 | **Ignored** | No implementation found; concept is older than 60 days. |
| 4 | Close the self-improving-graph gap with a **`tension-audit` cron** (weekly, after Synthesis) | 2026-05-28 | 0.58 | **Accepted** | `scripts/crons/tension-audit.sh` exists and is scheduled. |
| 5 | Create a **`skill-curator` agent** that periodically reviews completed tasks | 2026-05-28 | 0.58 | **Pending** | No `skill-curator` agent or skill found; this is the core R4 proposal now in flight. |
| 6 | Build **skill registry + composition DSL + execution engine** subsystem | 2026-06-16 | 0.58 | **Pending** | Skill Workshop provides a lightweight registry, but the full composition DSL/execution engine does not exist. |
| 7 | Run **workspace reorganization** and have Janitor update broken paths | 2026-06-24 | 0.58 | **Accepted** | Workspace reorg was completed; Janitor fixed script/config paths. |
| 8 | Move **iMessage cron jobs to Telegram** | 2026-06-26 | 0.58 | **Accepted** | All cron delivery now routes through Telegram per `TOOLS.md`. |
| 9 | Treat durable workflows as **Skill Workshop proposals** | 2026-06-26 | 0.58 | **Accepted** | Skill Workshop is the canonical path; this behavior is now standard. |
| 10 | Fix format issue in **continuation dispatcher / workboard resume tooling** | 2026-06-28 | 0.58 | **Pending / bug** | Specific bug fix; not a reusable pattern. No evidence it is fixed. |
| 11 | Register all skills in **Skill Workshop** | 2026-07-09 | 0.58 | **Accepted** | Skills were enumerated and registered in Skill Workshop. |
| 12 | Consolidate **146 skills → ~85** by merging/retiring duplicates | 2026-07-13 | 0.58 | **Accepted** | Skill consolidation was completed. |
| 13 | Create a **`.patterns/` pattern store** for R4 | 2026-07-15/21/22 | 0.69–0.73 | **Pending** | Directory does not exist yet; pending the §7.4 open questions. |
| 14 | Build a **git JSONL parsing script** to scan session files for errors/corrections | 2026-07-21/25 | 0.62–0.68 | **Pending** | No JSONL parsing script found in workspace. |
| 15 | Add **recognized-pattern block to `SOUL.md`** for decision-bot commands | 2026-07-12 | 0.58 | **Pending** | No `recognized-pattern` or `decision bot` references found in workspace files. |

### 4.1 Outcome counts (unique ideas)

| Outcome | Count | % |
|---------|-------|---|
| Accepted / implemented | 7 | 47% |
| Partial / existing | 1 | 7% |
| Pending | 5 | 33% |
| Ignored | 1 | 7% |
| Bug / not a pattern | 1 | 7% |
| **Total unique ideas** | **15** | **100%** |

---

## 5. Confidence calibration results

### 5.1 Proposed gates vs. actual data

The R4 brief proposed:
- `staged` requires ≥3 independent occurrences.
- `proposed` requires ≥5 occurrences and confidence ≥0.8.
- `live` requires 30 days as proposed or human approval.

Testing these gates against the dreaming stream:

| Gate | Would pass how many pattern-like candidates? | Result |
|------|-----------------------------------------------|--------|
| Confidence ≥0.8 | 0 of 82 (0%) | **Broken** — rejects all pattern proposals. |
| Confidence ≥0.7 | 69 of all candidates (1.0%), of which ~5 are pattern-like | Very low recall. |
| Recurrence ≥3 (across files) | ~15 unique ideas appear 2–4 times | Reasonable for deduplication, but does not detect *quality*. |
| 14-day rejection path (confidence <0.4) | 16 candidates | Almost all are noise, not pattern proposals. |

### 5.2 Precision estimates

| Definition of "positive" | True positives | False positives | Precision |
|----------------------------|----------------|-----------------|-----------|
| Any pattern-like candidate that was accepted/partial (unique ideas) | 8 | 7 | **~53%** |
| Any pattern-like candidate that was accepted/partial/bug (still useful signal) | 9 | 6 | **~60%** |
| Any candidate in the full stream that is a pattern proposal | 82 | 6,963 | **~1.2%** |

---

## 6. Key findings

1. **The dreaming stream is memory-oriented, not pattern-oriented.** ~99% of candidates are session excerpts, status summaries, or dream-diary fragments. A pattern-extraction pipeline must filter this heavily.

2. **The `confidence` field is a source-type proxy, not a calibrated probability.** Two values dominate: `0.58` (session corpus) and `0.62` (memory notes). It cannot be used as a pattern quality gate.

3. **A ≥0.8 confidence threshold has 0% recall for pattern proposals in this dataset.** It would reject the skill-curator idea, the `.patterns/` store idea, the tension-audit idea, and every other pattern-like candidate.

4. **Pattern-like ideas have ~50% implementation rate.** When the dreaming pipeline *does* produce a real system-improvement idea, roughly half get built. The other half remain pending, usually because they depend on design decisions (e.g., R4's §7.4 open questions) or are low priority.

5. **Recurrence helps, but only after noise is removed.** The same ideas (R4 pattern store, JSONL script, Telegram migration) recur across multiple days, which is useful for prioritization, but only if the classifier first identifies them as pattern proposals.

---

## 7. Recommendations

### 7.1 Redesign the detection gate

Replace the raw confidence threshold with a lightweight **pattern-proposal classifier**:

- **Signal keywords:** `skill`, `procedure`, `ritual`, `workflow`, `pattern`, `template`, `cron`, `review`, `audit`, `sweep`, `deprecate`, `migrate`, `reusable`, `canonical`, `.patterns/`, `Skill Workshop`, `autonomy level`, `fallback`, `recovery playbook`.
- **Anti-signal keywords:** `heartbeat`, `Session active`, `poll at`, `Router health check`, `Nothing actionable`, `Good morning`, `Theme:`, `kept surfacing`, dream-diary poetic phrases.
- **Action check:** Require a verb of construction (`create`, `build`, `add`, `migrate`, `deprecate`, `implement`, `define`, `formalize`) and a concrete artifact target (`cron`, `agent`, `skill`, `procedure`, `rule`, `template`, `ledger`).
- **Length cap:** Pattern proposals are usually one sentence or short paragraph. Reject multi-paragraph raw session excerpts.

### 7.2 Add an outcome feedback loop

The biggest missing piece is labeled outcomes. Propose:

- When a candidate is promoted to `.patterns/staged/`, record its source `candidate_id` and `source_file`.
- When it is accepted, rejected, or ignored, write the outcome back to a `pattern_outcomes.jsonl` file.
- After 30–60 days, re-run this audit to measure classifier precision/recall.

### 7.3 Separate the two streams

The `memory/dreaming/light` job is doing two jobs at once:
1. Promoting interesting memory fragments to long-term memory.
2. Detecting reusable system patterns.

Recommend splitting them:
- Keep `memory/dreaming/light` for memory promotion.
- Add a new `memory/dreaming/patterns` (or a `.patterns/inbox/` Bloom artifact) that only receives classifier-passed pattern proposals.

### 7.4 Adjust thresholds

Based on this audit:

| Gate | Proposed value | Rationale |
|------|----------------|-----------|
| Pattern proposal classifier | Required first step | Without it, ≥98.8% of candidates are noise. |
| Confidence threshold for pattern promotion | **Drop or lower to ≥0.55** | Current scores are source-type proxies, not quality signals. |
| Recurrence count for `staged` | Keep ≥3 | Reasonable once noise is removed. |
| Recurrence count for `proposed` | Keep ≥5 | Matches observed repeat rate of real ideas. |
| Human-action signal | Add explicit up/down labels | The best available quality signal. |
| 14-day rejection path | Keep, but only for classifier-passed candidates | Prevents noise from accumulating. |

---

## 8. What remains

- **Build the classifier** as a small script or subagent and run it over the next 7 days of dreaming output.
- **Create `.patterns/staged/`** and seed it with the 15 unique ideas from this audit, using the labels above as initial outcomes.
- **Implement the outcome feedback loop** so future audits have real labels instead of heuristic ones.
- **Re-run this audit** after 30 days to verify that precision improves.
- **Retry the R4b literature fetches** for LEGOMem, Memp, PMD, NPM, and the ACL 2025 workflow paper once the Gemini search quota resets.
