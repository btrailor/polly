# Safety/Rollback Design Validation Report

**Project:** mac-ram-optimizer  
**Design reviewed:** `docs/safety-rollback-design.md` (v0.1, 2026-07-16)  
**Brief reviewed:** `~/.openclaw/workspace/research/mac-studio-ram-optimization-brief.md`  
**Date:** 2026-07-16  
**Reviewer:** the-researcher  
**Result:** Broadly sound, with concrete gaps and two invalid commands in the manual fallback. Minor edits applied; no full rewrite required.

---

## 1. Alignment — what the design correctly reflects

| Brief point | Design reflection | Verdict |
|-------------|-------------------|---------|
| Default to desktop mode when uncertain. | §3.3 explicitly biases toward DESKTOP; MEMORY.md also records this decision. | ✅ Aligned |
| Never force-kill Ollama mid-inference; unload between requests. | §1.2 and §7 gate unload on active Ollama requests and prefer waiting over eviction. | ✅ Aligned |
| macOS lacks per-process memory caps; do not rely on `ulimit`/cgroups. | Design never proposes `ulimit`, cgroups, or hard per-process RAM caps. | ✅ Aligned |
| Use graceful model unload rather than kill. | §4.1 rollback instructs Ollama to release models gracefully. | ✅ Aligned |
| One-command rollback. | §4.1 defines `mac-ram-optimizer --rollback`. | ✅ Aligned |
| Observability: log mode transitions, model warm/unload, memory pressure, rollback. | §6.1 event list covers these categories. | ✅ Aligned |
| Avoid disabling swap entirely. | §1.3 hard boundary and §6.2 alarm for swap reduction. | ✅ Aligned |

---

## 2. Gaps — what the design misses or contradicts

### 2.1 Automation stack
**Gap:** The brief explicitly recommends a concrete stack — **Hammerspoon** for real-time events, **Shortcuts + Focus Modes** for manual override, a shared **shell helper** (`ollama-mode.sh`), and **SketchyBar** for feedback. The design describes a generic `mac-ram-optimizer` daemon and never references this stack. A reader cannot tell whether the project intends to follow the brief’s recommendation or deviate from it.

**Impact:** Increases implementation risk; the approval gate checklist may be validating the wrong architecture.

### 2.2 Ollama unload semantics
**Contradiction:** The brief emphasizes `ollama stop <model>` or API `keep_alive: 0` as the operational unload mechanism and warns against mid-inference termination. The design’s manual fallback (§4.2) uses `ollama stop --all`, which the brief does not mention and which may not exist or may behave differently on the installed Ollama version. The brief also provides a specific shell loop (`unload-ai.sh`) for this purpose.

**Impact:** A documented fallback may fail silently or behave unexpectedly during an emergency rollback.

