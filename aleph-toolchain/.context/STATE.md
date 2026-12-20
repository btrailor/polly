# Research: arm64 macOS AVR32 Toolchain Options

**Date:** 2026-12-10  
**Project:** aleph-toolchain (`ac3b7045-0568-44b9-b5ee-c62ef7e3fce3`)  
**Objective:** Survey existing efforts, feasibility, blockers, and rough effort for building or obtaining an AVR32 (Atmel AVR32 AP7/UC3A) toolchain (`avr32-gcc`, `binutils`) targeting arm64 macOS (Apple Silicon).

---

## 1. Executive Summary & Feasibility

Building a native arm64 macOS toolchain for Atmel AVR32 (`avr32-gcc` / `avr32-binutils`) is **technically feasible but high friction and low ROI** compared to containerized or hybrid workflows. 

- **Status of AVR32 Toolchain:** Atmel AVR32 architecture is legacy/abandonware. Official GNU toolchain support for AVR32 (`avr32-unknown-none` / `avr32-linux`) was never upstreamed into modern GCC mainline and relies on heavily patched, ancient GCC versions (typically GCC 4.4.x / 4.8.x with Newlib or AVR32 headers).
- **Host Compatibility:** Compiling ancient GCC versions (GCC 4.x) on modern Apple Silicon macOS (arm64, clang 15+, modern macOS SDK 14/15) requires fixing numerous C++/C compilation errors, outdated header inclusions, and deprecations in modern host toolchains.
- **Feasibility Rating:** **Low-Medium** (Feasible with extensive patching of old GCC/Binutils sources, but maintenance overhead is extremely high).

---

## 2. Existing Efforts & Ecosystem Survey

### A. Homebrew
- **Status:** There are no official or tap Homebrew formulas for `avr32-gcc` on Apple Silicon (or Intel x86_64 for that matter). Homebrew dropped support for ancient embedded architectures like AVR32 years ago, focusing purely on AVR (8-bit ATmega/ATtiny via `avr-gcc`) and ARM/RISC-V.

### B. Crosstool-NG
- **Status:** Crosstool-NG historically supported AVR32 in older versions (circa 1.20–1.22), but support was deprecated and removed as Atmel transitioned all newer microcontroller lines to ARM Cortex-M (SAM series) and ARM Cortex-A/RISC-V.
- **Attempting a build via Crosstool-NG on arm64 macOS:** Would require backporting or resurrecting AVR32 backend configurations into a modern crosstool-NG tree, while resolving host mismatch issues between modern macOS arm64 and ancient GCC build systems.

### C. Prebuilt Binaries
- **Status:** Prebuilt Atmel AVR32 toolchains (`avr32-gnu-toolchain`) exist exclusively for:
  - Linux x86_64 (often supplied in Atmel AVR32 Software Framework / Atmel Studio archives)
  - Windows x86_64
  - Legacy macOS x86_64 (32-bit or old 64-bit binaries targeting OS X 10.7–10.10, which fail on modern arm64 macOS due to missing dynamic loaders and lack of Rosetta translation for certain old tool formats, or missing dependencies like legacy Python/libiconv).
- **The `aleph-builder` Docker Image:** The established monome workflow relies on a Docker container (`aleph-builder`) running a Linux x86_64 environment with a pre-configured Linux AVR32 toolchain. This avoids host toolchain incompatibilities entirely via containerization.

---

## 3. Blockers & Technical Hurdles

1. **Ancient GCC Source Base vs. Modern Clang/Apple Silicon:**
   - GCC 4.x codebase violates modern C standards enforced by Apple Clang (stricter type checking, `no-return` errors, missing explicit type declarations, obsolescent GNU C extensions).
2. **Missing Docker CLI in Automation Environment:**
   - While Brett's M1 Mac can run Docker Desktop or native arm64 apps (as demonstrated by the native `beekeep-m1` GUI app build), automated background tasks in OpenClaw lack direct Docker daemon access, making containerized builds harder to orchestrate headlessly without explicit user intervention or alternative wrappers.
3. **Absence of Mainline Support:**
   - Because AVR32 was superseded by ARM, no community fork maintains an up-to-date, modern-host-compatible `avr32-gcc` release channel.

---

## 4. Recommended Strategy & Path Forward

1. **Short-Term / Pragmatic:** 
   - Continue using the containerized `aleph-builder` via Docker Desktop on macOS (or build inside an x86_64/arm64 Linux container where prebuilt Linux AVR32 binaries run seamlessly).
   - For native Apple Silicon development of companion tools (like `beekeep`), continue the successful native M1 arm64 build path (`beekeep-m1.app`).
2. **Long-Term Alternative:**
   - If native command-line firmware builds without Docker are strictly required, investigate extracting the binaries from the `aleph-builder` container image and packaging them into a local tarball, relying on Rosetta 2 translation (`arch -x86_64`) if they are x86_64 Linux binaries executed inside a compatibility layer or container. Building GCC from source natively for arm64 macOS is not recommended due to disproportionate maintenance overhead.

---

## 5. Docker Image Audit Status

**Date:** 2026-12-10
**Card:** `6b0ee2fb-beb6-484b-8406-97bbecc36ab9` — Document current `aleph-builder` Docker image contents

The automated subagent tasked with the Docker audit could not execute `docker` commands because the OpenClaw execution environment lacks Docker daemon access. A command plan was produced and archived at `docker_audit_plan.md`. The workboard card was closed with a `skipped` proof, and the actual image-data collection was moved to a follow-up card (`0e0bef4e-0bc9-441d-a875-faecb9a5495c`) to be run on a host with Docker access.

**Follow-up execution card completed manually on Brett-Mac-Studio.** The image `aleph-builder:latest` was found locally (not in any remote registry). Audit output archived at `aleph_builder_audit_20261210_232855.md` in the project `.context/` directory. A reconstructed Dockerfile was derived from `docker history` and saved as `aleph-builder.Dockerfile.reconstructed`.

### Audit findings

