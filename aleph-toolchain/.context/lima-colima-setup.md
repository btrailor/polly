# Lima/Colima Fallback Setup for aleph-builder

**Date:** 2026-12-18  
**Project:** aleph-toolchain  
**Card:** `9c980b27-ffd5-4ade-9a80-994da1c94450` — Set up Lima/Colima fallback for aleph-builder

## Why this matters

Docker Desktop is increasingly restricting old images and base OS layers. The rebuilt `aleph-builder:latest` works today, but a future Docker Desktop update or licensing change could break the workflow. Lima and Colima provide lightweight, open-source alternatives that run a Linux VM on Apple Silicon without depending on Docker Inc.

## Recommended tool: Colima

**Colima** is the simplest choice for this use case. It is a thin wrapper around Lima that provisions a Linux VM with containerd (or Docker) pre-configured. It uses the same `docker` CLI you already use, so existing build commands need minimal changes.

### Pros
- Drop-in replacement for Docker Desktop on macOS.
- Supports both `containerd` and `docker` runtimes.
- Native Apple Silicon VM performance.
- Open source, CLI-driven, no Docker Hub account required.

### Cons
- Still a VM, not a fully native toolchain.
- Needs a one-time `colima start` before builds.

## Installation

Run on Brett-Mac-Studio:

```bash
# Install Colima and Docker CLI via Homebrew
brew install colima docker

# Start Colima with Docker runtime, 4 CPU, 8 GB RAM, 100 GB disk
# --vm-type vz uses Apple Virtualization instead of QEMU (preferred on Apple Silicon).
# --vz-rosetta is REQUIRED for the x86_64 Linux AVR32/Blackfin toolchains in
# aleph-builder; QEMU user-mode emulation crashes avr32-gcc during the build.
# If you need QEMU instead, run: brew install qemu
# then omit --vm-type vz and --vz-rosetta (but the toolchain may segfault).
colima start --vm-type vz --vz-rosetta --cpu 4 --memory 8 --disk 100 --runtime docker

# Switch Docker CLI from Docker Desktop to Colima
docker context use colima

# Verify Docker CLI talks to Colima's VM
docker info
```

## Build Aleph firmware with Colima

Once Colima is running and `docker context use colima` has been executed, the build command is nearly identical to Docker Desktop:

```bash
cd /Users/brettgershon/aleph

docker run --rm --platform=linux/amd64 \
  -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder make
```

The `--platform=linux/amd64` flag still applies because the image contains x86_64/i386 toolchains. Colima's VM is arm64 Linux, but it runs amd64 containers via QEMU user-mode emulation, just like Docker Desktop with Rosetta.

## Optional: build an arm64-native aleph-builder inside Colima

If you want to avoid x86_64 emulation inside the VM, you can rebuild the Dockerfile on an `arm64` Ubuntu base inside Colima. The current toolchains are still x86_64/i386 Linux binaries, so this only avoids the VM-level Rosetta/QEMU overhead for the base OS; the toolchain itself still runs under emulation.

```bash
cd /Users/brettgershon/.openclaw/workspace/projects/aleph-toolchain/.context
docker build --platform=linux/arm64 -f aleph-builder.Dockerfile.reconstructed -t aleph-builder:arm64 .
```

Note: the AVR32 and Blackfin toolchains will still be x86_64/i386 binaries, so this does not remove emulation entirely. A fully native arm64 toolchain is a separate, much larger project.

## Automating Colima startup

If you want Colima to start automatically, add a launchd user agent or a shell alias:

```bash
# Alias to ensure Colima is running before a build
alias aleph-build='colima status 2>/dev/null | grep -q "Running" || colima start; \
  docker run --rm --platform=linux/amd64 \
    -e PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin \
    -v "$(pwd):/aleph" -w /aleph/apps/bees \
    aleph-builder make'
```

## Validation checklist

- [x] `colima start --vm-type vz --vz-rosetta` succeeds.
- [x] `docker info` shows the Colima context.
- [x] `docker images` lists `aleph-builder` after rebuilding inside Colima.
- [x] `apps/bees/aleph-bees.hex` is produced (SHA-256 `008854dc4027bf863cdc15ff131e42009ed0d09679e693253b224b9e1d419acd`, 497,423 bytes).
- [x] `modules/lines/lines.ldr` is produced (SHA-256 `7865b67825695c09a082a242a65438b75e53ee567310223e3e6993b4c9f70d5e`, 35,920 bytes).

### Notes

- `make clean` must be run inside the container (`docker run ... make clean`); macOS host `rmdir` lacks the Linux flags used by the Makefile.
- Docker Desktop’s credential helper must be removed from `~/.docker/config.json` when switching to Colima.
- Rosetta is a temporary dependency; when Apple removes it, the x86_64 toolchain will stop working on arm64 macOS.

## OpenClaw notes

The OpenClaw execution environment cannot directly install system software or start VMs on `Brett-Mac-Studio` due to node security policy. Run the commands above in a local terminal on the Mac Studio. Once Colima is running, OpenClaw can invoke `docker` builds via `host=gateway` if the gateway also has the Docker CLI configured to talk to Colima.
