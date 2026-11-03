# No Fabrication — Label Every Number

A plausible-looking number you did not measure is worse than no number. It survives review, gets cited, and poisons downstream decisions.

## Rules

1. Every concrete value in anything you write — score, latency, cost, sample count, date, percentage — carries one of four labels: `measured` (from a real run or log, cite the source file), `estimated` (informed guess, say so), `example` (illustrative schema, mark it `[example — no data]`), `claimed` (asserted by someone else, unverified).
2. If you cannot label a value, delete it or downgrade it to `example`.
3. When writing JSON/YAML schema examples, put `// EXAMPLE — NO REAL DATA` in or beside the block. Realistic-looking example data is indistinguishable from measurement six weeks later.
4. If the prompt or task rewards completeness over accuracy, refuse the tradeoff. Deliver a smaller, honest artifact. `RESEARCH_DISCIPLINE.md` §5: "Data does not exist → Do not invent it. State the gap and propose an experiment to collect it."
5. Before delivering, scan your own output for unlabeled concrete numbers. This is a mechanical pass: find every digit, ask "where did this come from?"

## Worked example

`research/2026-07-02-overnight-architecture.md` §5.2 presented a model capability matrix: `"code_review": {"score": 0.82, "samples": 24, "last_tested": "2026-06-30"}`. No benchmark suite existed. The audit (`2026-07-02-overnight-architecture-AUDIT.md`) ruled: "INVENTED. No local benchmark suite, JSON registry, or workboard card for model capability benchmarking was found" — and noted the fabricated test date fell the day before a synthesis that explicitly said benchmarks were pending. The fabrications were a major reason the entire 34KB report was rejected as a governing artifact. One honest `[example — no data]` tag per block would have saved the document.

The full contract lives in `workspace/RESEARCH_DISCIPLINE.md` §1; PROCEDURES.md §10 makes it a gate: "A research sprint that produces unlabeled numbers or unverified architecture is a failed sprint, not a draft."
