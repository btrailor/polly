# EdgeLLM — Agent Context

## Collaborators
- **the-researcher** — literature scans, arXiv monitoring, state-of-the-art tracking.
- **Experiment discipline** — see `EXPERIMENTAL_DISCIPLINE.md` for the experiment protocol (hypothesis → run → review). No single persona owns this; it is a project-level discipline.
- **infra-eng** — environment setup, harness scripts, and Metal/MLX tooling.
- **performance-tester** — measurement rigor and regression detection.
- **Brett** — hardware owner and final decisions.

## Responsibilities
- `the-researcher` owns the research backlog and SOTA comparisons.
- Experiment execution follows `EXPERIMENTAL_DISCIPLINE.md` (hypothesis → pre-registration → run → post-mortem). Any agent working on the project may execute an experiment under that discipline.
- `infra-eng` owns the local-LLM tooling environment and harness.
- `performance-tester` owns metrics, reproducibility, and reporting.
- `Brett` owns hardware access and go/no-go decisions.

## Communication Rules
- Prefer `.context/STATE.md` for current status and next actions.
- Prefer `.context/MEMORY.md` for durable decisions and experiment design.
- Do not edit `PROJECT_STATE.md` directly; it is a legacy redirect.
