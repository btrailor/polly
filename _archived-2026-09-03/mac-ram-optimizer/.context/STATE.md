# Mac RAM Optimizer — State

## Snapshot
- **Status**: scaffolded / planning
- **Momentum**: just starting
- **Last worked**: 2026-07-16
- **Audit date**: 2026-07-16
- **Next session target**: Define user-mode detection strategy and baseline RAM measurement tooling.
- **Project slug**: `mac-ram-optimizer`
- **Project directory**: `~/.openclaw/workspace/projects/mac-ram-optimizer/`

## What this project is
Optimize a Mac Studio's RAM for local AI / OpenClaw workloads, while dynamically freeing resources when the user switches to normal at-home desktop use. The system must be automatable, observable, and safe — no silent data loss or instability.

## Current phase
Phase 0: Foundation. Establish detection primitives, measurement tooling, and safety boundaries before touching production settings.

## Completed this session
- Safety/rollback design drafted and moved to canonical location:
  `docs/safety-rollback-design.md`
- Hard safety boundaries defined (see `.context/MEMORY.md`).
- Default-to-desktop-when-uncertain policy established.
- One-command rollback: `mac-ram-optimizer --rollback`.
- Workboard deduplicated: removed 6 duplicate Phase 0/backlog cards created by the second scaffold run; canonical card IDs preserved in done-card comments.

## Validation
- **Status**: validated against `research/mac-studio-ram-optimization-brief.md` on 2026-07-16.
- **Report**: `docs/safety-design-validation.md`
- **Result**: broadly sound; targeted in-place edits applied. No full rewrite required.
- **Pending**: verify the updated manual-fallback commands on the target Mac Studio; confirm Ollama version and `/api/ps` semantics before approving the gate.
- **Workboard audit**: duplicate card cleanup completed 2026-07-16.

## Active workboard
- Board ID: `mac-ram-optimizer`
- See workboard for card-level status and next actions.

## Risks / Blockers
- macOS memory pressure is managed by the kernel; aggressive freeing can cause swap thrashing or app relaunch costs.
- OpenClaw / Ollama model cache eviction must not drop in-flight sessions.
- User-mode detection must be reliable enough to avoid false positives triggering resource reclamation during active work.
- Claimed card `a1a268c2-be01-4a03-ace0-4644451a44e3` expires at 2026-07-16 13:45 EDT unless heartbeat is renewed.

## Definition of done for Phase 0
- Documented baseline RAM measurement method.
- Draft user-mode detection strategy with fallback rules.
- Safety/rollback design drafted and validated against research brief and target environment.
- Safety/rollback design approved before any automation is enabled.
