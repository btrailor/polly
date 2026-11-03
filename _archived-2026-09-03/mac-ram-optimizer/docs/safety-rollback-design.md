# Safety & Rollback Design — mac-ram-optimizer

**Version:** 0.1  
**Date:** 2026-07-16  
**Status:** Draft — pending approval gate  
**Owner:** systems-thinker / infra-eng  
**Reference:** [Research brief](../../../../research/mac-studio-ram-optimization-brief.md) | [STATE.md](../../.context/STATE.md) | [MEMORY.md](../../.context/MEMORY.md)

---

## 1. Hard Safety Boundaries

The system must **NEVER** perform the following actions, regardless of mode, confidence, or performance pressure.

| # | Boundary | Rationale | Enforcement |
|---|----------|-----------|-------------|
| 1.1 | **Never kill an app with unsaved changes.** | Data loss is unacceptable. | Detect modified-but-unsaved documents via macOS accessibility/scripting APIs where available; alarm and prefer non-destructive actions. Do not rely solely on this signal as a hard gate until it has been validated across the target apps. |
| 1.2 | **Never evict Ollama models serving active requests.** | Active inference must complete to avoid corrupt/unexpected output or user-visible failure. | Gate unload on Ollama `/api/ps` active models + pending request count; hold until idle for ≥ configured grace period. |
| 1.3 | **Never disable swap entirely.** | Zero swap can freeze the system under memory pressure. | Only adjust dynamic_pager thresholds or compression; swap files must remain enabled. |
| 1.4 | **Never modify kernel or NVRAM parameters that cannot be rolled back in one command.** | Bricked-boot risk. | Allow only userspace/macOS-supported tunables; keep a rollback manifest. |
| 1.5 | **Never terminate the OpenClaw agent / orchestrator process.** | Self-termination breaks the safety net. | Exclude OpenClaw PID and ancestor process tree from termination candidates. |
| 1.6 | **Never operate without a logged, user-auditable action plan.** | Forensics and trust. | Every optimization/rollback writes a structured log entry before executing. |

---

## 1.5 Target Automation Stack

The safety design assumes the automation stack recommended by the research brief. Deviations from this stack require an explicit architectural decision and a corresponding update to this section.

| Layer | Tool | Role in safety/rollback |
|-------|------|-------------------------|
| Real-time event engine | **Hammerspoon** (`~/.hammerspoon/init.lua`) | Watches frontmost app, idle time, screen lock/wake, and hotkeys; calls the shell helper to switch modes. |
| User-facing manual trigger | **Shortcuts + Focus Modes** | Provides the authoritative user toggle (e.g., Focus Mode "Deep Work" = AI mode, "Personal" = desktop mode) and runs the shared shell helper. |
| Centralized logic | **Shell helper** (`~/.openclaw/bin/unload-ai.sh` / `ollama-mode.sh`) | Single place for Ollama actions (e.g., `ollama stop <model>`, set env defaults) so Hammerspoon and Shortcuts behave identically. |
| Feedback / override | **SketchyBar** widget | Shows current mode, memory pressure, and loaded Ollama model(s); provides one-click manual override. |

This stack matches the brief’s phased approach: **Shortcuts + Focus Modes first (Phase 1 manual MVP)**, then Hammerspoon heuristics (Phase 2). The approval gate below reflects that ordering.

## 2. Pre-Conditions for Any Automation

Before `mac-ram-optimizer` runs **any** automated optimization, all of the following must be true.

1. **macOS version supported** — documented and tested (e.g., macOS 14+ on Apple Silicon).
2. **Ollama detected, version captured, and backend documented** — API reachable (`http://localhost:11434/api/tags`); `ollama --version` recorded; on Apple Silicon Ollama 0.19+ note MLX availability (`OLLAMA_USE_MLX=1`); validate `/api/ps` output format and active-request semantics on this exact version before gating automation on them.
3. **Admin/sudo access verified** for tunables that require it, but automation must run least-privilege by default.
4. **Safety/rollback manifest exists** and has been validated against current OS state.
5. **Disk free > 20 GB** (so swap can expand safely and log files do not fill the drive).
6. **Memory pressure baseline captured** (`memory_pressure -Q` or `vm_stat` snapshot).
7. **User preference persisted**:
   - Default mode = **desktop mode** when ambiguous.
   - Require explicit opt-in to enable AI-mode automation.
8. **At least one rollback command has been tested successfully** on this machine.
9. **Observability sink active** — logs being written to a durable location.
10. **No active unsaved-change sentinel** from 1.1 is triggered.

