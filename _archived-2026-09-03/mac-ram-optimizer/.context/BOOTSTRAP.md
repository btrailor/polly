# Mac RAM Optimizer — Bootstrapping Context

## Purpose
One-time setup ritual for the Mac RAM Optimizer project.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/mac-ram-optimizer/`
- Read `.context/STATE.md` first for current status and next actions.
- Read `.context/AGENTS.md` for collaborators and responsibilities.
- Read `README.md` for project purpose and document map.

## One-time setup ritual
1. Verify the project directory exists and contains `.context/` files.
2. Confirm workboard exists (id: `mac-ram-optimizer`). If not, create it.
3. Confirm initial cards are present and linked back to project goals.
4. Run baseline RAM measurement on the host (see workboard card 2).
5. Record initial environment snapshot in `.context/MEMORY.md` under Tooling & Environment.
6. Delete this `BOOTSTRAP.md` once the ritual is complete.

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after every significant action.
- Do not run memory-tuning automation until the safety/rollback design card is marked done.
