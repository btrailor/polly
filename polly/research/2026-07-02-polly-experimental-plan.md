# Polly Experimental Plan — Local-First, What For?

**Date:** 2026-07-02  
**Question:** What is local-first actually for in Brett’s OpenClaw setup, and under what conditions is local execution preferable to cloud execution?  
**Status:** Research plan; no measurements yet.  
**Author:** Polly, following `RESEARCH_DISCIPLINE.md`.

---

## 1. Why This Plan Exists

The overnight architecture report (2026-07-02-overnight-architecture.md) assumed local-first was an axis of success and proposed a 12-component architecture around it. Fable 5’s critique, supported by the June polly-router audit, showed that the actual operational data contradicts that premise: cloud cost is negligible, cloud latency is often lower, and the real problem is local infrastructure fragility (crash-restart loops, port binding failures, high first-attempt error rates).

This plan replaces the architecture document with a measurement program. We will not design components until we know what problem they solve.

---

## 2. Context Read (Required Before Any Measurement)

The subagent or operator running this plan must first read:

- `projects/polly-router/polly-router-weekly-audit-2026-06-08.md`
- `projects/polly-router/polly-router-recovery-plan-2026-06-01.md`
- `projects/polly/POLLY_META_ASSESSMENT.md`
- `projects/polly/.context/CONTINUATION.md`
- `projects/polly/.context/STATE.md`
- `2026-07-01-week1-synthesis.md`
- `projects/polly/research/2026-07-02-overnight-architecture-AUDIT.md`

---

## 3. Research Questions

1. **Reliability:** What is the actual first-attempt success rate of local models vs. cloud models for representative OpenClaw tasks?
2. **Latency:** What are the observed response-time distributions for local vs. cloud, including cold-start and warm-cache cases?
3. **Cost:** What is the per-request and monthly cost of cloud routing at current and 10x volume?
4. **Coverage:** Which categories of Brett’s actual requests can local models handle acceptably, and which require frontier models?
5. **Sovereignty value:** Under what conditions would Brett prefer a slower or less capable local result over a faster cloud result?

---

## 4. Data Plan

### 4.1 Define Representative Task Categories

From the Week 1 synthesis and recent workboard/chat logs, define 6–10 task categories, such as:

- Short chat reply (routing/triage)
- Code review / small refactor
- Architecture document drafting
- Vault research / synthesis
- Skill proposal review
- Image/video generation routing
- Email triage / drafting
- Long-context summarization

For each category, assemble 3–5 real or realistic prompts derived from actual prior requests. Label all prompts as `example` if they are reconstructed rather than verbatim.

### 4.2 Instrument the Router or Build a Benchmark Harness

Option A (preferred): Extend `polly-router` or a lightweight wrapper to log every request with:
- Task category
- Model routed to
- Start time, end time, latency
- First-attempt success / failure
- Retry count and fallback path
- Token count (cloud only)
- Error class (timeout, model unavailable, bad output, tool failure, etc.)

Option B: Run a controlled benchmark script that sends the representative prompts through each model tier (local Ollama, OllamaPro, OpenAI/Anthropic/Groq as configured) and records the same fields.

### 4.3 Run Length

Minimum 2 weeks of live traffic logging, or 100+ controlled requests per model tier, whichever comes first. The June audit covered 170 requests over 16 days; this plan should match or exceed that sample size.

### 4.4 Cost Measurement

For cloud requests, record actual provider cost from OpenClaw logs or provider dashboards. For local requests, record estimated energy/hardware depreciation cost only if it is material; otherwise note that local marginal cost is effectively zero.

---

## 5. Analysis

After data collection, produce:

1. **Per-category success-rate table** — local vs. each cloud tier.
2. **Latency distribution charts or tables** — p50, p95, p99, max.
3. **Cost table** — per request and monthly projection at 1x, 5x, 10x current volume.
4. **Coverage matrix** — which task categories are reliably handled by which tier.
5. **Failure-mode taxonomy** — what breaks local vs. cloud.
6. **Sovereignty/coverage recommendation** — a short, evidence-backed answer to: what should local-first mean here?

---

## 6. Gaps We Already Know

- No canonical log of recent OpenClaw requests exists in one place.
- `polly-router` may still be unstable; the harness may need its own recovery discipline.
- Category labels are subjective and may need revision after data collection.
- Brett’s preference for sovereignty over speed/cost is real but not yet quantified.

---

## 7. Deliverables

1. `projects/polly/research/2026-07-XX-polly-benchmark-harness.md` — design of the logging/benchmark script.
2. `projects/polly/research/2026-07-XX-polly-benchmark-results.md` — measured data and analysis.
3. `projects/polly/research/2026-07-XX-polly-recommendation.md` — one-page answer to the research question, with no unlabeled numbers.

---

## 8. Verification

Before claiming completion of any deliverable:

- Confirm the harness actually ran and produced logs.
- Confirm every table/number is labeled `measured`, `estimated`, or `example`.
- Confirm the recommendation explicitly states what would need to be true to justify building any new component.
- Attach an adversarial audit if the recommendation proposes new architecture.

---

## 9. What This Plan Deliberately Does Not Do

- Propose new components.
- Define metrics like CDR or PRC without data.
- Adopt the 16-week roadmap from the overnight report.
- Treat the overnight report as authoritative.

The only acceptable output is measurement-backed guidance.
