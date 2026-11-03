# Fork Audit: btrailor/aleph + btrailor/libavr32

An exhaustive look at what the fork branches actually contain, measured against monome's code and conventions. Verified 2026-07-04 against live GitHub state. Findings are ordered by how much they matter.

## 1. Branch reality vs. mental model

The working assumption was: `main` = CDC grid on v0.7.1; `develop` = attempted CDC on v0.8. **Neither is accurate**, and the discrepancy explains a lot of confusion:

| branch | believed | actual (verified) |
|---|---|---|
| `main` | 0.7.1 + CDC | **bees 0.8.3 hybrid.** Contains upstream dev HEAD in full (merge `828d0d5d` "Merge origin/dev: bring in 0.8.x changes"), plus CDC work, beekeep-M1 work, and cleanup. `version.mk` = 0.8.3. **The dev merge reverted the monome poll callback to `ftdi_read()` — main as committed does not read CDC grids at all** (§2b). |
| `develop` | 0.8 + CDC attempt | upstream dev HEAD + 63 commits: CDC merge (`6ac949b2`), scene-convert stub, param debug logging, doc reorganization. Also 0.8.3. |
| `cdc-support-clean`, `cdc-dev` | — | **The actual "working CDC" lineage.** Base `bee18b7f` "Establish clean development baseline" = bees **0.7.2**, sitting on `3598c16d` (a non-upstream commit) atop dev-lineage `ecf1b324` — i.e. **upstream dev minus its last ~129 commits**. Not master. Not 0.7.1. |

Consequences:

- **"CDC worked on 0.7.1" is a misnomer.** It worked on a late-dev snapshot that still said 0.7.2 in version.mk (the 0.8.0 bump `46834039` is in the 129 missing commits). The good news: your working CDC implementation is already architecturally 0.8-era (libavr32 submodule, mempool net, kria/ww ops). The port gap to dev HEAD is 129 upstream commits — mostly the timing overhaul and the scene-compat breaks (`02-master-dev-diff.md` §5, §7) — not the 864-commit chasm it appeared to be.
- **Scenes saved on the working build are 0.7.2-format.** Loading them on `develop` (0.8.3) crosses the exact boundary where op_ww gained 2 inputs, op_kria gained 1, and zero-output ops gained dummy outputs. See `04-grid-scene-bug-analysis.md`.
- GIT_STRATEGY.md (2026-01-11) already describes main as "v0.8.3 releases" — the docs and the stated mental model disagree; the docs are right.

## 2. Reproducibility failures (fix these before any debugging is trustworthy)

### 2a. `develop` pins a libavr32 commit that no longer exists
`.gitmodules`/submodule pin on develop = `02469a28…` ("Pin libavr32 to commit 02469a2 (aleph-cdc-compat)", aleph commit `987382b4`). Fetching that SHA from github.com/btrailor/libavr32 fails: **"not our ref"** — it was force-pushed away and garbage-collected server-side. A fresh clone of develop cannot check out its submodule. The only place this exact libavr32 state exists is your local working tree.

**Action**: from the local machine, `cd libavr32 && git log -1` — if HEAD is 02469a2, push it to a branch (`git push origin HEAD:refs/heads/aleph-develop-pin`). If local HEAD differs from the pin, commit the actual state and re-pin.

### 2b. `main` / `cdc-support-clean` reference code that exists in NO pushed libavr32 commit
Both pin libavr32 `f4643808` (cdc-transport lineage). Verified facts:
- `f4643808` does **not** contain `src/monome_transport.c` (first appears in the next commit, `4389790`, cdc-transport HEAD).
- `cdc-support-clean`'s poll callback (`apps/bees/src/app_timers.c:136`) calls **`monome_read_transport()`** — and `git grep` across the ENTIRE pushed history of btrailor/libavr32 finds **no definition of that symbol anywhere**. The defined symbol at `4389790` is `monome_transport_read()` (the name develop uses). The hardware-verified "working CDC" build therefore compiled against a local libavr32 state that was never pushed.
- `main` HEAD is worse: the upstream-dev merge (`828d0d5d`) **reverted the poll callback to `ftdi_read()`** while `aleph_avr32_src.mk:41` still compiles `$(LIB_AVR32)src/monome_transport.c`. As committed, main never polls the CDC transport — a CDC grid would enumerate but produce no key input. main's "0.8.3 stable release" status is nominal.