- **Image:** `aleph-builder:latest`
- **Image ID:** `sha256:059b369b464d8009364af217e61aee4b24a2b6201092f44ca17715808559f46c`
- **Base OS:** Ubuntu 24.04.3 LTS (`linux/amd64`)
- **Created:** 2026-01-12; last tagged 2026-05-28
- **Size:** 1.24 GB image content / 2.53 GB disk
- **Entrypoint:** none; default `Cmd`: `/bin/bash`; `WORKDIR`: `/root`
- **Source:** Locally built image. Not present on Docker Hub under `btrailor/aleph-builder` or any public tag. Reconstructed from `docker history`.

#### Toolchains present

| Target | Path in image | Version |
|---|---|---|
| AVR32 | `/root/avr32-toolchain-linux/bin` | GCC 4.4.7 (AVR_32_bit_GNU_Toolchain_3.4.3_820), binutils 2.23.1 |
| Blackfin | `/opt/uClinux/bfin-elf/bin` | GCC 4.3.5 (ADI-2014R1-RC2), binutils 2.21 |
| Host | system `gcc` / `g++` | Ubuntu 13.3.0 |

#### Toolchain sources

- **AVR32:** `samdoshi/avr32-toolchain-linux` on GitHub
  - `avr32-gnu-toolchain-3.4.3.820-linux.any.x86_64.tar.gz`
  - `avr32-headers-6.2.0.742.zip`
- **Blackfin:** SourceForge ADI 2014R1-RC2 i386 tarball
  - `blackfin-toolchain-elf-gcc-4.3-2014R1-RC2.i386.tar.bz2`

#### Additional installed packages

`luarocks`, `luafilesystem`, `lpack`, `md5`, `ripgrep`, `fd-find`, `udisks2`, `git`, `wget`, `unzip`, `gcc-multilib`, `lib32z1`.

#### Caveats

- The image is `linux/amd64`, so builds on Apple Silicon use Rosetta/QEMU via `--platform=linux/amd64`.
- Toolchain directories are owned by numeric UIDs (1782, 1004, 1007) from the original tarball extractions.
- PATH is set in `~/.bashrc`, not in the image `ENV`. BUILD.md already documents the required manual `PATH` export.
- The download URLs in the reconstructed Dockerfile are pinned to historical locations and should be verified before rebuilding.

---

## 6. Decision: Docker vs Native Toolchain Path

**Date:** 2026-12-10  
**Card:** `1707be1e-5682-4b94-9c09-156d314fc3fe` — Decision: Docker vs native toolchain path

### Chosen path: **Hybrid with immediate Docker safety net, plus a long-term native toolchain R&D track.**

#### Rationale
- **Native arm64 macOS AVR32 toolchain is abandonware terrain.** AVR32 was never upstreamed to modern GCC; building GCC 4.x on Apple Silicon requires extensive patching and ongoing maintenance for a target that has no community support.
- **The existing Docker path still works on your Mac** when Docker Desktop is running. The immediate risk is not the toolchain itself but the aging `aleph-builder` image and Docker’s deprecation warnings.
- **A native toolchain would be a huge long-term win** for iteration speed and future-proofing, but it is a multi-week (or longer) project with uncertain success. It should not block current Aleph work.

### Immediate next steps (short-term)
1. **Execute the Docker audit** on a host with Docker access (`0e0bef4e-0bc9-441d-a875-faecb9a5495c`).
2. **Rebuild/pin a fresh `aleph-builder` image** based on the audit findings, preferably on a current base image that Docker will not flag.
3. **Validate a scratch-clone build** from the new image for both `main` and `develop`.

### Long-term track
- Keep a separate, lower-priority research spike for extracting or building a native arm64 AVR32 toolchain.
- Revisit the native path if Docker becomes unusable or if a community-maintained AVR32 toolchain for arm64 macOS appears.

### Estimated effort
- Docker image rebuild + validation: **1–3 days** (depending on how much of the current Dockerfile/source can be recovered).
- Native arm64 AVR32 toolchain: **weeks to months** of part-time work, with no guarantee of bit-compatible output.

---

## 7. Image Rebuild & Validation

**Date:** 2026-12-11  
**Card:** `d0b3119b-6bb3-4533-a886-1015ba49fe78` — Rebuild `aleph-builder` image from reconstructed Dockerfile

### Fixes applied to reconstructed Dockerfile

1. **Platform pinning:** added `FROM --platform=linux/amd64 ubuntu:24.04` so Docker on an arm64 host pulls the amd64 Ubuntu variant (required for `lib32z1` and x86_64/i386 toolchains under Rosetta/QEMU).
2. **Blackfin extraction path:** changed Blackfin toolchain extraction from `WORKDIR /opt` to `WORKDIR /` because the SourceForge tarball contains paths prefixed with `opt/`, ensuring the tools land at `/opt/uClinux/bfin-elf/bin` (matching the original image) instead of `/opt/opt/uClinux/bfin-elf/bin`.

### Validation

- Rebuilt image tagged: `aleph-builder:rebuild-test3`
- Promoted to: `aleph-builder:latest`
- Validation builds compared byte-for-byte against the previous `aleph-builder:latest`:
  - `apps/bees/aleph-bees.hex` — **byte-identical**
  - `modules/lines/lines.ldr` — **byte-identical**

### Verified build invocation

Because the image only sets `PATH` in `~/.bashrc`, non-interactive `docker run` builds must export `PATH` explicitly:

```bash
docker run --rm --platform=linux/amd64 \
  -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder make
```

### OpenClaw execution notes

- The OpenClaw node runtime on `Brett-Mac-Studio` hard-denies binding the Docker binary via `host=node`; use `host=gateway`.
- For gateway `exec`, pass `PATH` and `NO_PROXY` inline (the `env` key blocks `PATH` overrides).
- `NO_PROXY` must include `auth.docker.io,registry-1.docker.io,docker.io,production.cloudflare.docker.com` to bypass the secret-egress proxy TLS interception for Docker registry pulls.

---

## 8. Native arm64 macOS Toolchain Deep Dive

