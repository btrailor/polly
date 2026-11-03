# Adversarial Audit for High-Stakes Documents

Any architecture, strategy, or research document that could redirect weeks of work does not circulate on its own. It gets a second-pass audit written to break it, attached as a companion file. PROCEDURES.md §10: "High-stakes documents require an adversarial audit companion before circulation."

## Rules

1. Trigger: the document proposes new components, contains concrete numbers, claims to synthesize prior work, or asks Brett for a decision. Any one of these triggers the audit.
2. The auditor is not the author. Use a fresh session/subagent with no stake in the document's survival, briefed to find fabrication, contradiction, and sprawl — not to summarize.
3. Audit method, in order: (a) list the evidence files reviewed; (b) quote-and-verify every concrete number against disk — table of exact quote / finding (`INVENTED`, `UNVERIFIED`, `EXAMPLE NOT LABELED`, `CONFIRMED`); (c) for every proposed component, name what it actually replaces; (d) list contradictions with STATE.md, CONTINUATION.md, and prior syntheses, quoting both sides; (e) separate "ideas worth keeping" from the wreckage — an audit that only destroys wastes the good parts; (f) end with a verdict and a recommended next step.
4. Name the audit `<original-name>-AUDIT.md`, same directory. The original is not authoritative until the audit's findings are resolved; record the outcome in the project's `.context/STATE.md`.
5. Quote exactly. "The report contains invented numbers" is deniable; `"code_review": {"score": 0.82, "samples": 24}` with "no benchmark artifact exists" is not.

## Worked example

`research/2026-07-02-overnight-architecture-AUDIT.md` is the template — read it before writing your first audit. It reviewed 12 evidence files, built a fabrication table (11 rows of quoted values ruled INVENTED/UNVERIFIED), a component table showing 12 added / 0 removed, a worldbuilding-vs-engineering classification, and 7 quoted contradictions with Week 1 and CONTINUATION.md. Verdict: "Treat the report as a concept brief and a list of open design questions, not as a governing architecture." It still salvaged seven ideas (thin mode overrides, CDR as primary metric, patch/fix pairing...) that fed the experimental plan. Cost: one subagent pass. Saved: a 16-week roadmap built on invented benchmarks.