**Action**: recover the local libavr32 state from the working machine and push it; re-point pins at real commits; restore the `monome_transport_read()` call in main's poll callback (or retire the branch's CDC claim); then prove both branches from a scratch clone in Docker.

### 2c. The repo lives inside iCloud, and iCloud has been writing to it
`develop` has **committed** iCloud conflict artifacts: `avr32/src/app 2.c`, `fat_access 2.c`, `fat_access 3.c`, `monome_transport 2.c/h`, `print_funcs 2.h`, `usb/cdc/cdc 2.h`, `picolisp/version 2.mk`, plus `scene_convert.c.bak` — dozens of files. The local libavr32 working tree also contains `monome_transport 2.c` etc. **inside the submodule**. These are iCloud sync-conflict copies of a git working tree. Aleph makefiles use explicit source lists so the duplicates probably aren't compiled, but they poison greps, diffs, IDE indexing, and agents' code search, and they signal that the source of truth (git) and the sync layer (iCloud) are fighting.

**Action**: get the canonical repos out of iCloud (e.g. `~/dev/aleph`), keep only docs/notes in iCloud. Then `git rm` every `"* 2.*"`, `"* 3.*"`, `*.bak`, `*.d` artifact and add gitignore rules (`* 2.*` etc.).

### 2d. Makefile duplication on develop
`apps/aleph_avr32_src.mk` lists `$(LIB_AVR32)src/monome_transport.c` **twice** (lines 28 and 43) and the CDC include dir twice (lines 83 and 86). Depending on make's handling this is a duplicate-symbol link error or silent luck. Additionally `avr32/src/monome_transport.c` and `avr32/src/usb/cdc/cdc.h` exist in the ALEPH tree on develop while the makefile pulls the LIB_AVR32 copies — two versions of the same interfaces in one include space.

**Action**: one copy, one location. If monome_transport lives in libavr32, delete the avr32/src copies; dedupe the .mk.

## 3. CDC implementation audit — against monome's standard

### 3a. What monome's standard actually is now
**monome/libavr32 `main` has official CDC support** (post-2021-grid): `uhi_cdc` driver; `monome.c` dispatches through function pointers `serial_read`/`serial_write`/`tx_busy`/`serial_connected`, assigned per transport at connect time (`monome.c:220` ftdi, `monome.c:966` cdc — verified); VID 0x0483 detection; grid-size query for CDC (`d173d0e` "check cdc grid size"); CDC arc support (`db219e1`). This is battle-tested by current teletype/ansible firmware. **Any long-term aleph CDC should converge on this**, not maintain a parallel implementation.

### 3b. The fork's TWO divergent CDC implementations

**`cdc-transport` (used by main / cdc-support-clean — the one that works on hardware)**
22 commits on `0ff60de` (upstream May 2021, pre-official-CDC). Reimplements CDC as a transport table (`monome_transport.c`: fn-pointer arrays for write/read/tx_busy/setup/rx_* per transport enum), rather than upstream's per-connect pointer assignment. Aleph-side integration (`2dbe1408`) is small and clean: makefile additions, `monome_read_transport()` (→ later `monome_transport_read()`) in the 1ms poll callback, `kEventCdcConnect/Disconnect` handlers in `avr32/src/main.c` mirroring the FTDI handler pattern. Deviations from monome standard worth flagging:
- `c700eba` "Simplify modern grid detection: **assume 128 grid, skip problematic query**" — grid size is hardcoded; a 64 or 256 CDC grid will misbehave. Upstream main queries size (`d173d0e`).
- ~15 of the 22 commits add `print_dbg` debug output through enumeration, transport selection, and **the read path** (`f464380` is literally "Add debug output for transport selection and read functions" — and it's the pinned commit). The read path runs at 1ms cadence; blocking UART prints there are a standing timing hazard. The "known issues: some scenes have pre-existing bugs" note in `2dbe1408`'s message is the first recorded sighting of the scene bug — on the WORKING branch.
- `58a30bf`/`2421eb7` HID-vs-CDC claim-order churn resolved by driver registration order (`66ec7de` FTDI, CDC, HID) — reasonable, matches upstream's ordering concept.

**`aleph-cdc-compat` (intended for develop)**
4 commits on the same `0ff60de` base: ports upstream's official function-pointer dispatch into monome.c (`9d3043b` "Update monome.c/h from upstream: add CDC function pointer dispatch"). Closer to monome standard in shape — but it does NOT contain `monome_transport.c`, while develop's makefile and `app_timers.c` (`monome_transport_read()`) expect the transport-table API. The dangling pin `02469a2` presumably held some fusion of the two. **develop is wired to an API that no live libavr32 branch provides.** This alone makes develop's behavior unreproducible and semi-unknowable.

### 3c. Base-version gap
Both fork libavr32 branches build on `0ff60de` (May 2021). Upstream aleph dev pins `a1376d63` (Nov 2017). Between them: 88 upstream commits of teletype/ansible-era drift (USB stack, timers, monome.c internals). So develop swaps aleph's 2017-vintage HAL for a 2021+CDC-hacked HAL **in one move**, with no bisectable intermediate. Behavioral differences in timers/events/USB between those HAL generations land on aleph untested. (The working branch took the same risk and got away with it; develop's variant did not.)

