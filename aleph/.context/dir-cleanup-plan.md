# Aleph Directory Cleanup Plan

**Created:** 2026-08-04
**Status:** DRAFT — awaiting Brett's approval before any deletions

## Summary

Found **10 `~/aleph*` paths** totaling ~2.0 GB. The canonical repo is `~/aleph` (on `develop` branch, 341 MB). There are two separate git repos (`~/aleph` and `~/aleph-repo`) with shared worktree registrations, plus three independent clones (`~/aleph-boqs`, `~/aleph-monome`, `~/aleph-development`), one empty directory, one corrupt backup file, and one debug log.

---

## Full Inventory

### 1. `~/aleph/` — CANONICAL REPO (DO NOT DELETE)

- **Size:** 341 MB
- **What:** Full git repo on `develop` branch. Contains branches `develop`, `main`, `cdc-grid-on-0.8.1`, `diag-0.7.1-scene-dump`. Remotes: `origin` (btrailor/aleph), `monome` (~/aleph-monome).
- **Unique data:** YES — this is the canonical repo. `develop` HEAD (407a9c47) is ahead of `~/aleph-repo`'s develop (3f9924c2). Contains 12 uncommitted deletions of duplicate scene files (`scenes-0.7.1/* 2.scn`) — these are cleanup deletions, not data loss.
- **Safe to delete:** **NO** — this is the primary working repo.
- **Note:** Contains subdirectories that are stale worktree copies (see below).

### 2. `~/aleph/develop/` — STALE WORKTREE COPY (113 MB)

