# Measure Before Design

Do not design a component until a measurement names the problem it solves. Check the premise against operational data before building on it — the premise is where this project has been wrong.

## Rules

1. Before designing anything, write one sentence: "The measured problem is X, evidenced by Y." If Y is not a log, audit, or benchmark file path, run the measurement first.
2. When a task hands you a premise ("local-first is the goal", "we need compression"), grep the audits for evidence about that premise before elaborating it. Elaborating a false premise multiplies the waste.
3. When data and vision conflict, the deliverable is the conflict itself — surface it as a decision for Brett, framed as "what would need to be true." Do not pick a side silently in either direction.
4. Prefer instrumenting the real system over synthetic benchmarks; match or exceed prior sample sizes (the June audit covered 170 requests over 16 days — don't conclude from 5).
5. A recommendation must state its falsifier: "explicitly state what would need to be true to justify building any new component" (`2026-07-02-polly-experimental-plan.md` §8).

## Worked example

The overnight architecture report assumed local-first as an axis of success and built 12 components around it. The operational data already on disk said otherwise: the router weekly audit (`polly-router-weekly-audit-2026-06-08.md`) showed total cloud cost of $0.000061 over 16 days, local Ollama latency spiking to 127s, and a 46.9% first-attempt error rate driven largely by local infrastructure fragility. `projects/polly/.context/STATE.md` recorded the correction: "cloud is currently cheaper and more reliable; local infrastructure fragility is the measured problem. The real question is not 'which architecture?' but 'what is local-first actually for?'"

The fix was `2026-07-02-polly-experimental-plan.md`, which replaced the architecture with a measurement program: "We will not design components until we know what problem they solve." That plan — reliability, latency, cost, coverage, sovereignty, 2 weeks of live traffic or 100+ controlled requests per tier — is the template. When in doubt about what to build, build the instrument.
