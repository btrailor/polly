# Aleph Bees — Agent Context

## Collaborators
- **infra-eng** — Docker-based AVR32 firmware builds, flashing, hardware test loop.
- **backend-arch** — BEES scene format, operator/DSP changes between 0.7.1 and 0.8.x.
- **devops-engineer** — build reproducibility and artifact tracking.
- **performance-tester** — runtime validation on hardware.

## Responsibilities
- `infra-eng` owns the firmware build toolchain and flash procedure.
- `backend-arch` owns v0.7.1 → v0.8.x scene compatibility.
- `devops-engineer` owns Docker image and CI matrix.
- `performance-tester` owns end-to-end hardware validation.

## Communication Rules
- Prefer `.context/STATE.md` for current status and next actions.
- Prefer `.context/MEMORY.md` for durable decisions and porting notes.
- Do not edit `PROJECT_STATE.md` directly; it is a legacy redirect.
