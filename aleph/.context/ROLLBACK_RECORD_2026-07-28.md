# Aleph Bees — Rollback Record
*Created 2026-07-28 by Polly (subagent)*

## Purpose

This record documents all recent git/substrate changes made on 2026-07-14 through 2026-07-28 so they can be reverted if the runtime investigation shows they introduced the operator/connection crimping issue.

**Important context:** the runtime issue (operators/connections crimping on hardware) was **NOT fixed** by these changes. The build now succeeds from a fresh clone, but the on-device behavior remains broken. This record exists in case the substrate work itself is later implicated.

---

## Canonical repo locations

- **Primary canonical repo**: `/Users/brettgershon/aleph`
- **Older working copy**: `/Users/brettgershon/aleph-repo`
- **GitHub remote**: `git@github.com:btrailor/aleph.git`
- **Upstream monome mirror**: `/Users/brettgershon/aleph-monome`

---

## 1. Branch alignment / archive tags

### Current state (new)
- GitHub `origin` only has two branches:
  - `refs/heads/develop` → `e914a0c8f70553bc69d86ced312c127738ad04ed`
  - `refs/heads/main` → `80618a2fd60acaf5d573ba5689685d9fb865d433`
- GitHub default branch is `develop` (verified via `gh api` and `git ls-remote --symref origin HEAD`).
- One-off branches were archived as `archive/*` tags on origin:
  - `archive/beekeep-m1`
  - `archive/bees-1.0-dev-v0.8`
  - `archive/cdc-grid-on-0.8.1`
  - `archive/cdc-grid-on-stable`
  - `archive/cdc-support-clean`
  - `archive/cdc-transport-poc`
  - `archive/dev`
  - `archive/develop-local`
  - `archive/develop-local-before-revert`
  - `archive/origin-main-working`

### Previous state (old)
- Multiple local branches existed: `beekeep-m1`, `cdc-dev`, `cdc-grid-on-0.8.1`, `cdc-grid-on-stable`, `cdc-support-clean`, `develop-local`, `main`, `develop`.
- GitHub default branch was likely `main` (from earlier records).

### Revert commands

If you need to restore a one-off branch from its archive tag (example for `cdc-grid-on-0.8.1`):

```bash
cd /Users/brettgershon/aleph
git fetch origin
git checkout -b cdc-grid-on-0.8.1 origin/archive/cdc-grid-on-0.8.1
# or from the lightweight tag
git checkout -b cdc-grid-on-0.8.1 archive/cdc-grid-on-0.8.1
```

To restore the old branch model with many remote branches, you would need to recreate and push each branch from its archive tag.

To switch GitHub default branch back to `main`:
- Use GitHub web UI → Settings → Branches → set default to `main`, **or**
- `gh api repos/btrailor/aleph -X PATCH -f default_branch=main`

---

## 2. libavr32 submodule re-pinning

### Current state (new)

Both `origin/develop` and `origin/main` now pin:
- **libavr32 URL**: `https://github.com/monome/libavr32.git`
- **libavr32 branch**: `main`
- **libavr32 commit**: `b37dc3f6c67a796072ae9196551938c9d2863875`

In `/Users/brettgershon/aleph`:
```text
[submodule "libavr32"]
	path = libavr32
	url = https://github.com/monome/libavr32.git
	branch = main
```

### Previous state (old)

The `develop` branch previously pointed to:
- **libavr32 URL**: `https://github.com/btrailor/libavr32.git`
- **libavr32 branch**: `aleph-cdc-compat`
- **libavr32 commit**: `02469a28a7ac56b2a3e57600ea9c202d1d02bbed` (dangling, unfetchable)

Then briefly:
- **branch**: `aleph-cdc-compat`
- **commit**: `9d3043b07fa76ba4c0bc2f143488b978e33feb34`

The `main` branch previously pointed to:
- **libavr32 URL**: `https://github.com/btrailor/libavr32.git`
- **libavr32 branch**: `cdc-transport`
- **libavr32 commit**: `9468ee2f7e26662dbd13bb5e7a54c70f962f0b19`

### Exact commits that changed this

**`develop` branch in `/Users/brettgershon/aleph`:**
1. `bec4cba54647` — "Update libavr32 submodule URL to btrailor fork and update pin"
   - `.gitmodules` URL: `monome/libavr32` → `btrailor/libavr32`
   - `.gitmodules` branch: `cdc-transport` → `aleph-cdc-compat`
   - `libavr32` pin: `9468ee2f` → `9d3043b0`
2. `061425395b56` — "chore(submodule): re-pin libavr32 to monome/libavr32 main (b37dc3f)"
   - `.gitmodules` URL: `btrailor/libavr32` → `monome/libavr32`
   - `.gitmodules` branch: `aleph-cdc-compat` → `main`
   - `libavr32` pin: `9d3043b0` → `b37dc3f6`

