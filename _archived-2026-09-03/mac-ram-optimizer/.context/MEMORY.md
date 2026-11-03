# Mac RAM Optimizer — Memory

## Decisions
- **Default mode = desktop mode** when uncertain. When the system cannot confidently detect "AI mode", it must free resources and act like desktop mode is active.
- **One-command rollback**: `mac-ram-optimizer --rollback` must restore desktop baseline, gracefully release Ollama models, and log the action.
- **Emergency fallback**: `ollama stop --all` + unload LaunchAgent + restore memory tunables.
- **Hard safety boundaries** (non-negotiable):
  - Never kill an app with unsaved changes.
  - Never evict Ollama models serving active requests.
  - Never disable swap entirely.
  - Never modify kernel/NVRAM parameters that cannot be rolled back in one command.
  - Never terminate the OpenClaw agent / orchestrator process.
  - Never execute an optimization action without a structured log entry.
- **Pre-conditions before automation runs**: supported macOS version; Ollama API reachable; >20 GB disk free; memory-pressure baseline captured; default mode set to desktop; rollback command tested; observability sink active; no unsaved-change sentinel triggered.
- **Observability events**: `mode_transition`, `model_warm`, `model_unload`, `unsaved_changes_detected`, `active_ollama_request_block`, `memory_pressure_critical`, `swap_disabled_refused`, `rollback_executed`, `emergency_stop_invoked`.

## Constraints
- macOS Apple Silicon memory model uses unified memory; swap lives on SSD.
- `memory_pressure`, `vm_stat`, and `ps` are the primary observability tools.
- Modifying OpenClaw or Ollama runtime settings requires restart and may invalidate loaded models.

## Reusable Patterns
*Capture patterns here as they are validated.*

## Tooling & Environment
- Host: Brett-Mac-Studio (Apple Silicon)
- Target runtime: Ollama / OpenClaw local AI workloads
- Observation tools: `vm_stat`, `memory_pressure`, `ps`, `top`, `log`, `launchctl`

## Notes
- Project scaffolded 2026-07-16.
- See `.context/STATE.md` for active status.