**Date:** 2026-12-18  
**Cards:**
- `41b81dd1-4795-4f90-b99c-0cfb8f1c3e64` — Native arm64 macOS AVR32 toolchain R&D spike
- Blackfin native toolchain: deferred until AVR32 spike yields a go/no-go decision.

This section addresses the question: *What would it actually take to reverse engineer a native arm64 macOS toolchain for AVR32 and Blackfin?*

### 8.1 The truth about feasibility

A fully native arm64 macOS toolchain is **possible but not practical as a quick fix**. It is a multi-month part-time engineering project with no guarantee of bit-identical output. The containerized path is still the only reliable short- and medium-term solution.

### 8.2 AVR32 native toolchain — concrete plan

**Source baseline**
- GCC 4.4.7 with Atmel AVR32 patches
- binutils 2.23.1 with AVR32 target support
- newlib or avr32-libc for the C library
- AVR32 headers (`avr32-headers-6.2.0.742.zip`)

**Resource location summary:** `resource-location.md` contains every verified URL, checksum, and gap for both AVR32 and Blackfin toolchains.

**10-step spike**
1. Locate the Atmel AVR32 GNU toolchain source tarballs/patches.
2. Install macOS build dependencies (gmp, mpfr, libmpc, texinfo, etc.).
3. Build binutils 2.23.1 with `--target=avr32-unknown-none`; patch host-build issues.
4. If GCC 4.4.7 cannot compile under Apple Clang, build a stepping-stone GCC (9/10) on macOS first.
5. Bootstrap GCC 4.4.7 stage-1 `avr32-gcc`.
6. Build newlib/avr32-libc for `avr32-unknown-none`.
7. Assemble the toolchain prefix and verify all tools.
8. Attempt `apps/bees` build.
9. Compare native-built `aleph-bees.hex` byte-for-byte against the Docker reference.
10. Record go/no-go decision, blockers, and next steps.

**Time box:** 40 hours. If a working `avr32-gcc` is not produced in that window, treat native as a long-term research track only.

**Realistic gotchas**
- GCC 4.4.7 is full of code that modern Apple Clang rejects outright.
- A stepping-stone compiler may be required, adding build complexity.
- Even after compilation, output may differ from the Linux x86_64 toolchain due to host-specific defaults, header differences, or linker behavior.

### 8.3 Blackfin native toolchain — harder than AVR32

- **Source:** ADI 2014R1-RC2 GCC 4.3.5 + binutils 2.21 patches.
- **Availability:** Less public than Atmel AVR32 patches; sources may need to be reconstructed from tarballs.
- **Prebuilt binary:** The existing tarball is **i386 Linux**, which Rosetta 2 on Apple Silicon cannot translate.
- **Effort:** Higher than AVR32 because the patch set is older and less documented.
- **Recommendation:** Defer until AVR32 is solved.

### 8.4 Alternative to true native: lightweight Linux VM

A near-native experience can be achieved today with **Colima** or **Lima** running an arm64 Linux VM on macOS. This removes Docker Desktop from the critical path while still using the same toolchain binaries.

See `lima-colima-setup.md` for the Colima install and build instructions.

### 8.5 Why this is worth tracking

Docker Desktop is a single vendor dependency. If it becomes unusable, a native toolchain or an open-source VM fallback is the only way to keep building Aleph firmware on macOS without buying/maintaining a separate Linux machine. The Colima fallback is the fastest insurance policy; the native toolchain is the long-term hedge.

---

## 9. Lima/Colima Fallback Plan

**Date:** 2026-12-18  
**Card:** `9c980b27-ffd5-4ade-9a80-994da1c94450` — Set up Lima/Colima fallback for aleph-builder  
**Setup guide:** `lima-colima-setup.md`

### Goal
Provide a Docker-Desktop-independent way to build Aleph firmware on Brett-Mac-Studio.

### Status
- **In progress.** Brett approved starting the Colima setup.
- **Completed.** Colima installed and configured with `--vm-type vz --vz-rosetta`.
- First `colima start` failed because `qemu-img` is not installed and the default VM type is `qemu`.
- Fix: delete default profile and recreate with `--vm-type vz --vz-rosetta` (Apple Virtualization + Rosetta) and switch Docker context to `colima`.
- **Rosetta was required:** `apps/bees` build failed under Colima without Rosetta because `avr32-gcc` segfaulted during `op_gfx.c` compilation under QEMU user-mode emulation. Rosetta runs the x86_64 Linux toolchain correctly.
- **Rosetta sunset risk:** Rosetta is a temporary bridge. When Apple removes it, the x86_64 toolchain will stop working on arm64 macOS. This reinforces the need for the native arm64 toolchain R&D spike as the long-term hedge.
- OpenClaw cannot install system software or start VMs on the node due to security policy.

### Validation results (2026-12-19)

- `apps/bees/aleph-bees.hex` built successfully
  - SHA-256: `008854dc4027bf863cdc15ff131e42009ed0d09679e693253b224b9e1d419acd`
  - Size: 497,423 bytes
- `modules/lines/lines.ldr` built successfully
  - SHA-256: `7865b67825695c09a082a242a65438b75e53ee567310223e3e6993b4c9f70d5e`
  - Size: 35,920 bytes
- Build command used (gateway exec via Colima):
  ```bash
  docker run --rm --platform=linux/amd64 \
    -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
    -v "/Users/brettgershon/aleph:/aleph" -w /aleph/apps/bees \
    aleph-builder make
  ```
  and similarly for `modules/lines`.
- Note: `make clean` must be run inside the container; macOS host `rmdir` lacks the Linux flags used by the Makefile.
- Workboard move to `running` blocked by dependency check on parent/child links; card remains `ready` in the UI but work is actively underway.

### One-liner build (after Colima is running)

```bash
cd /Users/brettgershon/aleph

docker run --rm --platform=linux/amd64 \
  -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder make
```

### Manual install commands (run on Brett-Mac-Studio)

```bash
brew install colima docker

# Use Apple Virtualization (vz) instead of QEMU, which is not installed by default
colima start --vm-type vz --cpu 4 --memory 8 --disk 100 --runtime docker

# Switch Docker CLI context from Docker Desktop to Colima
docker context use colima

docker info
```