---

## 3. Safe States and Transitions

### 3.1 State Machine

```
DESKTOP (default)  <───►  AI_OPTIMIZED
    ▲                        │
    └────────────────────────┘
         (rollback / emergency stop)
```

- **DESKTOP mode** = free resources, normal at-home desktop use, conservative memory profile.
- **AI_OPTIMIZED mode** = retain Ollama models, reduce background memory contention, tuned swap/compression, but still safe.
- **Transition allowed only when pre-conditions are met.**

### 3.2 Transition Rules

| Transition | Conditions | Actions |
|------------|------------|---------|
| `DESKTOP → AI_OPTIMIZED` | User opt-in; no unsaved changes; Ollama idle or explicitly warmed; disk free > 20 GB. | Capture baseline; warm target models; compress/trim non-essential pages; record manifest. |
| `AI_OPTIMIZED → DESKTOP` | User switch or idle timeout; no active Ollama requests; OR emergency stop invoked. | Unload Ollama models gracefully; re-apply conservative Ollama defaults (`OLLAMA_KEEP_ALIVE=5m`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`); release cached pages; restore swap defaults; notify user. |
| `AI_OPTIMIZED → DESKTOP (forced)` | Emergency stop, memory pressure critical, or unsaved-changes detected. | Immediate conservative actions: stop new model loads, release background apps, restore swap defaults, do NOT evict active inference. |

### 3.3 Default Behavior

- **Bias toward DESKTOP mode.**
- When uncertain, release resources rather than retain them.
- A false positive desktop detection must result in a safe desktop state, not a clinging AI state.

---

## 4. Rollback Commands / Emergency Stop Procedure

### 4.1 One-Command Emergency Stop

```bash
# mac-ram-optimizer emergency rollback
mac-ram-optimizer --rollback
```

This command must:

1. Set mode to **DESKTOP**.
2. Stop any in-progress optimization actions.
3. Restore swap / memory tunables to pre-optimization values.
4. Instruct Ollama to release all loaded models (gracefully, no active-request eviction).
5. Flush compressed memory and purge cleanable caches (optional, safe operations only).
6. Write a rollback log entry with timestamp and reason.
7. Send a user notification: "mac-ram-optimizer rolled back to desktop mode."

### 4.2 Manual Fallback Commands

If the tool is non-responsive, the following manual steps are the documented fallback. These commands align with the research brief’s recommended unload semantics and conservative Ollama defaults.

```bash
# 1. Stop the optimizer daemon / LaunchAgent
launchctl unload ~/Library/LaunchAgents/com.openclaw.mac-ram-optimizer.plist 2>/dev/null || true

# 2. Gracefully stop any loaded Ollama model(s) — one at a time, never mid-inference.
#    This matches the brief's `unload-ai.sh` helper pattern.
ollama ps | tail -n +2 | awk '{print $1}' | while read -r m; do
  [ -n "$m" ] && ollama stop "$m"
done

# 3. Re-apply conservative Ollama defaults for desktop mode.
#    The brief recommends: OLLAMA_KEEP_ALIVE=5m, OLLAMA_MAX_LOADED_MODELS=1,
#    OLLAMA_NUM_PARALLEL=1. On Apple Silicon Ollama 0.19+, also consider OLLAMA_USE_MLX=1.
#    How you apply them depends on how Ollama is launched:
#    - launchd service: edit the plist env entries, then reload the service.
#    - shell launch: export in ~/.zshenv or the wrapper script used by OpenClaw.
#    Note: macOS has no equivalent of Linux cgroups or effective `ulimit` memory
#    caps, so model unloading and these conservative defaults are the enforcement.

# 4. Report status
mac-ram-optimizer --status
```

### 4.3 Rollback Manifest

Every AI-mode session writes a JSON manifest:

```json
{
  "session_id": "...",
  "started_at": "2026-07-16T10:30:00-04:00",
  "baseline": {
    "swap_mode": "default",
    "memory_pressure": "normal",
    "ollama_models_loaded": []
  },
  "actions_taken": [],
  "rollback_commands": [
    "sysctl -w vm.foo=bar",
    "mac-ram-optimizer --release-models"
  ],
  "expected_desktop_state_checksum": "sha256:..."
}
```

---

## 5. Approval Gate Checklist

Before `mac-ram-optimizer` automation is enabled, the following must be signed off.

- [ ] **Phase 1 manual mode-switch MVP operational** — Focus Mode + Shortcuts toggles, shared shell helper (`~/.openclaw/bin/unload-ai.sh`), and SketchyBar widget tested before any Hammerspoon automation is enabled.
- [ ] Hard safety boundaries coded and unit-tested (at minimum: 1.1–1.6).
- [ ] Pre-conditions detector returns green on the target Mac Studio.
- [ ] State machine reviewed by `the-strategist` and `infra-eng`.
- [ ] `--rollback` command tested end-to-end at least 5 times, including under load.
- [ ] Unsaved-changes detection validated across key apps (Safari, Mail, Notes, Xcode, Cursor, etc.).
- [ ] Ollama active-request eviction guard tested with concurrent inference.
- [ ] Swap never disabled — verified via `vm_stat` and `dynamic_pager` logs.
- [ ] Observability dashboard/alarm wiring reviewed by `data-analyst`.
- [ ] User documentation and notification UX approved.
- [ ] Brett Gershon final sign-off.

---

## 6. Observable Signals and Alarms

### 6.1 Logged Events (structured JSON)

| Event | Severity | What we capture |
|-------|----------|-----------------|
| `mode_transition` | INFO | from → to, reason, pre-condition checks |
| `model_warm` | INFO | model name, size, duration |
| `model_unload` | INFO | model name, reason, success/failure |
| `unsaved_changes_detected` | WARN | app list, action withheld |
| `active_ollama_request_block` | WARN | model, wait duration |
| `memory_pressure_critical` | ERROR | vm_stat snapshot, action taken |
| `swap_disabled_refused` | ERROR | attempted command, refusal reason |
| `rollback_executed` | ERROR | trigger, manifest id, outcome |
| `emergency_stop_invoked` | CRITICAL | user/system trigger, final state |

### 6.2 Alarms

| Alarm | Trigger | Response |
|-------|---------|----------|
| `memory_pressure > critical` for > 30 s | System paging heavily | Auto-rollback to desktop mode, notify user |
| `ollama_active_requests > 0` during intended unload | Inference in progress | Hold unload, alarm escalates after timeout |
| `unsaved_changes_detected` | User has unsaved work | Block termination actions, notify user |
| `rollback_failed` | `--rollback` did not restore baseline | Escalate to manual fallback, show instructions |
| `swap_total < baseline_swap_total` | Swap appears disabled | Refuse action, alarm, auto-rollback if needed |
| `optimizer_process_crashed` | Daemon died unexpectedly | Supervisor attempts safe default transition, log crash |

---

## 7. Edge Cases and Mitigations

| Edge Case | Risk | Mitigation |
|-----------|------|------------|
| **Mid-inference unload** | Corrupt/abort user request | Gate unload on Ollama `/api/ps` + request queue; wait with timeout; if timeout expires, keep model loaded and alarm. |
| **False positive desktop detection** | Models unloaded unnecessarily | Conservative default is acceptable; add hysteresis and confidence threshold; require sustained desktop signals before transition. |
| **Swap saturation** | System thrashes | Never disable swap; if swap usage climbs above safe threshold, trigger rollback and page compression; alert user. |
| **Crash recovery** | System left in AI-optimized state while user needs desktop | Startup sentinel: on boot, compare current state to manifest; if mismatch, auto-rollback to last known desktop baseline. |
| **Ollama API unreachable** | Cannot confirm active requests | Refuse AI→DESKTOP model unloading; default to desktop by not loading new models and releasing background apps only. |
| **App with unsaved changes needs memory** | Conflict between optimization and data safety | Safety boundary wins: skip termination; use memory compression and swap; notify user. |
| **Multiple users / fast user switching** | Optimizer acts on wrong session context | Detect console user; pause automation when user changes; resume only after re-validation. |
| **Background OS update / reboot** | Manifest stale | On boot, run reconciliation; treat unknown state as desktop default. |
| **Disk nearly full** | Logs/swap fail | Pre-condition 5; if free space drops below threshold during run, alarm and rollback. |
| **Privilege escalation bug** | Malicious/unintended system changes | Least-privilege operations; sudo required only for specific tunables; audit every privileged command. |

---

## 8. Open Questions / Next Steps

1. Confirm exact macOS tunables available on the target Mac Studio (e.g., `vm.compressor_mode`, `dynamic_pager` flags).
2. Validate Ollama `/api/ps` and request-queue semantics with the installed version.
3. Choose log/observability sink (local file + optional OpenClaw event stream).
4. Build unit tests for each hard boundary.
5. Schedule approval-gate review with Brett.

---

*This document is a living design. Changes to safety boundaries require approval-gate re-sign-off.*
