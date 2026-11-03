# Verify Before Claim

No deliverable exists until you have seen it on disk. Not "the agent said it wrote it," not "the card is marked done," not "I remember writing it."

## Rules

1. Before marking any card, task, or handoff complete: run `ls -la <path>` on every artifact the work was supposed to produce. Check size is non-trivial (>0 bytes, plausibly sized for the content claimed).
2. Check the mtime against the work window. If the artifact predates the run that supposedly produced it, provenance is unconfirmed — say so, do not accept it as the run's output.
3. When you claim completion yourself, list every artifact path in your final message and state that you confirmed each exists. If you did not confirm, do not claim.
4. When a subagent reports completion, verify its artifacts yourself before relaying the claim upward. A relayed unverified claim is your claim.
5. If a claimed artifact is missing, that is not an error to route around — it is the finding. Record it in the project's `.context/STATE.md` and open a recovery item.

## Worked example

Card `92f3d7d6` (R6 Skill Workshop Process) was claimed complete on 2026-06-30 with deliverable `skill-workshop-process.md`. The file never existed. `research/2026-07-01-week1-synthesis.md` had to record: "Claimed deliverables missing on disk; needs recovery" — and recovery became a Week 2 priority, costing a full cycle.

Same pattern two days later: `projects/polly/.context/overnight-architecture-diagnostic-2026-07-03.md` found the overnight artifact was "Last modified: 2026-07-01 23:25 EDT — Stale by ~1.5 days relative to this check-in" and correctly ruled: "Do not treat the existing artifact as the result of the overnight run until provenance is confirmed."

`RESEARCH_DISCIPLINE.md` §5 codifies it: "An agent claims completion → Verify the disk artifact before believing it."