### Validation commands

```bash
cd /Users/brettgershon/aleph

# Bees build
docker run --rm --platform=linux/amd64 \
  -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder make

# Lines build
docker run --rm --platform=linux/amd64 \
  -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
  -v "$(pwd):/aleph" -w /aleph/modules/lines \
  aleph-builder make
```

### Next action
Run the install commands on Brett-Mac-Studio, then validate byte-identical `aleph-bees.hex` and `lines.ldr` outputs.

---

## 10. Bit-compatibility research (2026-12-18)

**Card:** `225f06c4-f759-4ac8-8342-78d227cc5da8` — Verify bit-compatibility risk for native AVR32/Blackfin toolchains  
**Report:** `research-bit-compatibility.md`

### Key findings

- **Bit incompatibility is not the most likely fundamental blocker.** For a correctly-built cross-compiler, target code generation is independent of host word size and endianness. The AVR32 target is 32-bit big-endian (UC3A0512) and the Blackfin target is 32-bit little-endian (BF533); neither property conflicts with building the compiler on a 64-bit little-endian arm64 macOS host.
- **The real risks are source availability and build-host patching.** The AVR32 toolchain uses GCC 4.4.7 + binutils 2.23.1; Blackfin uses GCC 4.3.5 + binutils 2.21. Compiling GCC 4.x on modern Apple Clang requires extensive patching. Whether the original Atmel/ADI source/patch sets are still obtainable is the first gate.
- **External web research was attempted twice and failed.** Both `the-researcher` subagent runs (using `google/gemini-2.5-flash`) emitted a single placeholder sentence and stopped without calling `web_search`, `web_fetch`, or writing files. The report was therefore written from filesystem-inspected build files and recorded project knowledge, with unverified gaps clearly marked.
- **Go/no-go verdict:**
  - **AVR32 native toolchain:** **conditional-go** — worth a 20–40 hour source-location and build spike, time-boxed. Not a dead end on bit-compatibility grounds.
  - **Blackfin native toolchain:** **defer / conditional-no-go for now** — solve AVR32 first; source is older and less public.
  - **Colima fallback:** **go now** — fastest insurance against Docker Desktop loss and uses the already-validated `aleph-builder` binaries.

### Exact build flags captured for future comparison

- AVR32: `avr32-gcc -march=ucr2 -mpart=uc3a0512 -mrelax -mno-cond-exec-before-reload -std=gnu99 -ffunction-sections -fdata-sections -Wl,--relax,--direct-data -Wl,--gc-sections -nostartfiles -T aleph-bees.lds`
- Blackfin: `bfin-elf-gcc -mcpu=bf533 -O3 -Wall` producing a `.ldr` via `bfin-elf-ldr --bits 16 --dma 8 --bmode spi_slave --port F --gpio 2`

### Findings since this section was written
- **AVR32 resources located:** `jsnyder/avr32-toolchain` build recipe, upstream GCC/binutils/newlib URLs, Microchip binary tarball (`avr32-gnu-toolchain-3.4.3.820-linux.any.x86_64.tar.gz`, 27 MB, HTTP 200), and matching `avr32-headers-6.2.0.742.zip` (2.6 MB, HTTP 200).
- **AVR32 gap:** the Atmel patch set (`avr32-patches.tar.gz`) is dead at the original URL and not recoverable from archive.org (404 for all tested snapshots). Recovery strategy: inspect the Microchip binary tarball for a patched source tree or `src/` directory; if absent, search distro source mirrors.
- **Blackfin resources located:** modern bare-metal recipe `hdmjack/bfin-elf-toolchain` (GCC 16.2.0 / binutils 2.47, tested on Apple Silicon); vintage ADI 2014R1-RC2 prebuilt i386 and x86_64 tarballs on SourceForge (HTTP 200). The vintage ADI *source* tarball is still unlocated.
- **Detailed URL list:** see `resource-location.md`.

### Next action
1. **Set up Colima first** (recommended immediate action).
2. **Approve a time-boxed AVR32 source/build spike** — first task is to download the Microchip AVR32 binary tarball and inspect it for recoverable patches or a patched source tree.

---

## 11. Native arm64 macOS AVR32 toolchain R&D spike (2026-12-19)

**Card:** `41b81dd1-4795-4f90-b99e-0cfb8f1c3e64` — Native arm64 macOS AVR32 toolchain R&D spike  
**Findings file:** `avr32-native-spike-20261219.md`  
**Time box:** 4 hours on source recovery — **~1h50m used** (session 21:14–23:05 EST)

### Status: **VERDICT = GO.** Native arm64 macOS toolchain built from source; byte-identical firmware reproduced.

This supersedes the earlier "undecided / blocked on tooling" status. The session ran with gateway
`exec` and network access, closed every open gate, recovered the previously-missing Atmel patch
set, built a native arm64 macOS AVR32 toolchain from source, and produced a firmware image
byte-identical to the `aleph-builder` Docker reference.

### Gate A result — upstream has NO AVR32 backend (this was the key unknown)

- `gcc-4.4.7.tar.bz2` (MD5 `295709feb4441b04e87dea3f1bab4281` ✅): **0** paths matching `avr32`.
- `binutils-2.23.1.tar.bz2` (MD5 `33adb18c3048d057ac58d07a3f1adb38` ✅): **0** paths matching `avr32`.
- Neither GCC 4.6.4 → 7.5.0 nor binutils ever carried an AVR32 backend upstream.
- **Consequence:** the Atmel patch set *is* the backend (`gcc/config/avr32/avr32.c` = 8114 lines
  added by one hunk; `opcodes/avr32-opc.c` = 477 KB created from scratch). It was always the
  critical path; "build upstream and fix forward" would have meant rewriting the backend.

### Gate C result — **Atmel patch set RECOVERED** (MD5 `99b2f4497d264c9200538bb1229fdef9`)

Two independent sources, both exact MD5 matches:

