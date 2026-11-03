# aleph-bees

Monome Aleph sound-computer firmware work — specifically the CDC grid port and bees scene migration.

## What this project is

- Tracks the investigation into bringing CDC grid support onto the Aleph 0.8.x firmware branch.
- Works against the `~/aleph-repo` checkout (btrailor/aleph fork).
- Current branches: `cdc-grid-on-stable` (0.7.1 complete), `cdc-grid-on-0.8.1` (clean build, needs flash test).

## Key documents

- `.context/STATE.md` — active status, next steps, blockers.
- `.context/AGENTS.md` — collaborators and responsibilities.
- `.context/MEMORY.md` — decisions and constraints.
- `CDC_DIFF_INVENTORY.md` — exact diff between 0.8.1 baseline and CDC branch.
- `CDC_INVESTIGATION_PLAN.md` — investigation phases and reproducible bugs.
- `ledger/` — session ledger and stats.

## Next action

Flash the `cdc-grid-on-0.8.1` hex and test with a v0.8 scene; verify no memory corruption on scene init.
