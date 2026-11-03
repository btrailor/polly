# EdgeLLM — Memory

## Decisions
- Primary target hardware: Mac Studio M4 Max, 64 GB unified memory.
- Project is a "Performance Lab," not a new engine.
- Focus on measurement, selection, and config optimization.
- MLX is the optimal backend for this Apple Silicon hardware.
- EXP-001 queued for quantization comparison.

## Constraints
- LLM RAM budget ~48–56 GB.
- Backends to evaluate: llama.cpp Metal, MLX, exo.
- Must balance speed, context length, and quality equally.

## Reusable Patterns
- Research → experiment design → execution → metrics → decision log.
- Compare same model + quant across backends to isolate backend differences.

## Tooling & Environment
- Workspace root: `~/.openclaw/workspace/projects/edgelldesk/`
- Hardware: Mac Studio M4 Max, 64 GB
- Primary backend: MLX
- Experiment plan: `EXP-001-plan.md`

## Notes
- Feasibility, SOTA research, infrastructure design, and hardware inventory all completed 2026-05-31.
- EXP-001 has not yet run; next session should execute it.
