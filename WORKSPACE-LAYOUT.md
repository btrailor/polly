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

---

## The retired Polly iOS line (2026-12-20)

The `development` branch was the Polly iOS app line. That product no longer exists.

**PRs #1 and #2** (both opened 2026-04-01 by Copilot, both drafts, both targeting
`development`, both with `dirty` merge state and no review comments) proposed three
spec documents — `GESTURE_LAYER.md`, `AGENT_BUILDER.md`, `WARD.md` — at the repo root.

**That work was already done properly.** Two later commits on `development` integrated
the same specs into a structured `openspec/` tree:

- `3fd4be2` openspec: incorporate Gesture Layer, Agent Builder, Ward specs
- `cb0c63d` openspec: incorporate GESTURE_LAYER (full) + WEB_FETCH_SKILL

`development:openspec/GESTURE_LAYER.md` says so explicitly: *"All spec actions
incorporated into openspec."* PR #2 was a re-do of PR #1 (opened two minutes later,
branch named "…-again").

Both PRs were closed as superseded. Their content survives in two places:

- **`openspec/`** — the *integrated* form, on `archive/ios-specs-2026-12-20`. This is
  the successor; the specs were rewritten into per-phase task lists.
- **`archive/pr-drafts/`** — the PRs' *own* draft form, on `archive/pr-specs-2026-12-20`.
  The PRs were never merged, so this content lived only in the PR branches. Recovered
  from `refs/pull/1/head` and `refs/pull/2/head`, which survive on the remote even
  after the branches are deleted.

Kept because the drafts are the original root-level narrative the openspec task-lists
were derived from, and because PR #2 contains `gestures.tsx`, which has no equivalent
anywhere else.

### Branch layout after the cleanup

| Branch | What it is |
|---|---|
| `main` | **canonical** — the active workspace |
| `archive/ios-specs-2026-12-20` | the old `development` branch, preserved: 140 `polly-ios/` files, 118 root-level markdown specs, and the whole `openspec/` tree. **These 118 specs exist nowhere else** — `main/` has none of them. |
| `archive/pr-specs-2026-12-20` | the *contents* of the two closed PRs, recovered from `refs/pull/{1,2}/head` (which survive branch deletion). Under `archive/pr-drafts/`. Includes `polly-ios/app/(main)/gestures.tsx` — the only occurrence of that file anywhere. |
| `archive/pre-ios-rewrite` | the pre-iOS line |
| `archive/projects-checkout-2026-12-20` | the retired `workspace/projects/` clone's 181-commit history |
| `master` | superseded by `main` |

`development` itself is still on the remote as a duplicate of
`archive/ios-specs-2026-12-20`. It can be deleted whenever you like — the archive
branch is the same commit (`b884040`) under a clearer name.