**`main` branch:**
1. `67bcbb32` — "Update libavr32 submodule URL to btrailor fork and initialize"
   - `.gitmodules` URL: `monome/libavr32` → `btrailor/libavr32`
   - `libavr32` pin: `f4643808` → `b37dc3f6`
2. `151ab515` — "chore(submodule): re-pin libavr32 to monome/libavr32 main (b37dc3f)"
   - `.gitmodules` URL: `btrailor/libavr32` → `monome/libavr32`
   - `.gitmodules` branch: (none) → `main`
   - `libavr32` pin: stayed `b37dc3f6`

### Revert commands

To revert `develop` to the old `btrailor/libavr32` `aleph-cdc-compat` pin (last fetchable state):

```bash
cd /Users/brettgershon/aleph
git checkout develop
git checkout 9d3043b07fa76ba4c0bc2f143488b978e33feb34 -- libavr32
cat > .gitmodules <<'EOF'
[submodule "libavr32"]
	path = libavr32
	url = https://github.com/btrailor/libavr32.git
	branch = aleph-cdc-compat
EOF
git add .gitmodules libavr32
git commit -m "Revert libavr32 pin to btrailor/libavr32 aleph-cdc-compat (9d3043b)"
# then push with care: git push origin develop --force-with-lease
```

To revert `develop` all the way to the original monome `cdc-transport` pin:

```bash
cd /Users/brettgershon/aleph
git checkout develop
git checkout 9468ee2f7e26662dbd13bb5e7a54c70f962f0b19 -- libavr32
cat > .gitmodules <<'EOF'
[submodule "libavr32"]
	path = libavr32
	url = https://github.com/btrailor/libavr32.git
	branch = cdc-transport
EOF
git add .gitmodules libavr32
git commit -m "Revert libavr32 pin to btrailor/libavr32 cdc-transport (9468ee2f)"
# then push with care
```

To revert `main` to its old `btrailor/libavr32` `cdc-transport` pin:

```bash
cd /Users/brettgershon/aleph
git checkout main
git checkout 9468ee2f7e26662dbd13bb5e7a54c70f962f0b19 -- libavr32
cat > .gitmodules <<'EOF'
[submodule "libavr32"]
	path = libavr32
	url = https://github.com/btrailor/libavr32.git
	branch = cdc-transport
EOF
git add .gitmodules libavr32
git commit -m "Revert libavr32 pin to btrailor/libavr32 cdc-transport (9468ee2f)"
```

To go back to the current state after any revert:

```bash
git checkout b37dc3f6c67a796072ae9196551938c9d2863875 -- libavr32
cat > .gitmodules <<'EOF'
[submodule "libavr32"]
	path = libavr32
	url = https://github.com/monome/libavr32.git
	branch = main
EOF
git add .gitmodules libavr32
git commit -m "Restore libavr32 pin to monome/libavr32 main (b37dc3f)"
```

---

## 3. `aleph_avr32_src.mk` / `monome_transport.c` deduplication

### Current state (new)
- Stale `monome_transport.c` duplicates were removed.
- CDC sources are referenced through the single libavr32 submodule path.
- `apps/bees/src/app_timers.c` no longer includes `monome_transport.h` (it includes `monome.h`).

### Relevant commits
- `4cd8117b` — "Remove stale monome_transport.c duplicates and deduplicate CDC paths" (develop)
- `bf832149` — "Remove stale monome_transport.c and add CDC sources to aleph_avr32_src.mk" (main)
- `e914a0c8` — "fix: align CDC event names with upstream libavr32" (develop)

### Revert commands

If deduplication introduced the runtime issue, restore from the archive tag that predates the cleanup:

```bash
# For develop pre-deduplication state, inspect archive tags to find the right one
git show archive/cdc-grid-on-0.8.1:apps/bees/src/app_timers.c
git show archive/cdc-grid-on-0.8.1:apps/aleph_avr32_src.mk
# Restore specific files from an archive tag
git checkout archive/cdc-grid-on-0.8.1 -- apps/aleph_avr32_src.mk apps/bees/src/app_timers.c
# Or revert the specific commits
git checkout develop
git revert --no-commit 4cd8117b e914a0c8
# Build and test
```

**Note:** `e914a0c8` changed event names in `avr32/src/main.c`:
- `kEventCdcConnect` → `kEventSerialConnect`
- `kEventCdcDisconnect` → `kEventSerialDisconnect`

If the old event names are needed, revert this commit or edit the file back:

```bash
git checkout develop
git checkout 248035e4 -- avr32/src/main.c
# 248035e4 is the commit before the rebase; it contains the old kEventCdcConnect names.
git commit -m "Revert CDC event name alignment"
```

The `248035e4` commit hash can also be found in the reflog:

```bash
git reflog develop -- | head -5
```

---

## 4. `GIT_STRATEGY.md`, `BUILD.md`, and README branch-model docs

### Current state (new)
- `GIT_STRATEGY.md` exists on both `develop` and `main`.
- README references branch model and archive tags.
- `BUILDING_BEES_GUIDE` and `GETTING_STARTED` were collapsed into `BUILD.md` on `develop` (commit `ed722408`).

### Relevant commits
- `3f9924c2` — "docs: add GIT_STRATEGY.md" (develop)
- `80618a2f` — "docs: add GIT_STRATEGY.md" (main)
- `de965fab` — "docs(README): add branch model note and archive tag pointers" (develop)
- `301482d6` — "docs(README): add branch model note and archive tag pointers" (main)
- `ed722408` — "Docs: collapse BUILDING_BEES_GUIDE / GETTING_STARTED into BUILD.md" (develop)

### Revert commands

These are documentation-only changes and are unlikely to affect runtime, but for completeness:

```bash
cd /Users/brettgershon/aleph
git checkout develop
git revert --no-commit 3f9924c2 de965fab ed722408
# Then commit and push if needed
```

---

## 5. Full branch rollback to pre-2026-07-14 state

If everything needs to be rolled back to before the recent substrate work, use the archive tags:

```bash
# Reset develop to the pre-cleanup state (choose the appropriate archive tag)
git checkout develop
git reset --hard archive/cdc-grid-on-0.8.1
# or
# git reset --hard 987382b4  # the last commit before the dangling-pin rescue

# Reset main to the pre-cleanup state
git checkout main
git reset --hard archive/origin-main-working
# (4db08d25 is the tagged object; verify with git show archive/origin-main-working)
```

**Force-push with extreme caution** — this rewrites published history:

```bash
git push origin develop --force-with-lease
git push origin main --force-with-lease
```

---

## 6. Local working copy differences

### `/Users/brettgershon/aleph`
- Currently on `develop`.
- `git status` shows `M libavr32` — the checked-out submodule commit is `162b653c1462ec50e7132ad59f18d39c40bfa2a2`, but the parent repo expects `b37dc3f6c67a796072ae9196551938c9d2863875`.
- This means the local libavr32 worktree has uncommitted working changes on top of the pinned commit. The parent repo pin is `b37dc3f6`; the local worktree is at `162b653`.

### `/Users/brettgershon/aleph-repo`
- Currently on `cdc-grid-on-0.8.1`.
- Has worktrees `+ develop` and `+ main`.
- `main` and `develop` worktrees already pin `b37dc3f6`.
- The `cdc-grid-on-0.8.1` worktree pins `f4643808` (older btrailor fork state).

### Stash in `/Users/brettgershon/aleph`
- A stash `b5fa9c68` exists on `cdc-grid-on-0.8.1`: "WIP on cdc-grid-on-0.8.1: f2a3eea2 Port CDC grid support to 0.8.1".
- Contains uncommitted simulator/beekeep test additions and `app_timers.c` / `op_pool.h` / `op_ww.c` changes.
- To restore: `git stash pop` while on `cdc-grid-on-0.8.1`.

---

## 7. Key commit hashes for quick reference

| Description | Commit |
|---|---|
| Current `origin/develop` HEAD | `e914a0c8f70553bc69d86ced312c127738ad04ed` |
| Current `origin/main` HEAD | `80618a2fd60acaf5d573ba5689685d9fb865d433` |
| Current libavr32 pin (both branches) | `b37dc3f6c67a796072ae9196551938c9d2863875` |
| Previous btrailor fork pin (develop) | `9d3043b07fa76ba4c0bc2f143488b978e33feb34` |
| Original monome cdc-transport pin (develop) | `9468ee2f7e26662dbd13bb5e7a54c70f962f0b19` |
| Old dangling libavr32 pin (develop) | `02469a28a7ac56b2a3e57600ea9c202d1d02bbed` |
| Local libavr32 worktree HEAD | `162b653c1462ec50e7132ad59f18d39c40bfa2a2` |
| btrailor/libavr32 aleph-develop-substrate head | `162b653c1462ec50e7132ad59f18d39c40bfa2a2` |
| btrailor/libavr32 cdc-transport tip (as of 2026-07-14) | `4389790` (per workboard comments; verify with `git ls-remote`) |

---

## 8. Runtime issue note

> The runtime issue (operators/connections crimping on Aleph hardware) was **NOT** fixed by the recent substrate changes. The fresh-clone Docker build now succeeds and produces `aleph-bees.hex`, but on-device behavior remains broken.
>
> A new workboard card tracks the investigation: `39c9f593-14d8-4dbb-b165-30a708620e8b` — "Investigate operator/connection crimping runtime issue on hardware".