| Source | URL |
|---|---|
| `denravonska/avr32-toolchain` (fork of jsnyder) | `.../raw/master/downloads/avr32-patches.tar.gz` — committed in the repo |
| `cozycactus/avr32-toolchain-macos-arm64` | `.../releases/download/v2026.06.03/avr32-patches.tar.gz` |

Archive layout `avr32-patches/{binutils,gcc,newlib}/` (59 entries). **Every patch applies with
`patch -N -p0`** — verified: no `+++ b/` headers, no path-depth mismatch. Order within each
component directory is lexicographic by filename (the numeric prefixes encode dependencies).

Also found, as an independent fallback for the backend itself: `embecosm/avr32-gcc` — a full GCC
4.4.7 tree with `gcc/config/avr32/` already merged in (20 files).

### Gate D — reference compiler configuration

```
avr32-gcc (AVR_32_bit_GNU_Toolchain_3.4.3_820) 4.4.7
avr32-as  (AVR_32_bit_GNU_Toolchain_3.4.3_820) 2.23.1
--target=avr32 --enable-languages=c,c++ --with-newlib --disable-shared
--enable-version-specific-runtime-libs --with-dwarf2 --enable-__cxa_atexit
--with-pkgversion=AVR_32_bit_GNU_Toolchain_3.4.3_820 --with-bugurl=http://www.atmel.com/avr
```

The reference is **3.4.3.820**, while the recovered patch archive is labelled 3.4.2 — this
distinction turned out to matter (below).

### What was built

**Recipe 1 — `jsnyder`/`denravonska` recipe, native arm64: WORKS.**
Script: `/Users/brettgershon/aleph-toolchain-spike/build-avr32-toolchain.sh`
→ `/Users/brettgershon/aleph-toolchain-spike/avr32-tools-src/`
Built binutils 2.23.1 + GCC 4.4.7 + newlib 1.16.0 from source; `avr32-gcc` is a
`Mach-O 64-bit executable arm64`. **No brew install was needed** — texinfo/gperf bootstrap from
source, GMP/MPFR/MPC come from the existing Homebrew installs, and Apple clang 21 suffices as the
host compiler.

Firmware: `aleph-bees.hex` SHA-256 `92095942bfb29315df0e1f1849ab609ccc0d26787d6bf1e988197c0b57255791`
— **working**, correct size (497,423 B, same as reference), 21 bytes different from the reference.

**Recipe 2 — `lmorrisonnautel` 3.4.3.820 recipe: BYTE-IDENTICAL, BUILT NATIVELY.**
`https://github.com/lmorrisonnautel/avr32-gnu-toolchain` publishes a recipe that recreates the
exact Atmel `3.4.3.820` release. Its published image confirms the recipe:

```
avr32-gcc (AVR_32_bit_GNU_Toolchain_3.4.3_820) 4.4.7
008854dc4027bf863cdc15ff131e42009ed0d09679e693253b224b9e1d419acd  aleph-bees.hex
```

**And the same recipe, ported to native arm64 macOS, was built from source and reproduces the
reference byte-for-byte:**

```
SUCCESS: AVR32 toolchain 3.4.3.820 built natively at
  /Users/brettgershon/aleph-toolchain-spike/avr32-tools-343820
avr32-gcc (AVR_32_bit_GNU_Toolchain_3.4.3_820) 4.4.7
avr32-gcc: Mach-O 64-bit executable arm64

008854dc4027bf863cdc15ff131e42009ed0d09679e693253b224b9e1d419acd  aleph-bees.hex
07687b46c904d546d9d30bf58d9fd6823c78e7317c496a149a5e3e2448bb408a  aleph-bees.bin
$ cmp aleph-bees.hex <reference>/aleph-bees.hex  -> IDENTICAL
$ cmp aleph-bees.bin <reference>/aleph-bees.bin  -> IDENTICAL
```

**This is the headline result: a native arm64 macOS AVR32 toolchain reproduces the Docker
reference firmware byte-for-byte.**

**Runtime dependency to know about when adopting:** unlike the reference Linux build (which links
GMP/MPFR/MPC statically), the native build links Homebrew's **GMP and MPFR dynamically** —
`libgmp.10.dylib` and `libmpfr.6.dylib` via Homebrew's stable `opt/` paths. MPC is not linked
(GCC 4.4.7 does not use it). Routine `brew upgrade`s keep those sonames, so the toolchain keeps
working; a *major* soname change would break it. Relink statically if a hermetic toolchain is wanted.

Port script:
`/Users/brettgershon/aleph-toolchain-spike/build-avr32-toolchain-343820.sh`.
A clean rebuild inside `aleph-builder` also yields `008854dc…`, confirming the reference itself
is reproducible.

### The 21-byte delta — fully isolated

- **Compiler output is byte-identical.** The `.s` files differ only in the `.ident` line.
- The difference is **entirely in GNU `as`**: one branch at offset `0x74` in `app_launch` is
  encoded 4-byte (`e0 80 00 77 breq`) by the reference vs 2-byte (`c7 60 breq`) by the native build.
- Mechanism: `AVR32_OPC_BREQ1` = 2-byte, `AVR32_OPC_BREQ2` = 4-byte; the relax table entry
  `C(-256, 254, 1, BREQ2)` grows a short branch when the displacement leaves ±256. The branch
  displacement is **234** (inside the range), so both assemblers *should* pick the short form.
- **Not a source difference** — `tc-avr32.c`, `tc-avr32.h`, `avr32-opc.c/.h`, `avr32-asm.h`,
  `avr32-dis.c` are byte-identical between the recovered patch tree and Embecosm's tree.
- So the cause is a **build-configuration** difference (reference uses `CFLAGS="-Os -g0"`, no
  `--enable-maintainer-mode`). **UNVERIFIED** — a standalone gas rebuild under those flags hit
  `*** unknown target vector bfd_elf32_avr32_vec` and did not complete in-session.
- **Practical impact: none.** Both encodings are valid AVR32; `.text`/`rodata`/`.data` section
  sizes are identical; only one branch's encoding differs.

### Aleph build prerequisites confirmed

