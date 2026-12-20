# Workspace layout — which checkout is canonical

**As of 2026-12-20.**

There was previously a second clone of this repository at
`workspace/projects/`, created by a standalone `git init` on 2026-11-02. It shared
no history with the canonical clone, which is why merges against it failed with
"unrelated histories", and it accumulated a diverging set of uncommitted changes.

It has been retired. This file records what happened so the confusion doesn't
recur.

## The rule

| Path | Status |
|---|---|
| `workspace/main/` | **CANONICAL.** The clone of `git@github.com:btrailor/polly.git`. All work happens here. |
| `workspace/projects/` | **RETIRED** — moved to `workspace/projects.RETIRED-2026-12-20/`. Its 181-commit history is preserved on the remote at branch `archive/projects-checkout-2026-12-20`. Not deleted; safe to remove once you no longer need the history. |
| `~/.openclaw/workspace/projects/aleph-toolchain-spike/` | The Aleph toolchain R&D working directory (outside the workspace). Its publishable output lives in `aleph-native-toolchain`. |

## Why there were two

- **2026-10-27** — `btrailor/polly` was seeded from the **workspace root**
  (agent config: `SOUL.md`, `MEMORY.md`, `.context/`, `memory/`, `scripts/`, plus
  the project directories at top level).
- **2026-11-02** — `workspace/projects/` was created by a fresh `git init` of the
  **projects subdirectory only**, and was pointed at the same remote.

Two independent histories of overlapping trees. Neither was wrong; they were
just two different snapshots of different levels of the directory tree.

## What was recovered before retiring it

Everything unique was verified and copied into `workspace/main/` before the move:

- The aleph-toolchain findings (AVR32 + Blackfin) — 22 files
- `20-Active/Active Projects.md` and `On Deck.md` — the tracker was current there
  (2026-12-20) and stale in `main/` (2026-10-03)
- `the-loom/pending/mined-history.json` and `triage-report.md` — a Loom craft-mining
  run from 2026-12-20 that had never reached `main/`

Audit result at retirement time:

- 610 files on disk in `main/` but untracked → **content identical**, no action needed
- 2,719 files marked deleted in `projects/` → **all present in `main/`**
- 0 untracked files unique to `projects/`
- 1 apparent mismatch → a git filename-encoding artifact (`í`), not a missing file

## If you need the old history

```sh
git fetch origin archive/projects-checkout-2026-12-20
git log archive/projects-checkout-2026-12-20
```
