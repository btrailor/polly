# Design Engine — Agent Context

## Collaborators
- **design-engine** — generative layout algorithms, SVG composition, sensibility vocabulary.
- **backend-arch** — engine architecture and data models.
- **performance-tester** — batch validation and visual regression.
- **infra-eng** — CLI tooling and asset pipeline.

## Responsibilities
- `design-engine` owns the decision-tree vocabulary and per-family sensibilities.
- `backend-arch` owns the engine architecture and composition data flow.
- `performance-tester` owns automated validation of generated outputs.
- `infra-eng` owns the command-line runner and CI integration.

## Communication Rules
- Prefer `.context/STATE.md` for current status and next actions.
- Prefer `.context/MEMORY.md` for durable design vocabulary and constraints.
- Do not edit `PROJECT_STATE.md` directly; it is a legacy redirect.