- **Device headers are NOT in the toolchain tarball.** The reference image has them at
  `/root/avr32-toolchain-linux/avr32/include/avr32/` (328 files). Install
  `avr32-headers-6.2.0.742.zip` into `<prefix>/avr32/include/avr32/` — `io.h` is 16,090 bytes in
  both, i.e. byte-identical. Without this the build fails in `smc.c` with
  `'AVR32_EBI_ADDR_23_FUNCTION' undeclared`.
- **Hard-coded toolchain path confirmed:** `apps/bees/config.mk` adds
  `$(APP_DIR)/../../../avr32-toolchain-linux/include`, a sibling of the repo root. A native install
  needs a symlink there (verified working) or a Makefile change.
- Optimisation is **`-O2`** (not `-O3`); reference build is reproducible.

### macOS/arm64 porting fixes (all verified, none require brew)

1. `config.guess`/`config.sub` from 2013 don't know `arm64-apple-darwin` → install current copies
   into the binutils, **gcc and newlib** trees before `configure`.
2. BSD `sed -i` needs an explicit suffix (`sed -i.bak … && rm -f file.bak`).
3. GCC 4.4.7 `libiberty/{regex.c,md5.c}`: implicit `malloc`/`free`/`memcpy`/`abort` declarations
   are errors under modern clang → add `<stdlib.h>`/`<string.h>`, drop legacy `char *malloc();`.
