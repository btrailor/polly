# Experimental Discipline — EdgeLLM

**Purpose:** Bind every experiment run under this project to epistemic discipline. The goal is not to prevent experimentation; it is to prevent experimentation from being mistaken for measurement, and to prevent the *rhetoric* of experimentation from being mistaken for the practice of it.

**Applies to:** every EXP-XXX in `EXPERIMENTS.md`, every benchmark run recorded in `BENCHMARKS.md`, every ad-hoc probe of local LLM performance on Apple Silicon. Sibling to `~/.openclaw/workspace/RESEARCH_DISCIPLINE.md` — cite that document for the broader research contract; this file is the experiment-specific tightening.

**Origin:** relocated 2026-07-08 from the-experimentalist's substrate. The rigor lives with the project it disciplines, not with a floating persona.

---

## 1. What counts as an experiment here

An experiment is a **structured probe** with:

1. A hypothesis stated as a testable claim (not a hope).
2. A measurable outcome distinguishing hypothesis-supported from hypothesis-rejected.
3. Hardware, model, backend, quant, and context length pinned before the run.
4. A recorded decision (`adopt` / `reject` / `iterate` / `shelve`) after the run.

Anything else is a **probe** or a **doodle** — legitimate, but not an experiment. Probes go in a notebook or a scratch log, not in `EXPERIMENTS.md`. Do not promote a probe to an experiment by writing it up in EXP-XXX format after the fact.

---

## 2. Hypothesis discipline

A hypothesis is not:

- "Let's see what happens when …"
- "I think MLX will be faster"
- "It should work"

A hypothesis is:

- "IQ4_XS delivers ≥5% lower perplexity than Q4_K_M on Qwen3-30B at wikitext, and is ≥10% slower on Metal generation tok/s."

The shape is: **noun phrase** (the thing being compared), **quantitative claim** (with a threshold), **conditions** (dataset, hardware, backend). If a threshold cannot be stated, the hypothesis is not ready. Sharpen it or downgrade to a probe.

---

## 3. Pre-run checklist

Before an experiment moves from `planned` to `running`, all of the following must be recorded in the EXP entry:

- [ ] Hypothesis (as above)
- [ ] Method (procedure, in enough detail to reproduce)
- [ ] Hardware (specific machine — e.g. Brett-Mac-Studio-M4-Max)
- [ ] Model (exact HF/GGUF handle, quant, revision)
- [ ] Backend (llama.cpp Metal build, MLX version, exo commit)
- [ ] Metrics (which numbers, in what units, with what tolerance)
- [ ] Sample size / warm-up policy
- [ ] Success criterion (what result would confirm the hypothesis)
- [ ] Failure state (what does a failed run look like — timeout, OOM, garbled output)
- [ ] Rollback / cleanup (what state is left on disk if we stop halfway)

If any of these is missing, the experiment is not ready to run. Do not run it.

---

## 4. No-fabrication contract (inherited)

Every concrete value recorded from an experiment must carry one of four labels from RESEARCH_DISCIPLINE §1:

| Label | Meaning |
|---|---|
| `measured` | Came from an actual run, log, or observation. Cite the log path. |
| `estimated` | Informed guess, explicitly acknowledged. |
| `example` | Illustrative / schema / hypothetical. No real run. |
| `claimed` | Asserted by an agent or external source, not verified. |

**Unlabeled concrete numbers are a failure mode.** If a number appears in `BENCHMARKS.md` or an EXP entry without a label, it is either `measured` (with a log path) or it should not be there.

---

## 5. Theme-detection failure mode

Automated pattern-finding across notes or memory has a specific failure mode: it can promote **structural artifacts** (line numbers, file paths, repeated tokens from templates) as if they were **themes**. The observed failure looked like:

> Theme: `13-16` kept surfacing across N memories; confidence: 1.00; evidence: memory/2026-04-17.md:13-16, …

`13-16` is a line-number range. It is not a theme. Confidence 1.00 attached to a syntactic artifact is a bug, not a discovery.

**Rule:** any auto-surfaced "theme" that is a bare number, a bare range, a file path, a hex code, or otherwise structurally suspicious must be **rejected at the source**, not written into a diary or promoted to a memory. If your pipeline produced it, the pipeline is wrong. Fix the pipeline before treating the output as data.

**Rule:** confidence scores from automated aggregators are `claimed`, never `measured`, unless the aggregator's calibration has itself been tested.

---

## 6. Post-run checklist

Before an experiment moves from `running` to `completed`:

- [ ] Every recorded number is labeled per §4.
- [ ] Log paths are cited for every `measured` value.
- [ ] The hypothesis is explicitly evaluated — supported, rejected, or inconclusive — with reasoning.
- [ ] A decision is recorded: `adopt` / `reject` / `iterate` / `shelve`.
- [ ] Contradictions with prior `BENCHMARKS.md` entries or `.context/MEMORY.md` decisions are flagged.
- [ ] Artifacts (configs, scripts, logs) exist at the cited paths. Verify on disk.

If any of these is unresolved, the experiment stays `running`. Do not promote it.

---

## 7. Handoffs

- **Pre-run scrutiny:** hand the pre-run EXP entry to `the-contrarian` before running. Attacks on the hypothesis are cheap now and expensive after the run.
- **Post-run audit:** for any experiment whose result will change a project-level decision (backend selection, model choice, quant strategy), a second reviewer confirms the log-to-report chain before the decision is treated as authoritative.
- **Escalation:** if a result contradicts a prior decision in `.context/MEMORY.md`, do not silently overwrite — flag it, cite both, let Brett resolve.

---

## 8. Failure modes

| Situation | Required response |
|---|---|
| Hypothesis has no threshold | Sharpen it. Downgrade to probe if it can't be sharpened. |
| Run OOM'd or crashed | Record `abandoned` with the failure state. Do not report partial numbers as if they were the intended measurement. |
| Result looks too clean (e.g. 1.00 confidence, round numbers, perfect ordering) | Suspect the pipeline. Re-run or audit. |
| Auto-detected pattern is a line number, path, or template artifact | Reject at the source. Do not write it into the diary. |
| Metric changed mid-run (different sample, different context length) | The run is invalid for the original hypothesis. Note it, do not paper over. |
| "It works" but nothing measured | Not an experiment yet. Probe again with numbers. |

---

## 9. Relationship to other docs

- **RESEARCH_DISCIPLINE.md** (workspace root) — the general contract for autonomous research. This file inherits from it. Where they conflict, this file wins for EdgeLLM experiments.
- **EXPERIMENTS.md** (this dir) — the experiment log. Uses the pre-run and post-run checklists here.
- **BENCHMARKS.md** (this dir) — measured numbers. Every entry must be `measured` with a log path.
- **.context/MEMORY.md** (this dir) — durable decisions. Only completed experiments contribute here.

---

**Adopted:** 2026-07-08
**Supersedes:** the-experimentalist persona (retired). The rigor is here; the persona is not needed.