### 2.3 Ollama version / MLX backend specifics
**Gap:** The brief calls out Ollama 0.19+ using the MLX backend on Apple Silicon and suggests setting `OLLAMA_USE_MLX=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, and `OLLAMA_KEEP_ALIVE=5m`. The design does not reference MLX, Ollama version detection, or these conservative defaults. This makes it harder to validate `/api/ps` semantics and memory behavior on the target Mac Studio.

### 2.4 Phased approach / approval gate
**Gap:** The brief’s recommended path is: **Phase 1 MVP manual switch** (Shortcuts/Focus Mode + SketchyBar) before adding Hammerspoon automation in Phase 2. The design’s approval gate checklist (§5) is a single, heavy, automation-centric gate and does not explicitly require the manual MVP to be signed off first. Items such as “Hammerspoon/app-watcher tests” are implicitly required, while the manual Focus/Shortcuts flow is not named.

**Impact:** The project may ship automation before the simpler manual fallback has been proven, contrary to the brief’s risk ordering.

### 2.5 Invalid manual-fallback commands
**Critical issue:** §4.2 contains two commands that are not valid on macOS:

- `sudo sysctl -w vm.compressor_bytes_used=0` — `vm.compressor_bytes_used` is a read-only diagnostic counter; it cannot be set.
- `sudo memory_pressure -l warn 2>/dev/null || true` — `memory_pressure` on macOS does not accept a `-l warn` flag; it reports status or can be run as a stress test (`memory_pressure -S` / `-l` is not documented).

Because these are wrapped in `|| true`, they will silently fail, giving the user false confidence that memory tunables were restored.

### 2.6 Unsaved-changes detection as a hard boundary
**Aspirational / risky boundary:** §1.1 promises to detect modified-but-unsaved documents via macOS accessibility/scripting APIs and refuse termination. The brief does not identify this as a primary safety mechanism; its primary safety rule is not killing Ollama mid-inference. Detecting unsaved changes reliably across Safari, Mail, Notes, Xcode, Cursor, etc. is brittle and permission-heavy, and false negatives could block legitimate optimization or, worse, give false assurance.

**Suggestion:** Keep the intent (protect user data) but treat unsaved-change detection as a **best-effort warning/soft gate** until validated, not a hard boundary that blocks all actions.

### 2.7 SketchyBar / user feedback
**Gap:** The design mentions notifications but does not include the brief’s recommended SketchyBar widget for mode and memory-pressure visibility.

---

## 3. Risks to address that are not covered

| Risk | Why it matters | Suggested mitigation |
|------|----------------|----------------------|
| **Invalid emergency fallback commands** | Silent failures during a user-initiated emergency rollback. | Replace invalid commands with documented, tested operations (see edits below). |
| **Ollama `/api/ps` semantic drift across versions** | The design gates safety on `/api/ps` + pending request count, but the brief notes version-specific behavior (e.g., MLX path). | Add Ollama version capture to pre-conditions and validate `/api/ps` output on the target version before gating automation on it. |
| **Hammerspoon/Shortcuts PATH environment** | Shell helper called from Shortcuts may not see the same `PATH` as the user shell. | Document PATH setup in the shell helper; use absolute paths for `ollama`; test from both Hammerspoon and Shortcuts. |
| **Accessibility permission fragility** | Both Hammerspoon app detection and unsaved-change detection rely on Accessibility/Automation permissions that can be revoked by macOS updates. | Keep a pure-shell/Focus-mode fallback that does not require Accessibility. |
| **False negative on unsaved changes** | Hard boundary 1.1 claims to detect unsaved changes; if it misses one, the design has no safe degradation path. | Downgrade to advisory alarm; never rely on it as the sole gate for destructive actions. |
| **No stack reference in safety design** | Future implementers may build a different architecture than the one the brief recommends. | Add a “Target automation stack” section referencing Hammerspoon, Shortcuts + Focus Modes, shell helper, and SketchyBar. |
| **Phase 1 manual gate missing** | Automation could be approved before the manual MVP exists. | Insert an explicit “Phase 1 manual mode-switch approved and tested” checklist item before automation items. |

---

## 4. Concrete edit suggestions

The following changes were applied directly to `safety-rollback-design.md` because the overall design is sound and the issues are correctable in place.

1. **Add a target automation stack section** near §1 or §3 referencing the brief’s recommended stack: Hammerspoon, Shortcuts + Focus Modes, shared shell helper, and SketchyBar.
2. **Update §4.2 manual fallback** to replace invalid commands and align with the brief’s unload semantics:
   - Replace `ollama stop --all` with a loop over `ollama ps` output (or the `unload-ai.sh` helper).
   - Remove `sudo sysctl -w vm.compressor_bytes_used=0` and `sudo memory_pressure -l warn`.
   - Restore Ollama defaults via the conservative env defaults (`OLLAMA_KEEP_ALIVE=5m`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`) and a documented service restart or `launchctl setenv` step.
3. **Add Ollama version and MLX note** to §2 pre-conditions or §8 open questions: capture `ollama --version`, validate `/api/ps` on that version, and consider `OLLAMA_USE_MLX=1` for Apple Silicon.
4. **Soften §1.1 unsaved-changes boundary** from a hard “refuse termination” rule to a “warn and alarm; do not rely solely on this signal” rule.
5. **Insert a phased approval gate** in §5: add a mandatory checkbox for “Phase 1 manual Focus/Shortcuts mode switch operational and tested” before the automation-centric items.
6. **Reference the brief’s conservative defaults** (`OLLAMA_KEEP_ALIVE=5m`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`) in the rollback / desktop-mode restoration description.

---

## 5. Rework needed?

**No full rewrite required.** The hard boundaries, state machine, logging model, and rollback concept are sound and consistent with the brief. The primary problems are:

- Two invalid commands in the emergency fallback.
- Missing alignment with the brief’s recommended automation stack and phased MVP.
- Omission of Ollama version/MLX specifics.

These have been corrected with targeted in-place edits.

---

## 6. Next steps

1. Review the edited `safety-rollback-design.md` for Brett/sign-off.
2. Validate the updated manual fallback commands on the target Mac Studio.
3. Confirm Ollama version and `/api/ps` output format before coding the active-request gate.
4. Implement Phase 1 manual Focus/Shortcuts + SketchyBar MVP before expanding to Hammerspoon automation.