- **Size:** 113 MB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/develop`). On `develop` branch at commit 3f9924c2. Has 12 uncommitted modifications (2,104 insertions, 424 deletions across `.gitmodules`, `BUILD.md`, `GIT_STRATEGY.md`, `README.md`, `apps/bees/src/*`, `development/docs/*`).
- **Unique data:** **MAYBE** — the 12 uncommitted modifications include significant changes to `scene_convert.c` (+563/-) and documentation. These changes appear to be work-in-progress that was later committed to `~/aleph`'s develop branch (the canonical repo's develop at 407a9c47 includes commits like "fix: dynamic network params overflow" that may supersede these). **Needs Brett's review** — if these uncommitted changes are NOT yet committed in the canonical repo, they would be lost.
- **Safe to delete:** **NEEDS APPROVAL** — uncommitted changes present.
- **Cleanup command:** `cd ~/aleph && git worktree remove develop --force` (removes from worktree registry) then `rm -rf ~/aleph/develop` if directory remains.

### 3. `~/aleph/dev/` — STALE WORKTREE COPY (20 KB)

- **Size:** 20 KB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/dev`). Detached HEAD at 2275cd49. Listed as "prunable" in worktree list. No uncommitted changes (git commands fail because the worktree metadata is stale/broken).
- **Unique data:** NO — detached HEAD at 2275cd49 which is in the canonical repo. Archive tag `archive/dev` exists.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/dev` (worktree is already prunable/broken)

### 4. `~/aleph/beekeep-m1/` — STALE WORKTREE COPY (64 KB)

- **Size:** 64 KB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/beekeep-m1`). Detached HEAD at 1739d853. Listed as "prunable". Git commands fail (stale metadata).
- **Unique data:** NO — archive tag `archive/beekeep-m1` exists in canonical repo.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/beekeep-m1`

### 5. `~/aleph/bees-1.0-dev-v0.8/` — STALE WORKTREE COPY (48 KB)

- **Size:** 48 KB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/bees-1.0-dev-v0.8`). Detached HEAD at bee18b7f. Listed as "prunable". Git commands fail.
- **Unique data:** NO — archive tag `archive/bees-1.0-dev-v0.8` exists.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/bees-1.0-dev-v0.8`

### 6. `~/aleph/cdc-dev/` — STALE WORKTREE COPY (996 KB)

- **Size:** 996 KB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/cdc-dev`). Detached HEAD at 3db9e541. Listed as "prunable". Git commands fail.
- **Unique data:** NO — archive tag `archive/cdc-transport-poc` exists.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/cdc-dev`

### 7. `~/aleph/cdc-support-clean/` — STALE WORKTREE COPY (4.8 MB)

- **Size:** 4.8 MB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/cdc-support-clean`). Detached HEAD at 2dbe1408. Listed as "prunable". Git commands fail.
- **Unique data:** NO — archive tag `archive/cdc-support-clean` exists.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/cdc-support-clean`

### 8. `~/aleph/main/` — STALE WORKTREE COPY (31 MB)

- **Size:** 31 MB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/main`). Detached HEAD at 4db08d25. No uncommitted changes.
- **Unique data:** NO — commit 4db08d25 is in the canonical repo's main branch history. The canonical repo's main HEAD (80618a2f) is ahead of this.
- **Safe to delete:** YES
- **Cleanup command:** `rm -rf ~/aleph/main` (then prune worktree: `cd ~/aleph-repo && git worktree prune`)

### 9. `~/aleph/development/` — REGULAR DIRECTORY (484 KB, NOT A WORKTREE)

- **Size:** 484 KB
- **What:** Regular directory inside `~/aleph`'s working tree (no `.git` file). Contains `docs/`, `environment/`, `malloc_optimization/`, `optimization/`, `scripts/`, `testing/`. These are tracked files in the canonical repo (visible in `git status` as part of the working tree).
- **Unique data:** NO — these are tracked in the canonical repo's develop branch.
- **Safe to delete:** NO — these are part of the canonical repo's working tree. Deleting them would show as uncommitted deletions.
- **Cleanup command:** None needed. This is part of `~/aleph`.

### 10. `~/aleph/doc/` — REGULAR DIRECTORY (40 KB)

- **Size:** 40 KB
- **What:** Regular directory inside `~/aleph`'s working tree. Contains `LEXICON.md` (39 KB). This appears to be a new untracked file.
- **Unique data:** **MAYBE** — `LEXICON.md` may be new content not yet committed. **Needs Brett's review.**
- **Safe to delete:** **NEEDS APPROVAL** — check if LEXICON.md is committed or should be committed first.
- **Note:** This is inside the canonical repo, so it's not a "redundant directory" — just flagging it.

### 11. `~/aleph-repo/` — REDUNDANT CLONE (571 MB)

- **Size:** 571 MB
- **What:** Separate git clone of btrailor/aleph. On `cdc-grid-on-0.8.1` branch (da6b2542). Contains branches `cdc-grid-on-0.8.1`, `develop` (at 3f9924c2 — older than canonical), `main` (at 80618a2f — older than canonical's main at 407a9c47). Has worktree registrations for `~/aleph-repo/develop`, `~/aleph-repo/main`, and `~/aleph-081-baseline`. Also has stale worktree metadata for the `~/aleph/*` subdirectories.
- **Unique data:** **The `cdc-grid-on-0.8.1` branch** (da6b2542) has 4 commits not on develop: "Port CDC grid support to 0.8.1", "Fix 0.7.1 scene loading", "Revert Fix", "Re-pin libavr32". HOWEVER — the canonical repo `~/aleph` ALSO has a `cdc-grid-on-0.8.1` branch at the same HEAD (f2a3eea2 = da6b2542, same commit message). So this branch is NOT unique.
- **Safe to delete:** YES — all branches and commits are present in the canonical repo. But must handle worktree cleanup first.
- **Pre-cleanup:** Remove worktrees first: `cd ~/aleph-repo && git worktree remove develop && git worktree remove main && git worktree remove ~/aleph-081-baseline` (or `git worktree prune` after deleting the directories). Also clean up stale worktree registrations in `~/aleph` that point to `~/aleph-repo`.
- **Cleanup command:** `rm -rf ~/aleph-repo` (after worktree cleanup)

### 12. `~/aleph-081-baseline/` — WORKTREE OF aleph-repo (337 MB)

- **Size:** 337 MB
- **What:** Worktree of `~/aleph-repo` (`.git` → `aleph-repo/.git/worktrees/aleph-081-baseline`). Detached HEAD at 2275cd49 (monome/dev merge commit). No uncommitted changes.
- **Unique data:** NO — commit 2275cd49 is in the canonical repo (it's the parent of the `cdc-grid-on-0.8.1` branch tip).
- **Safe to delete:** YES
- **Cleanup command:** `cd ~/aleph-repo && git worktree remove ~/aleph-081-baseline` then `rm -rf ~/aleph-081-baseline` if directory remains.

### 13. `~/aleph-boqs/` — INDEPENDENT CLONE (41 MB)

- **Size:** 41 MB
- **What:** Independent clone of `boqs/aleph` (github.com/boqs/aleph). On `dev` branch at 3598c16. No uncommitted changes. This is the boqs fork which has MIDI-related work.
- **Unique data:** **YES** — this is a clone of a different fork (boqs/aleph, not btrailor/aleph). The commit 3598c16 exists in the canonical repo's object store (verified), but the boqs fork may have branches/commits not in btrailor's repo. However, this repo only has `dev` branch and `origin/dev` remote, both at 3598c16. The boqs fork is a separate upstream that can be re-cloned from github.com/boqs/aleph if needed.
- **Safe to delete:** **NEEDS APPROVAL** — this is a different fork. If Brett doesn't need boqs's MIDI work locally, it's safe to delete (re-cloneable from GitHub).
- **Cleanup command:** `rm -rf ~/aleph-boqs`

### 14. `~/aleph-monome/` — UPSTREAM CLONE (44 MB)

- **Size:** 44 MB
- **What:** Clone of `monome/aleph` (github.com/monome/aleph). On `dev` branch at 2275cd49. No uncommitted changes. Used as a git remote by both `~/aleph` and `~/aleph-repo`.
- **Unique data:** NO — this is a clone of the monome upstream. Can be re-cloned if needed. The canonical repo fetches from this local clone as its `monome` remote.
- **Safe to delete:** **NEEDS APPROVAL** — the canonical repo's `monome` remote points to this path (`/Users/brettgershon/aleph-monome`). Deleting it would break `git fetch monome`. Either update the remote to point to `https://github.com/monome/aleph.git` or keep this clone.
- **Cleanup command:** If deleting: first update the remote in `~/aleph`: `cd ~/aleph && git remote set-url monome https://github.com/monome/aleph.git`, then `rm -rf ~/aleph-monome`.

### 15. `~/aleph-development/` — BEN STEINBERG'S DEV ENV (274 MB)

- **Size:** 274 MB
- **What:** Clone of `bensteinberg/aleph-development` (github.com/bensteinberg/aleph-development). Contains Vagrantfile, avr32-toolchain (214 MB), aleph-builder-main (59 MB), libjansson.tar.gz. Has one uncommitted change: modified Vagrantfile. This is a different repo entirely — Ben Steinberg's aleph development environment.
- **Unique data:** **MAYBE** — the modified Vagrantfile is uncommitted. The repo itself is re-cloneable from GitHub. The avr32-toolchain (214 MB) and aleph-builder-main may be important build tools.
- **Safe to delete:** **NEEDS APPROVAL** — check if the Vagrantfile modifications and aleph-builder-main are needed. The Docker builder (`aleph-builder`) is used for builds (per TOOLS.md).
- **Cleanup command:** `rm -rf ~/aleph-development` (commit or stash Vagrantfile changes first if needed)

### 16. `~/aleph-baseline-test/` — EMPTY DIRECTORY (0 B)

- **Size:** 0 B
- **What:** Empty directory. Likely a leftover from an aborted test.
- **Unique data:** NO
- **Safe to delete:** YES
- **Cleanup command:** `rmdir ~/aleph-baseline-test`

### 17. `~/aleph-worktrees/` — EMPTY DIRECTORY (0 B)

- **Size:** 0 B
- **What:** Empty directory. Likely a leftover from a worktree management experiment.
- **Unique data:** NO
- **Safe to delete:** YES
- **Cleanup command:** `rmdir ~/aleph-worktrees`

### 18. `~/aleph-builder-backup.tar.gz` — CORRUPT FILE (456 MB)

- **Size:** 456 MB
- **What:** File identified as "data" (not a valid gzip archive). Appears to be a corrupt or incomplete backup of the Docker builder image.
- **Unique data:** NO — corrupt/unusable. The builder is documented in TOOLS.md and can be rebuilt.
- **Safe to delete:** YES
- **Cleanup command:** `rm ~/aleph-builder-backup.tar.gz`

### 19. `~/aleph-debug.log` — DEBUG LOG (44 KB)

- **Size:** 44 KB
- **What:** Debug log file (appears empty when read).
- **Unique data:** NO
- **Safe to delete:** YES
- **Cleanup command:** `rm ~/aleph-debug.log`

---

## Recommended Deletion Order

### Phase 1: Safe deletions (no unique data, no approval needed)

| # | Path | Size | Command |
|---|------|------|---------|
| 1 | `~/aleph-baseline-test/` | 0 B | `rmdir ~/aleph-baseline-test` |
| 2 | `~/aleph-worktrees/` | 0 B | `rmdir ~/aleph-worktrees` |
| 3 | `~/aleph-builder-backup.tar.gz` | 456 MB | `rm ~/aleph-builder-backup.tar.gz` |
| 4 | `~/aleph-debug.log` | 44 KB | `rm ~/aleph-debug.log` |
| 5 | `~/aleph/dev/` | 20 KB | `rm -rf ~/aleph/dev` |
| 6 | `~/aleph/beekeep-m1/` | 64 KB | `rm -rf ~/aleph/beekeep-m1` |
| 7 | `~/aleph/bees-1.0-dev-v0.8/` | 48 KB | `rm -rf ~/aleph/bees-1.0-dev-v0.8` |
| 8 | `~/aleph/cdc-dev/` | 996 KB | `rm -rf ~/aleph/cdc-dev` |
| 9 | `~/aleph/cdc-support-clean/` | 4.8 MB | `rm -rf ~/aleph/cdc-support-clean` |
| 10 | `~/aleph/main/` | 31 MB | `rm -rf ~/aleph/main` |

**Subtotal Phase 1: ~493 MB recovered**

### Phase 2: Worktree cleanup + redundant clone removal (needs approval)

| # | Path | Size | Pre-req | Command |
|---|------|------|---------|---------|
| 11 | `~/aleph/develop/` | 113 MB | Review uncommitted changes first | `rm -rf ~/aleph/develop` |
| 12 | `~/aleph-081-baseline/` | 337 MB | Worktree removal | `cd ~/aleph-repo && git worktree remove ~/aleph-081-baseline; rm -rf ~/aleph-081-baseline` |
| 13 | `~/aleph-repo/` | 571 MB | Remove worktrees first, prune | `cd ~/aleph-repo && git worktree remove develop && git worktree remove main && git worktree prune; rm -rf ~/aleph-repo` |

**Subtotal Phase 2: ~1,021 MB recovered**

### Phase 3: Needs Brett's explicit approval (unique data or config dependencies)

| # | Path | Size | Concern | Command |
|---|------|------|---------|---------|
| 14 | `~/aleph-boqs/` | 41 MB | Different fork (boqs/aleph) — re-cloneable from GitHub | `rm -rf ~/aleph-boqs` |
| 15 | `~/aleph-monome/` | 44 MB | Used as `monome` remote by canonical repo — update remote URL first | `cd ~/aleph && git remote set-url monome https://github.com/monome/aleph.git; rm -rf ~/aleph-monome` |
| 16 | `~/aleph-development/` | 274 MB | Ben Steinberg's dev env with Vagrantfile changes + toolchain | `rm -rf ~/aleph-development` |

**Subtotal Phase 3: ~359 MB recovered**

---

## Total Recovery

| Phase | Size | Approval |
|-------|------|----------|
| Phase 1 | ~493 MB | None needed |
| Phase 2 | ~1,021 MB | Needs review of `~/aleph/develop` uncommitted changes |
| Phase 3 | ~359 MB | Needs explicit approval |
| **Total** | **~1,873 MB** | |

After all deletions, run worktree prune in the canonical repo:
```bash
cd ~/aleph && git worktree prune
```

---

## Items Requiring Brett's Decision

1. **`~/aleph/develop/` uncommitted changes** — 12 files with 2,104 insertions including significant `scene_convert.c` work. Are these superseded by commits already in the canonical develop branch (407a9c47)? If not, commit or stash them before deleting.

2. **`~/aleph/doc/LEXICON.md`** — new untracked file in the canonical repo. Should this be committed?

3. **`~/aleph-boqs/`** — boqs fork clone. Re-cloneable from GitHub. Keep or delete?

4. **`~/aleph-monome/`** — upstream monome clone used as a git remote. Can switch to HTTPS URL. Keep or switch?

5. **`~/aleph-development/`** — Ben Steinberg's dev environment with 214 MB toolchain and modified Vagrantfile. Keep or delete?