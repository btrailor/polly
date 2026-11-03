# edgelldesk

Local / edge LLM performance research lab on Apple Silicon.

## What this project is

- A systematic effort to improve local LLM capability and speed on consumer hardware.
- Targets a Mac Studio M4 Max (64GB unified memory) using MLX as the native Metal backend.
- Current phase: infrastructure/research complete; EXP-001 (MLX quantization comparison) is queued.

## Key documents

- `.context/STATE.md` — active status, next steps, blockers.
- `.context/AGENTS.md` — collaborators and responsibilities.
- `.context/MEMORY.md` — decisions and constraints.
- `EXP-001-plan.md` — plan for the first experiment.

## Next action

Run EXP-001: compare quantization methods across llama.cpp Metal, MLX, and exo on the same model.