### 3d. Verdict on the 0.7.x implementation ("was it properly done?")
The **aleph-side** integration pattern is sound and idiomatic (mirrors FTDI handler/event conventions; poll-timer swap is the right seam). The **libavr32-side** is a working prototype, not a mergeable implementation: hardcoded 128 grid, pervasive debug prints, parallel-to-upstream architecture, and it predates/ignores upstream's official CDC. It is "solid" as a proof of concept — and the right long-term move is to **retire both fork CDC branches in favor of modern monome/libavr32 main + an `conf/aleph` port**, contributing anything aleph-specific upstream. See `05-roadmap.md`.

## 4. Defensive-code findings on develop (masking real faults)

- `avr32/src/bfin.c` `bfin_wait_ready()` now breaks out after ~1s timeout **and proceeds** (SPI param writes against a hung DSP). Upstream spins forever — also bad, but the timeout converts a visible hang into silent corruption. If used, it must signal failure upward, not fall through.
- `avr32/src/control.c` `ctl_param_change()` silently drops idx ≥ 256. Same pattern: symptom suppression at the boundary where the bug should be caught loudly.
- `apps/bees/src/param.c` (`6e2c7334`): ~30 `print_dbg` calls **per parameter** in `param_unpickle`/`pdesc_unpickle`. A module with ~90 params emits kilobytes of blocking UART traffic during every scene load, serialized inside `app_pause()`. This materially reshapes scene-load timing (see bug doc, mechanism C).
- `common/types.h` bool shim + BEEKEEP guards — fine, desktop-only.
- `scene_convert.h` + `scene_convert.c.bak` — the converter exists as a stub/dead file; nothing calls it. The scene-migration analysis docs (../scene-migration/) are further along than the code.

## 5. Hygiene inventory (quick list)

- Committed build artifacts: beekeep binaries/app bundles on main (later gitignored, history still heavy); `*.d` dependency files visible in local tree.
- Branch sprawl: `dev` (mirror of upstream), `develop`, `main`, `cdc-dev`, `cdc-support-clean`, `bees-1.0-dev-v0.8`, `beekeep-m1` — with three different candidate "baselines". GIT_STRATEGY.md's main/develop model is right; the CDC branches should be tagged (`archive/cdc-*`) and deleted after their unique commits are confirmed merged.
- Duplicate doc trees: `docs/`, `development/docs/`, plus `debugging 2/` iCloud artifact dirs.
- The fork never set an upstream remote convention in docs; several analyses in ../planning compare against the wrong baseline ("0.7.1") — worth a doc pass after this audit.

## 6. What is genuinely good (keep it)

- The instinct to establish `bee18b7f` as a clean baseline and build CDC as a small aleph-side delta was right; `2dbe1408` is a model-sized integration commit.
- beekeep-M1 work (dynamic-array unpickle guards `7a397366`, NULL-safety `6ba5ea93`, legacy 6-byte op_random pickles `aafc2adb`) shows exactly the right defensive pattern **on the desktop side**, where tolerant parsing is appropriate.
- The scene-migration analysis docs correctly identified operator-ID and output-count drift as the core compat problem before this audit confirmed it in git archaeology.
- Pinning libavr32 intentionally (GIT_STRATEGY.md) is the right policy — it just needs pins that exist.
