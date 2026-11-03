# Aleph Bees — Complete Unblock Guide
*Created 2026-07-28 by Polly*

## Why this guide exists

You lost the thread because the work was spread across 11 child cards on the aleph-bees board, the parent (Phase A) got archived after marking itself "done" prematurely, and three critical cards have been blocked for 9-11 days. This guide is the single consolidated path to getting unblocked.

## Current state (as of 2026-07-28)

### ✅ What's done
- Repo canonicalized at `/Users/brettgershon/aleph` (non-iCloud)
- `monome_transport.c` deduplication completed across all 4 branches (beekeep-m1, develop, main, cdc-dev)
- Branch model aligned: only `main` + `develop` remain on GitHub; one-off branches archived as `archive/*` tags; GitHub default branch switched to `develop`
- libavr32 submodule re-pinned to `monome/libavr32` main HEAD `b37dc3f` on both branches
- `GIT_STRATEGY.md` written and committed to both branches
- `aleph_avr32_src.mk` deduplicated

### 🚫 What's blocked and why

---

## Card 1: `6d0c` — Prove fresh-clone Docker build + test-scene load
**Priority: URGENT | Blocked: 11 days | This is the critical path. Everything else waits on this.**

The last attempt got close. The build progressed past the Makefile but failed because:
- `develop` branch's `main.c` expects `kEventCdcConnect`
- The committed libavr32 state (monome/libavr32 main @ `b37dc3f`) renamed them to `kEventSerialConnect`
- The agent was testing `cdc-transport` tip `4389790` on `btrailor/libavr32` as an alternative pin when it was blocked

### Steps to unblock

**Step 1: Resolve the kEventCdcConnect/kEventSerialConnect mismatch**

Two options — **Brett needs to decide:**

- **Option A:** Pin libavr32 to a commit/branch that still has `kEventCdcConnect` (the `cdc-transport` branch tip `4389790` on `btrailor/libavr32` was being tested — this keeps the fork alive as the source of truth)
- **Option B:** Update `main.c` in develop to use `kEventSerialConnect` to match upstream monome/libavr32 main (cleaner — aligns with upstream, eliminates fork dependency)
- **Recommendation:** Option B is cleaner — align with upstream naming rather than depending on a fork branch. But Option A may be faster if the cdc-transport branch has other needed changes.

**Step 2: Fresh-clone Docker build**

From a clean clone of `develop`:
```bash
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
git clone https://github.com/btrailor/aleph.git /tmp/aleph-test
cd /tmp/aleph-test && git checkout develop
git submodule update --init --recursive
docker run --rm --platform=linux/amd64 \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"
```

**Step 3: Verify hex output**
Confirm `apps/bees/aleph-bees.hex` is produced.

**Step 4: Test scene load**
Load a known-good test scene on hardware (or emulator) and confirm it does not scramble the network.

**Step 5: Collapse build docs**
Merge `BUILDING_BEES_GUIDE` and `GETTING_STARTED` into one canonical build doc.

**Step 6: Push develop**
Once build is proven clean, push the final state.

---

## Card 2: `67d0` — Move canonical repos out of iCloud
**Priority: HIGH | Blocked: 11 days | Blocked BY: Card 1 (6d0c)**

Repo move waits for the build to be proven on a settled branch so the new home doesn't fossilize a broken state.

### Steps (after 6d0c is done)
1. Confirm `/Users/brettgershon/aleph` is the single canonical repo (already established)
2. Purge 71 iCloud conflict artifacts (`* 2.*`, `* 3.*`, `*.bak`) — none are tracked
3. Harden `.gitignore` against future conflict artifacts
4. Move iCloud snapshots to Trash
5. Retire `~/aleph-repo` (older non-iCloud copy)
6. Verify only one repo location remains

---

## Card 3: `e1ff` — Align branch model per GIT_STRATEGY.md
**Priority: HIGH | Blocked: 10 days | ACTUALLY DONE — lifecycle bug**

The work is complete. Proof passed: "only origin/main and origin/develop remain; both pin libavr32 b37dc3f; archive/* tags pushed; GitHub default branch is develop."

It's stuck in "blocked" because `workboard_claim` reported "card dependencies are not done" (the parent card 1f533d60 was archived). This is a lifecycle bug, not real work.

### Action needed
Manually mark this card done with proof reference. No additional work required.

**Remaining items noted in the completion comment:**
- `cdc-grid-on-0.8.1` local working branch has uncommitted aleph/libavr32 changes; needs separate resolution
- Dual canonical repos (`/Users/brettgershon/aleph` vs `/Users/brettgershon/aleph-repo`) still exist — resolved by Card 2
- btrailor/libavr32 fork branches (cdc-transport, aleph-cdc-compat, aleph-develop-substrate) were not archived — may want to archive or delete these

---

## Remaining cards (ready, not blocked)
- `ab53` — Gate scene-load debug prints behind DEBUG_SCENE (ready, normal priority)
- `cdd4` — Phases B–E placeholder (ready, low priority)

---

## Recommended execution order

1. **Today:** Resolve kEventCdcConnect naming mismatch (decide Option A vs B — needs Brett's input)
2. **Today/tomorrow:** Fresh-clone Docker build proof
3. **After build passes:** Push develop, mark 6d0c done with proof
4. **Immediate (no deps):** Mark e1ff done (work already complete, lifecycle bug)
5. **After 6d0c done:** Unblocked 67d0 — execute repo consolidation
6. **After all blocked cleared:** Resume Phase B–E work (ab53 debug prints, then features)