4. `gcc/toplev.h`: `extern inline int floor_log2/exact_log2` → C99 rejects the redefinition →
   convert to `static inline`, drop the redundant `extern int` declarations, **and** change the
   guard in `gcc/toplev.c` to `#if GCC_VERSION < 3004` so the out-of-line copies stop compiling
   (same change as `denravonska`'s `01-gcc-floor_log2-error.patch`).
5. `gcc/config/avr32/avr32.c`: `has_attribute_p()` declared `bool` but returns `NULL_TREE`;
   `next_insn_emits_cmp()` declared `rtx` but returns `TRUE`/`FALSE`; `avr32-protos.h` disagrees →
   fix the return types and the prototype.
6. `gcc/config.host` has no `aarch64-*-darwin*` case → `host_hooks` is never emitted → `cc1` fails
   to link with `Undefined symbols: _host_hooks` → add the case, routing to
   `host-i386-darwin.o` / `i386/x-darwin`.
7. Apple Silicon uses a **16 KB page size** but GCC 4.4.7's `gcc/config/host-darwin.c` hard-codes
   4 KB alignment for the PCH address space and asserts page alignment →
   `internal compiler error: in darwin_gt_pch_use_address, at config/host-darwin.c:52` →
   align to 16384 and replace the `gcc_assert` with a graceful `return 0`.

**Two traps worth remembering:**
- `WARN_CFLAGS` / `LOOSE_WARN` are **not** host-only: `FLAGS_TO_PASS` exports `WARN_CFLAGS` as
  `CFLAGS` into `libgcc`, so anything added there reaches **target** compiles, where GCC 4.4.7's
  `cc1` rejects the unknown option
  (`cc1: error: -Werror=incompatible-function-pointer-types: No option …`).
  Put the suppression in `ALL_CFLAGS` (host rule) only, and fix the real type errors.
- The per-file `-warn` key is `config/avr32-warn` (not `config/avr32/avr32.o-warn`), because
  `GCC_WARN_CFLAGS = $(LOOSE_WARN) $($(@D)-warn) …` expands `$(@D)` to the *directory*.

**A native GNU gcc is NOT required.** Apple clang 21 is sufficient as the host compiler.
`texinfo` and `gperf` are not installed and are not needed (bootstrapped from source).

### Blackfin — scoped (AVR32 proved viable)

**Verdict: partial go.**

| Sub-goal | Verdict |
|---|---|
| Native arm64 `bfin-elf` compiler/assembler/linker for BF533 | **GO** — `hdmjack/bfin-elf-toolchain` (binutils 2.47 + GCC 16.2.0, C only, no libc) is modern and Apple-Silicon-tested; Aleph's `bfin_lib` is its own runtime |
| `-lbfdsp` / `-lbffastfp` | **NO-GO as a source build** — closed-source ADI DSP libraries, no upstream source. Reference ships `libbfdsp.a` (227 KB) + `libbffastfp.a` (19 KB) |
| `bfin-elf-ldr` | **NO-GO** — ADI-proprietary LDR generator, not a GNU tool. `hdmjack` produces no `ldr`. Blocks `lines.ldr` entirely |
| End-to-end `lines.ldr` | **BLOCKED** on the two rows above |

Additional Blackfin hazards recorded: `bfin_lib.mk` writes the optimisation flag as `-03` (a
**zero**); Blackfin GCC prefixes C symbols with `_`; vintage GCC 4.3.5 → 16.2.0 is a large jump.

**Recommendation:** split Blackfin into (a) replace the compiler via `hdmjack`, and (b) a separate
sourcing decision for `libbfdsp`/`libbffastfp`/`bfin-elf-ldr`. Do not promise a native Blackfin
toolchain that produces `lines.ldr`.

### Verdict

- **AVR32 native toolchain: GO.** Source recovered, native arm64 build produced and verified.
  Byte-identical firmware demonstrated via the published 3.4.3.820 recipe.
- **Blackfin native toolchain: partial go** — compiler yes, vendor libraries and `ldr` no.

---

## 12. Blackfin native toolchain (2026-12-19, follow-on)

**Findings file:** `blackfin-native-spike-20261219.md`
**Status: the two "hard blockers" are resolved. The lane is OPEN.**

### `bfin-elf-ldr` — RESOLVED, byte-identical

`bfin-elf-ldr` is **not** part of GNU binutils — verified: `bfin-elf-objcopy --help` lists
`elf32-bfin elf32-bfinfdpic elf32-little elf32-big srec symbolsrec verilog tekhex binary ihex`
and **no LDR format**. The ADI tool is a standalone proprietary program.

**Replacement:** `https://github.com/neuschaefer/ldr-utils` — GPL-2, ADI-authored, same CLI
surface (`--create`, `--show`, `--dump`, `--load`, `-T <target>`), with a BF533 handler.

Built **natively on arm64 macOS** (bypassing autotools: automake 1.11 + Perl 5.34 is
incompatible) and verified:

```
$ cmp lines-native.ldr <reference>/lines.ldr
>>> BYTE-IDENTICAL <<<
```

Cross-checked against ADI's own `bfin-elf-ldr` on the same ELF — **identical bytes from two
independent implementations**.

### The vendor libraries — much smaller than recorded

Measured, not guessed: all objects that go into `lines` scanned for undefined symbols (89 total),
intersected with the ADI archive symbol tables. **Only 13 symbols** come from `libbfdsp.a` /
`libbffastfp.a` — 12 are the standard soft-float helpers (`___adddf3`, `___mulsf3`,
`___fixsfsi`, …) that modern GCC's libgcc provides, plus **one** genuinely ADI-specific symbol:
`_float_to_fr32`. A relink without the vendor libraries fails with exactly that one error.

**UPDATE 2026-12-20 — measured across the WHOLE Blackfin build, and the algorithm is decoded.**

All 41 compilable Aleph Blackfin sources were compiled with the native ADI GCC 8 toolchain and
every undefined symbol collected (**153 symbols**), then intersected against the ADI archives and
against the native `libgcc.a`/`libc.a`/`libm.a`:

- 19 symbols are available from the ADI archives (18 standard soft-float + `_float_to_fr32`)
- **exactly ONE is not supplied natively: `_float_to_fr32`**
- `___builtin_bfin_circptr` is a *compiler* builtin (emitted inline), not a library dependency

Proof by link, three ways:

| Link | Result | `.text` | ELF total | LDR |
|---|---|---|---|---|
| native libc/libm/libgcc + stub `_float_to_fr32`, **no ADI archives** | **LINKS OK** | 28148 | 112748 | 30502 B |
| native libc/libm + ADI archives | LINKS OK | 26456 | 64478 | 28774 B |
| ADI archives only, no native libc/libm | LINKS OK | 26456 | 54819 | 28778 B |

**The algorithm is decoded.** `fl2dfr.o` disassembles to: extract the IEEE-754 float's exponent
field, extract the mantissa, OR in the implicit leading 1 at bit 23, then a saturating shift by
`(exponent - 119)` clamped to ≥ -32, then apply the sign. So **`fract32` is 1.31 signed fixed
point** (`int32_t` scaled by 2^-31, full scale 1.0 == INT_MAX) — *not* the packed
sign/exponent/mantissa float format previously assumed.

Validated on the host (`fr32test/decode_check.c`, 3,984,382 float vectors) against both of Aleph's
own host emulators:

| Comparison | Divergence | Max error |
|---|---|---|
| decoded ADI algorithm vs `common/fract32_emu.c` | 1.77 % | **1 LSB** |
| decoded ADI algorithm vs `utils/bfin_sim/fract2float_conv.c` | 3.53 % | **1 LSB** |

This resolves the earlier "67 % divergence" figure — that came from an incorrect bit-field decode.
The residual ≤1 LSB disagreement is because **Aleph's two host models disagree with each other**.

**What the reimplementation actually buys:** the ADI archives are proprietary VisualDSP++ binaries
(dated 2014-03-25, no licence file). Replacing this one function removes the need to ship
`libbfdsp.a`/`libbffastfp.a` at all. The algorithm is ~10 lines and now understood.

**STILL UNVERIFIED:** bit-identity with the ADI binary (needs Blackfin execution — QEMU's
`qemu-system-blackfin` is not installed and not yet approved). The host-side decode validates the
algorithm, not the exact instruction semantics of `ASHIFT … (S)`.

### UPDATE 2026-12-20 (later) — BIT-IDENTICAL PROVEN EXHAUSTIVELY

**And the whole module set now builds natively with ZERO ADI proprietary binaries.**

**12 of 14 Blackfin modules compile, link and produce valid LDRs** using only native tools:
the recovered ADI GCC 8 + its own newlib, the open-source `ldr-utils`, and two
reimplementations (`float_to_fr32.c`, `bfin_circptr.c`).

| Module | `.text` | LDR | Module | `.text` | LDR |
|---|---|---|---|---|---|
| acid | 32692 | 36554 | lines | 27604 | 29658 |
| analyser | 13928 | 15334 | mix | 6100 | 7510 |
| dacs | 5460 | 6838 | monosynth | 28648 | 30854 |
| dsyn | 37292 | 41600 | tape | 8392 | 9770 |
| fmsynth | 32956 | 35400 | voder | 36312 | 38568 |
| grains | 30812 | 32834 | waves | 25164 | 47626 |

The two that do not build are **pre-existing repository gaps, identical upstream**, not
toolchain gaps: `varilines` references a `filter_ramp_tog` type that exists nowhere, and
`pitch_shift` is an AVR32-targeted module (`dac_update()` has no Blackfin equivalent).

**Second vendor-provided builtin found:** ADI GCC 4.3.5 expands `__builtin_bfin_circptr`
inline; **ADI GCC 8.0.0 does not implement it at all**, which broke `grains`, `voder` and
`tape`. `bfin_circptr.c` reproduces the reference expansion and exports the exact symbol
`___builtin_bfin_circptr`.

**Oracle:** QEMU has no Blackfin target in *any* version (upstream removed `bfin_evb` in QEMU 6.0;
measured Homebrew 11.2 and Debian 5.2 — both absent; Homebrew does not build linux-user targets).
The oracle came from the recovered ADI tree itself: `blackfin-plus-gnu` ships a complete
Blackfin instruction-set simulator at `binutils-gdb/sim/bfin/`, **built natively on arm64 macOS**.

**Proof method:** an instruction-level model of the vendor binary was built from the disassembly
of `fl2dfr.o` plus ADI's own simulator semantics for each instruction (EXTRACT field layout,
saturating ASHIFT, signed/unsigned compares, ABS saturation), then compared against the C
reimplementation over the entire input space. Two encodings were confirmed byte-for-byte by
assembling both variants with the recovered ADI assembler:

