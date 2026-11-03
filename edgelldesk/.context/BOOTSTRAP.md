# EdgeLLM

## Purpose
Local / edge LLM performance research lab.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/edgelldesk/`
- Hardware: Mac Studio M4 Max, 64 GB unified memory
- Optimal backend: MLX (native Metal 3)
- Next experiment: EXP-001 quantization comparison (see `EXP-001-plan.md`)

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after each research or experiment session.
- Keep `.context/MEMORY.md` focused on experiment design and hardware constraints.

## Open Questions
- Which model(s) and quantization configs should EXP-001 compare first?
- Should the harness be a shell script, Python notebook, or both?
- How do we normalize quality metrics across backends?
