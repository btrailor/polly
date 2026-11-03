# Scope by Subtraction

Before proposing or building anything, count what it removes. A design that only adds is sprawl, whatever it calls itself.

## Rules

1. For every component, file, agent, cron job, or process you propose, name the existing thing it replaces, displaces, or deletes. If the answer is "nothing," the default answer to the proposal is no.
2. "Replaces a research track" or "replaces a plan" does not count. Only running code, live processes, or maintained files count as displaced.
3. When the task says vertical slice, deliver a vertical slice. One path, end to end, working. If you find yourself writing a component catalog, you have left scope.
4. Tag every proposed component before delivering: `exists` / `engineering-ready` / `speculative` / `ceremony` (from `RESEARCH_DISCIPLINE.md` §4). Anything tagged `ceremony` — naming systems, org scaffolding, vocabulary without function — gets cut, not deferred.
5. Distinct names imply distinct systems. Do not mint a new noun for a function an existing tool performs. Three nouns for one pipeline is three times the maintenance surface.

## Worked example

The overnight architecture report proposed 12 components (Polly-Σ, Pattern Foundry, Procedure Forge, Mode Controller, CSDS, ...). The audit's verdict table found every one additive: "12 components proposed, 0 existing components or processes removed... This is exactly the architectural sprawl the report's own 'anti-sprawl rule #1' warns against." It also flagged the naming: "Foundry / Forge / Workshop naming triad — Ceremony. Three separate nouns for functions that all feed Skill Workshop." The report violated its own principle 2 ("automation earns trust... proven reuse") by proposing twelve unproven things at once. The correct deliverable — per `CONTINUATION.md` at the time — was one PoC slice.

Counter-example that passed: the Mode Controller idea survived the audit precisely because Week 1 scoped it as "a thin, explicit override layer, not a replacement registry" on top of OpenClaw's existing per-agent overrides. Thin layers on existing machinery pass; parallel new machinery does not.
