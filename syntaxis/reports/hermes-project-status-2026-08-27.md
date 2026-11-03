# Hermes Integration Project — Consolidated Status Report

**Date:** 2026-08-27
**Author:** Subagent audit (main agent dispatch)
**Purpose:** Consolidate all Hermes integration work to date and identify next steps

---

## Where We Stand

The Hermes integration project has completed its foundational phase: a minimal `smoke-worker` profile exists, has been tested end-to-end with a real task, and its system prompt has been reduced from 15.6 KB to 4.3 KB (simulated real-session). The profile successfully completed a single-task smoke test on 2026-08-26 (task `t_df69bbf3`: "list 3 vault domains" — completed in 128 seconds, no errors). However, the broader Syntaxis prompt architecture — the three-layer injection system that would replace Hermes's default "stuff everything" approach with a tiered base/task/on-demand model — remains entirely unbuilt. No code has been written for the prompt assembler, capabilities manifest, or `syntaxis_lookup` tool. The project is at the boundary between "Phase 0 complete" and "Phase 1 not started."

Nine Hermes profile gateways are currently running (main, writer, coder, creative, researcher, ops, norns, telegram, and a root gateway). No `smoke-worker` gateway is running — the smoke test on 2026-08-26 was auto-claimed by the `coder` gateway, which means the smoke-worker profile is not running as a persistent gateway. The task was assigned to `smoke-worker` as an assignee but executed by whatever gateway picked it up.

---

## Completed Milestones

- **2026-08-24:** First Hermes smoke test swarm ran (~70 minutes, 0/9 workers completed). Identified the core problem: system prompt bloat (28K CLI / 22K Telegram tokens for trivial tasks). Killed the swarm. This was the triggering event for the prompt architecture work.
  - *Source: memory/2026-08-24.md, dreaming/light/2026-08-25.md*