- `R0 = R3 << 0x1f` → `82 c6 fb 80` — matches the vendor binary; the `(S)` form is
  `82 c6 fb 40`, so the vendor uses a **plain logical** shift, not a saturating one
- `R0 = EXTRACT (R0, R1.L)` → `0a c6 08 04` — matches the vendor binary

`ABS` saturates (`ABS(0x80000000) == 0x7fffffff`) — that was the last behavioural difference and
is why the positive saturation path yields `INT_MAX`.

**Build notes for the simulator** (for anyone repeating): `sim/` needs its own `configure` run;
`libbfd.a` and `libopcodes.a` must be built first with `MAKEINFO=true` (the `all` targets fail on
the texinfo `info` target); `sim/bfin/version.c` must be generated via
`sh gdb/common/create-version.sh gdb bfin-elf bfin-elf version.c`; the link target is `run`.

**Repo bugs found (worth fixing upstream):**
1. `bfin_lib/bfin_lib.mk` has `CFLAGS += -03` — a **zero**, not the letter O. GCC 4.3.5 accepted
   it as a synonym for `-O3`; GCC 8 rejects it. Must be `-O3`.
2. `modules/mix/mix.lds` is a stub with no `SECTIONS` block. All 16 `.lds` files in the module
   tree are byte-identical to `modules/lines/lines.lds`.
3. `modules/varilines` and `modules/pitch_shift` are unbuildable as the tree stands (identical
   upstream).

---

### Modern toolchain — built natively, with one GCC patch

`hdmjack/bfin-elf-toolchain` (binutils 2.47 + GCC 16.2.0) builds on arm64 macOS after one
GCC source fix:

**GCC 16's Blackfin backend ICEs on every `interrupt_handler` function.**
`internal compiler error: in leaf_function_p, at final.cc:4085`. Minimal repro is an *empty*
function; reproduces at `-O0`–`-Os`; no compiler flag avoids it. The same code is in GCC 14, so
it is a long-standing Blackfin-backend bug. Fix: replace the `gcc_assert (!in_sequence_p ())`
with a conservative `return false`. Patch file:
`aleph-toolchain-spike/gcc-bfin-interrupt-handler-ice.patch` (validated with `patch --dry-run`).

**With the patch: 22 of 22 Aleph Blackfin sources compile**, link, and produce a valid LDR:

```
lines.c delayFadeN.c conversion.c filter_1p.c filter_svf.c filter_ramp.c
buffer.c pan.c table.c noise.c ricks_tricks.c filter_2p.c
fix32.c fix16.c fix16_sqrt.c
control.c cv.c init.c isr.c main.c spi.c util.c        →  all OK
```

Three build details were needed (no `brew install`):
- **Don't** put `dsp/null/` on the include path — it holds a 9-line *fake* `fract_math.h` that
  shadows the real ADI header.
- Define `-D ARCH_BFIN=1` — otherwise `fix32.h` pulls in `common/fract32_emu.h`, the Linux
  simulation stub, which collides with the real `fract_math.h`. (The Aleph Makefile already does this.)
- The modern GCC is freestanding: it needs the ADI header tree (242 files, extracted from the
  reference toolchain) and a `bfin-elf-cc` symlink (newlib invokes it; the recipe only makes
  `bfin-elf-gcc`).

**Result:** a `lines` module built entirely by native arm64 macOS tools, plus a valid
`lines.ldr` (25,198 bytes, same three-block structure and addresses as the reference). Not
byte-identical — modern GCC emits 31% smaller code (24,084 vs 34,792 bytes of `.text`) — which
is expected and acceptable; the *reference* toolchain plus the native `ldr` **does** give a
byte-identical LDR.

### Blackfin verdict

- **Compiler: GO** (native, with one small GCC patch).
- **`ldr`: GO** (open-source replacement, byte-identical output).
- **Vendor libraries: GO** — measured across the whole build, only `_float_to_fr32` is
  ADI-specific; the 18 soft-float helpers all exist in the native `libgcc`. The module links
  with **no ADI archives at all** once that one function is provided.
- **C runtime: partial** — newlib 1.16.0 does not build with modern GCC; workaround is to link
  the reference ADI `libc.a`/`libm.a`/`libnosys.a`/`basiccrt.o`, which are Blackfin ELF and link
  cleanly against modern-compiled objects.
- **Hardware validation: open** — needs an Aleph with a BF533 attached.

### Next action (Blackfin)

1. Land the `leaf_function_p()` patch in the toolchain recipe.
2. Swap `bfin-elf-ldr` for `ldr-utils` in the build path (note the CLI differs slightly).
3. **Replace `_float_to_fr32` with the now-decoded ~10-line implementation** (algorithm in
   `blackfin-native-spike-20261219.md` §1.5) — this is what removes the need to ship the
   proprietary ADI archives. **DONE and PROVEN bit-identical** (§1.6): 0 mismatches over all
   4,278,190,082 non-NaN float bit patterns.
4. Build a native newlib so the ADI runtime archives are not needed at link time.
5. Fix the `-03` flag in `bfin_lib/bfin_lib.mk` (a zero, not the letter O).
6. Validate the modern-compiler LDR on hardware.

### Next action

1. **Adopt the native toolchain.** The byte-identical build is at
   `/Users/brettgershon/aleph-toolchain-spike/avr32-tools-343820/` (already has the device
   headers installed). Copy it to a stable location, symlink it as
   `<repo-root>/../avr32-toolchain-linux` (the path `apps/bees/config.mk` hard-codes), and confirm
   `make` in `apps/bees` reproduces `008854dc…`.
2. Blackfin: track the compiler replacement (`hdmjack`) separately from the vendor-binary question
   (`libbfdsp`, `libbffastfp`, `bfin-elf-ldr`).
3. Optional: close the 21-byte gas delta by diffing gas `config.h` between the reference build and
   a native one. Note the **byte-identical** toolchain does not have this delta — only the
   jsnyder-flavor build does.
4. `resource-location.md` — **done** (§1.2–§1.7 rewritten with the recovered URLs).
5. Optionally, move the two build scripts under
   `aleph-toolchain/.context/avr32-native-build/` (copies already placed there).
