# Aleph Bees — Bootstrapping Context

## Purpose
Bootstrapping context for Aleph Bees CDC grid firmware work.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/aleph/`
- Source repo: `~/aleph-repo`
- Active branch: `cdc-grid-on-0.8.1`
- Docker build command:
  ```bash
  cd ~/aleph-repo
  docker run --rm --platform=linux/amd64 -v "$(pwd):/aleph" -w /aleph/apps/bees \
    aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"
  ```

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after each build/flash/test session.
- Keep `.context/MEMORY.md` focused on CDC porting decisions and 0.8.x API differences.

## Open Questions
- Does `cdc-grid-on-0.8.1` need a rebase onto the latest `dev` before final flash?
- Which v0.8 scene should be the smoke test?