- **2026-08-26 (evening):** Pre-flight checklist executed (10 steps, 9/10 PASS, 1 PARTIAL PASS):
  - Killed root and worker gateways (root respawns — likely launchd-supervised)
  - Created `smoke-worker` profile (config.yaml + SOUL.md) with minimal toolsets (kanban, file, terminal, memory)
  - Verified prompt size: 15.6 KB (exceeded 5 KB target but 63% reduction from worker profile's ~27 KB)
  - Created 4 committed wrapper scripts in `scripts/hermes-smoke/` (vault-query, kanban-create-task, prompt-size-check, smoke-test-single)
  - Created and dispatched a single smoke test task (`t_df69bbf3`): completed in 128s, no errors
  - *Source: smoke-test-preflight-2026-08-26.md*

- **2026-08-27 (morning):** Prompt size investigation completed. System prompt reduced from 15,881 B to 4,452 B (4.3 KB) — under the 5 KB target with 668 bytes of margin. Two classes of changes:
  - `config.yaml`: disabled `task_completion_guidance`, `parallel_tool_call_guidance`, `environment_probe`, `bot_mode_protocol`, `coding_context`; replaced `platform_hints.cli` with `.` (1 byte)
  - `.env`: `HERMES_IGNORE_RULES=1` — skips AGENTS.md injection from cwd (-6,663 B), skips SOUL.md loading (replaced by DEFAULT_AGENT_IDENTITY, net +438 B)
  - Documented what cannot be disabled via config (HERMES_AGENT_HELP_GUIDANCE 560 B, STEER_CHANNEL_NOTE 1,091 B, MEMORY_GUIDANCE 1,426 B, active profile hint ~593 B, DEFAULT_AGENT_IDENTITY 513 B)
  - *Source: prompt-size-investigation-2026-08-27.md*

- **2026-08-26:** Prompt architecture design doc drafted (v1.0.0-draft) by The Lexicographer subagent. Defines three-layer injection (base ~1.5K tokens, task ~2–4K tokens, on-demand via tools), 6-phase migration path (11–17 days total), and "what exists vs. what must be built" table. Status: DRAFT, awaiting Brett's review.
  - *Source: syntaxis/docs/prompt-architecture-design.md*

---

## Current Smoke-Worker Profile State

### Files

| File | Status |
|------|--------|
| `~/.hermes/profiles/smoke-worker/config.yaml` | Exists, optimized |
| `~/.hermes/profiles/smoke-worker/SOUL.md` | Exists (75 B), but NOT loaded (HERMES_IGNORE_RULES=1 replaces with DEFAULT_AGENT_IDENTITY) |
| `~/.hermes/profiles/smoke-worker/.env` | Exists: `HERMES_IGNORE_RULES=1` |

### config.yaml summary

```yaml
model:
  default: muse-glimmer-30b
  provider: custom
  base_url: http://127.0.0.1:4211/v1
  api_key: local-no-key-required
  context_length: 65536
agent:
  max_turns: 50
  reasoning_effort: low
  task_completion_guidance: false
  parallel_tool_call_guidance: false
  environment_probe: false
  bot_mode_protocol: false
  verify_guidance: false
  coding_context: 'false'
terminal:
  timeout: 300
platform_toolsets:
  cli: [kanban, file, terminal, memory]
platform_hints:
  cli:
    replace: '.'
    append: ''
```

### Prompt size achieved

| Metric | Before | After | Target |
|--------|--------|-------|--------|
| System prompt (real session) | 15,881 B (15.5 KB) | 4,452 B (4.3 KB) | < 5 KB ✅ |
| Stable tier | 7,347 B | 4,348 B | — |
| Context tier | 8,428 B | 0 B | — |
| Tool schemas (7 tools) | 15,170 B (14.8 KB) | 15,170 B (unchanged) | < 15 KB ✅ |
| Skills index | 0 B | 0 B | < 500 B ✅ |

**Caveat:** `hermes prompt-size` reports 10,679 B because it doesn't read `.env` / `HERMES_IGNORE_RULES`. The real-session prompt is 4,452 B. Verification requires the Python snippet in the investigation report.

### Gateway status

- **9 profile gateways running:** main, writer, coder, creative, researcher, ops, norns, telegram, and a root gateway
- **No smoke-worker gateway running** — the 2026-08-26 smoke test was auto-claimed by the `coder` gateway (pid 76801). The smoke-worker profile exists as a config but doesn't have its own persistent gateway.
- **Root gateway respawns** after being killed — likely supervised by launchd. Needs a plist check if this becomes persistent.

---

## What's Been Built vs. What's Missing

From the design doc's "What Already Exists vs. What Must Be Built" table (§6) and filesystem verification:

### Already exists (complete)

| Component | Location | Verified |
|-----------|----------|----------|
| Pack loading & entry extraction | `projects/syntaxis/runtime/js/syntaxis-runtime.js` (929 lines) | ✅ Confirmed on disk |
| Context budget calculator | `projects/syntaxis/runtime/js/contextBudget.js` (240 lines, 8,542 B) | ✅ Confirmed on disk |
| Context budget tests | `projects/syntaxis/runtime/js/contextBudget.test.js` (366 lines, 13,948 B) | ✅ Confirmed on disk |
| Scaffold tests | `projects/syntaxis/runtime/js/scaffolds.test.js` (17,477 B) | ✅ Confirmed on disk |
| Pack entries with body content | `projects/syntaxis/packs/norns-lua/patterns/*.json` | ✅ (referenced in design doc) |
| Codemap generator | `syntaxis/codemap/codemap.sh` (778 lines) | ✅ (referenced in design doc) |
| Pre-validation hooks | `hooks/*.sh` | ✅ (referenced in design doc) |
| Scaffold manifests | `projects/syntaxis/scaffolds/*/scaffold.json` | ✅ (referenced in design doc) |
| Confidence scorer | `polly-router/src/confidenceScorer.ts` (482 lines) | ✅ (referenced in design doc) |
| Smoke-worker profile | `~/.hermes/profiles/smoke-worker/` | ✅ Confirmed |
| Wrapper scripts (4) | `~/.openclaw/workspace/scripts/hermes-smoke/` | ✅ Confirmed (all executable) |
| Router integration spec | `projects/polly/.context/syntaxis-router-integration-spec.md` | ✅ Confirmed (DRAFT) |

### Does NOT exist (must be built)

| Component | Expected location | Verified missing |
|-----------|-------------------|------------------|
| **Prompt assembler** | `projects/syntaxis/runtime/js/promptAssembler.js` | ❌ Confirmed missing |
| **`syntaxis_lookup` tool** | `projects/syntaxis/runtime/js/syntaxis_lookup.js` | ❌ Confirmed missing |
| **Base layer template** | `syntaxis/docs/base-layer.md` | ❌ (not checked but not referenced anywhere) |
| **`capabilities.yaml`** | `syntaxis/capabilities.yaml` | ❌ Confirmed missing |
| **Router → assembler wiring** | Integration code in Polly-Router or Hermes | ❌ Not started |

### Runtime JS directory contents (verified 2026-08-27)

```
contextBudget.js        8,542 B   (Aug 12)
contextBudget.test.js  13,948 B   (Aug 12)
scaffolds.test.js      17,477 B   (Aug 12)
syntaxis-runtime.js    30,717 B   (Aug 12)
```

No new runtime files have been created since Aug 12. All "must be built" items from the design doc are confirmed absent.

---

## Open Blockers / Known Issues

### 1. SOUL.md identity lost under HERMES_IGNORE_RULES=1

The `.env` setting that achieves the 4.3 KB prompt size also skips SOUL.md loading. The worker gets DEFAULT_AGENT_IDENTITY (513 B generic) instead of the custom 75 B "Smoke Test Worker" identity. To restore custom identity while keeping the small prompt, a Hermes source patch is needed (add a config option for `load_soul_identity=True` while `skip_context_files=True`).

**Impact:** Low for smoke tests. Medium if the worker needs specialized behavior instructions.

### 2. `hermes prompt-size` doesn't reflect real prompt size

The CLI command constructs its inspection agent without reading `.env`, so it reports 10,679 B instead of the actual 4,452 B. This makes ongoing prompt-size monitoring unreliable without the Python verification snippet.

**Impact:** Medium — can't use the CLI tool for quick checks; must run a Python snippet instead.

### 3. No smoke-worker gateway running

The smoke-worker profile exists but no gateway is running for it. Tasks assigned to `smoke-worker` are picked up by whatever gateway is available (the 2026-08-26 test was claimed by `coder`). This means the profile config optimizations may not actually be applied when a task runs — the `coder` gateway uses the `coder` profile, not `smoke-worker`.

**Impact:** High — the prompt size reductions may not be taking effect in actual task execution. Need to either start a `smoke-worker` gateway or verify which profile's config is used when a task is assigned to `smoke-worker` but executed by another gateway.

### 4. Root gateway respawns after kill

The root `~/.hermes/` gateway (not profile-specific) respawns after being killed, likely supervised by launchd. This was observed in the pre-flight checklist (Step 1 and Step 3).

**Impact:** Low (doesn't interfere with smoke tests), but should be investigated if it causes resource contention or confusion.

### 5. Muse Glimmer reliability under agentic workloads

From memory (2026-08-19, recalled in dreaming/light/2026-08-26.md): writer/ops smoke tests fail with `model runner has unexpectedly stopped` or worker loops on empty workspace. Switching to `qwen2.5-coder:32b-8k` helps but has a 32K context window.

**Impact:** Medium — the smoke-worker uses `muse-glimmer-30b`. If reliability issues recur during real work, may need to switch models or investigate the local inference server.

### 6. Hermes CLI schema drift and auth issues

From memory (2026-08-24, 2026-08-25): `hermes kanban` commands have argument schema issues (`--priority normal` rejected as int, `--json` unsupported, `--timeout 300` unrecognized), missing Codex credentials, and permission denied on `/usr/local/bin/hermes` symlink.

**Impact:** Medium — wrapper scripts need to be maintained against the actual CLI schema, not assumed syntax.

### 7. Design doc is still DRAFT

The prompt architecture design doc (v1.0.0-draft) has not been reviewed/approved by Brett. All Phase 1+ work depends on the architecture being confirmed.

**Impact:** High — blocks all Phase 1+ development.

---

## Recommended Next Steps

### Priority 1: Verify the smoke-worker profile is actually being used

**Why:** The 2026-08-26 smoke test was claimed by the `coder` gateway, not a `smoke-worker` gateway. If the profile config isn't applied, the prompt size reductions are theoretical only.

**Action:** Either (a) start a dedicated `smoke-worker` gateway (`hermes gateway run --profile smoke-worker`), or (b) run a test with `hermes kanban create --assignee smoke-worker` and verify in the run logs which profile config was loaded. Check the worker's system prompt in the trajectory/logs.

### Priority 2: Run a multi-task smoke test with the optimized profile

**Why:** Only one task has been tested (128s, simple vault query). Need to verify the profile works for slightly more complex tasks and that the 4.3 KB prompt doesn't degrade model performance.

**Action:** Create 3–5 tasks of varying complexity (vault query, file write, kanban manipulation, terminal command) and dispatch them. Monitor completion rate, duration, and error count. Use the `smoke-test-single.sh` wrapper script.

### Priority 3: Review and approve the prompt architecture design doc

**Why:** The design doc (§5) defines a 6-phase migration path (11–17 days). All Phase 1+ work is blocked until Brett reviews and approves the architecture. The doc has been DRAFT since 2026-08-26.

**Action:** Brett reviews `syntaxis/docs/prompt-architecture-design.md` (especially §7 open questions — 7.1 base layer calibration, 7.4 Hermes vs. OpenClaw as first consumer, 7.7 workspace files in base vs. on-demand). Approve or request changes.

### Priority 4: Start Phase 1 — build the prompt assembler

**Why:** This is the first code deliverable in the migration path. It creates `promptAssembler.js` and the base layer template, replacing the "stuff everything" approach with "base + task."

**Action:** Write `projects/syntaxis/runtime/js/promptAssembler.js` that takes (baseLayer, taskLayer, toolDefs) and produces the final system prompt. Write `syntaxis/docs/base-layer.md` with the ~1.5K-token base layer template. Run the same 3 tasks from Phase 0 baseline and compare.

**Dependency:** Priority 3 (design doc approval).

### Priority 5: Create `capabilities.yaml`

**Why:** Phase 2 requires the capability manifest with `prompt.*` fields. The spec exists (`projects/polly/.context/syntaxis-router-integration-spec.md`) but the actual file doesn't.

**Action:** Create `syntaxis/capabilities.yaml` with the extended schema from design doc §4.2, populated with the known task types (norns-scripts, avr32-firmware, python-data, summarization, creative-writing).

**Dependency:** Priority 3 (design doc approval).

### Priority 6: Investigate the root gateway respawn

**Why:** Low priority, but the root gateway respawns after kill. If it interferes with profile gateways or causes resource contention, it becomes a problem.

**Action:** Check `~/Library/LaunchAgents/` for a Hermes plist. If found, document it and decide whether to disable (it may be the intended supervisor for all profile gateways).

---

## Summary Table

| Area | Status | Next action |
|------|--------|-------------|
| Smoke-worker profile | ✅ Created, prompt reduced to 4.3 KB | Verify it's actually used in task execution |
| Single-task smoke test | ✅ Passed (128s, no errors) | Run multi-task test (3–5 tasks) |
| Prompt size investigation | ✅ Complete, documented | Address SOUL.md identity loss if needed |
| Pre-flight checklist | ✅ 9/10 PASS, 1 PARTIAL PASS | None |
| Design doc | ⚠️ DRAFT, unreviewed | Brett review and approve |
| Prompt assembler | ❌ Not started | Phase 1 (after design doc approval) |
| capabilities.yaml | ❌ Not started | Phase 2 (after design doc approval) |
| syntaxis_lookup tool | ❌ Not started | Phase 4 (parallel with Phase 2) |
| Hermes integration | ❌ Not started | Phase 5 (after Phases 1–4) |
| Wrapper scripts | ✅ 4 scripts created | Maintain against CLI schema drift |
| Gateway management | ⚠️ 9 running, no smoke-worker, root respawns | Start smoke-worker gateway; investigate respawn |