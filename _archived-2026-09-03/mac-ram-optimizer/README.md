# mac-ram-optimizer

Optimize a Mac Studio's RAM for local AI / OpenClaw workloads, while dynamically freeing resources when the user switches to normal at-home desktop use. The system must be automatable, observable, and safe — no silent data loss or instability.

## Status

Scaffolded / planning. See the workboard (`mac-ram-optimizer`) for active cards and next actions.

## Where things live

| Path | Purpose |
|------|---------|
| `.context/STATE.md` | Active project status, current phase, blockers |
| `.context/AGENTS.md` | Collaborators and responsibilities |
| `.context/MEMORY.md` | Durable decisions, constraints, environment notes |
| `.context/BOOTSTRAP.md` | One-time setup ritual (delete after completion) |
| `README.md` | This file: purpose, status, and document map |

## Project goals

1. **AI mode**: Maximize available RAM for local models (Ollama / OpenClaw) by reclaiming memory from non-essential apps and services.
2. **Desktop mode**: Quickly and transparently restore normal at-home desktop behavior when the user switches contexts.
3. **Safety first**: Never cause silent data loss, crashes, or instability. Every automated action must be observable and reversible.
4. **Observable**: Capture before/after memory state and log every mode transition.

## Next action

Define user-mode detection strategy and baseline RAM measurement approach (see workboard card 1 and card 2).
