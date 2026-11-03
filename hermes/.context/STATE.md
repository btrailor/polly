# Hermes Agent — Project State

**Last updated:** 2026-08-29 18:20 EDT
**Status:** Swarm #5 passed — 6/6 done (4 clean, 2 manual close). Production-ready checkboxes all checked. Remaining issue: llama3.1:8b tool selection inconsistency.

---

## Current Environment

| Component | Value |
|-----------|-------|
| Hermes version | v0.20.4 (build 2026.8.18) |
| Python | 3.11.16 |
| Install dir | `~/.hermes/hermes-agent/` |
| CLI | `~/.local/bin/hermes` + symlink at `/opt/homebrew/bin/hermes` |
| Worker model | Ollama llama3.1:8b (128K context, port 11434) |
| Decomposer model | Ollama qwen2.5:7b (via auxiliary config) |
| Ollama | port 11434, models: qwen2.5:72b, qwen2.5-coder:32b, qwen2.5:7b, mistral:7b, llama3.1:8b, nomic-embed-text |
| Knowledge Skill API | port 4201 (OpenClaw, vault indexed) — confirmed working |
| Kanban DB | `~/.hermes/kanban.db` (SQLite) — 6 done tasks from swarm #5 |
| Profiles | 8 active: main, coder, creative, researcher, ops, norns, writer, worker |
| Worker plugins | polly-vault, polly-web — symlink `~/.hermes/profiles/worker/plugins → ~/.hermes/plugins/` |
| Worker config | `~/.hermes/profiles/worker/config.yaml` — llama3.1:8b, 128K context, reasoning_effort: none |

## Changes Applied (2026-08-29 Session)

### Fixes Applied ✅

| # | Fix | File | Details |
|---|-----|------|---------|
| F1 | Auto-populate `tasks.result` from `summary` | `kanban_db.py` | 6 lines in `complete_task()` — backward compat for legacy `result` column |
| F2 | Plugin loading — symlink + gateway restart | `~/.hermes/profiles/worker/plugins` | Symlink to `~/.hermes/plugins/` + worker gateway restart |
| F3 | Worker SOUL.md complete-vs-block rules | `~/.hermes/profiles/worker/SOUL.md` | Clear `kanban_complete` vs `kanban_block` guidance with examples |
| F4 | Decomposer default child assignee | `kanban_decompose.py` + `~/.hermes/config.yaml` | New `kanban.default_child_assignee` config option, set to `worker` |
| F5 | Decomposer model speed | `~/.hermes/config.yaml` + `~/.hermes/profiles/main/config.yaml` | Switched from Muse Glimmer 30B → Ollama qwen2.5:7b |
| F6 | Decomposer base_url missing `/v1` | Both config.yaml files | `http://127.0.0.1:11434` → `http://127.0.0.1:11434/v1` |
| F7 | Plugin load-order fix | `cli.py` | Toolset validation aware of plugin-provided toolsets via `get_plugin_toolset_keys_nowait()` |
| F8 | kanban_complete artifact error | `kanban_db.py` | Skip non-existent artifact files with warning instead of raising `ArtifactPreservationError`. Updated worker SOUL.md to not declare artifacts unless files exist. |
| F9 | Worker model switch | `~/.hermes/profiles/worker/config.yaml` | Muse Glimmer 30B → llama3.1:8b (128K context, supports structured tool calls). reasoning_effort: none (llama3.1:8b doesn't support thinking). |

### Swarm Test Results

| Test | Time | Result | Root Cause |
|------|------|--------|------------|
| #1 (Aug 25) | 23:00 | 5/9 completed via FS, 3/9 blocked, 1 false success | Plugins not loaded, worker SOUL ambiguity |
| #2 (Aug 29 10:30) | 10:30 | 9/9 crashed immediately | Plugins not loaded (gateway cached stale state) |
| #3 (Aug 29 11:04) | 11:04 | 9/9 crashed immediately | Same — gateway not restarted after symlink |
| #3a (Aug 29 11:29) | 11:29 | 8/8 running, 1 blocked, 0 completed in 33 min | Plugins loaded but Muse Glimmer 30B can't format tool calls |
| #3b (Aug 29 12:07) | 12:07 | 8/8 running, 0 completed in 32 min | Same — `vault_search` returns errors, worker stuck in retry loop |
| #4 (Aug 29 17:26) | 17:26 | 5 running, 0 completed, killed for controlled test | Decomposer assigned to main instead of worker; killed for single-worker test |
| #5 (Aug 29 17:56) | 17:56 | **6/6 done** (4 clean in 4-5 min, 2 retried got results but stuck in nudge loop, manually closed) | llama3.1:8b tool selection inconsistency — sometimes calls `web_search` instead of `vault_search` |

### Single-Worker Controlled Test (Aug 29 17:38)

**PASSED.** First successful end-to-end worker completion:
- ✅ No "Unknown toolsets" warning
- ✅ Worker called `vault_search` (native tool)
- ✅ `kanban_complete` succeeded — task `done`, result populated
- ✅ Completed in 50 seconds

## Production-Ready Checklist

- [x] All profiles on working model backends
- [x] Context windows aligned (llama3.1:8b = 128K, meets Hermes 64K minimum)
- [x] Plugin toolsets loading (F7 fix — "Unknown toolsets" warning gone)
- [x] Telegram polling conflict resolved
- [x] Skills scoped per-profile
- [x] Single worker completes (controlled test passed)
- [x] Decomposition creates child tasks with vault context
- [x] Dispatch spawns workers
- [x] Worker prompt footprint optimized
- [x] Parallelism tuned (4 slots on Muse Glimmer; Ollama handles its own queue)
- [x] Hermes CLI on PATH
- [x] Decomposer defaults to worker profile (F4)
- [x] Decomposer runs fast (qwen2.5:7b via Ollama)
- [x] Workers complete in reasonable time (<10 min) — ✅ 4-5 min for clean completions
- [x] Worker results properly captured in kanban — ✅ F1 + F8 fixes
- [x] End-to-end swarm: all workers done — ✅ 6/6 in swarm #5 (4 clean, 2 manual close)

## Remaining Issues

1. **llama3.1:8b tool selection inconsistency** — Sometimes calls `web_search` or `skill_view` instead of `vault_search`. 2/6 workers in swarm #5 hit this on first attempt. Both recovered on retry but got stuck in a nudge loop trying to call `kanban_complete`. Fix: tune worker SOUL.md prompt to strongly prefer `vault_search` over other search tools.

2. **Decomposer assigns children to `main` instead of `worker`** — The `default_child_assignee` config works when the decomposer LLM respects it, but qwen2.5:7b sometimes overrides it. Manual reassignment needed. Fix: enforce assignee in code rather than relying on LLM.

3. **Worker nudge loop** — When a worker tries to exit without `kanban_complete`, the nudge message sometimes confuses llama3.1:8b into repeating its previous output instead of calling `kanban_complete`. Fix: improve nudge prompt clarity.

## File Inventory

| File | Path |
|------|------|
| Hermes wrapper | `~/.local/bin/hermes` → symlink at `/opt/homebrew/bin/hermes` |
| Hermes install | `~/.hermes/hermes-agent/` |
| Root config | `~/.hermes/config.yaml` |
| Main profile | `~/.hermes/profiles/main/` |
| Worker profile | `~/.hermes/profiles/worker/` |
| Worker SOUL.md | `~/.hermes/profiles/worker/SOUL.md` |
| Worker config | `~/.hermes/profiles/worker/config.yaml` |
| Worker plugins symlink | `~/.hermes/profiles/worker/plugins → ~/.hermes/plugins/` |
| Plugins | `~/.hermes/plugins/polly-vault/`, `~/.hermes/plugins/polly-web/` |
| Kanban DB | `~/.hermes/kanban.db` |
| Knowledge Skill API | `http://127.0.0.1:4201` (OpenClaw) |
| Decomposer patch | `~/.hermes/hermes-agent/hermes_cli/kanban_decompose.py` |
| Load-order fix | `~/.hermes/hermes-agent/cli.py` |
| Artifact fix | `~/.hermes/hermes-agent/hermes_cli/kanban_db.py` |

## Backups Created This Session

| File | Backup |
|------|--------|
| `kanban_decompose.py` | `.bak.20260829` |
| `~/.hermes/config.yaml` | `.bak.20260829` |
| `~/.hermes/profiles/main/config.yaml` | `.bak.20260829` |
| `~/.hermes/kanban.db` | `.bak.20260829` |
| `cli.py` | `.bak.20260829` |
| `kanban_db.py` | `.bak.20260829-v2` |
| `cli.py` | `.bak.20260829-v2` |
| `worker/config.yaml` | `.bak.20260829-afternoon` |

## Research Notes

| Report | Path |
|--------|------|
| Kanban audit | `projects/hermes/research/2026-08-29-kanban-audit.md` |
| Fixes applied (F1-F3) | `projects/hermes/research/2026-08-29-fixes-applied.md` |
| Decomposer fix + cleanup | `projects/hermes/research/2026-08-29-decomposer-fix-and-cleanup.md` |
| Plugin troubleshoot | `projects/hermes/research/2026-08-29-plugin-troubleshoot.md` |
| Plugin root cause | `projects/hermes/research/2026-08-29-plugin-root-cause.md` |
| Plugin load-order fix | `projects/hermes/research/2026-08-29-plugin-load-order-fix.md` |
| Dual fix (F8 + verification) | `projects/hermes/research/2026-08-29-dual-fix.md` |

## Next Steps

1. **Tune worker SOUL.md** — strengthen `vault_search` preference over `web_search`/`skill_view` to improve tool selection consistency
2. **Enforce assignee in decomposer code** — don't rely on LLM to respect `default_child_assignee`
3. **Improve nudge prompt** — make it clearer that the worker must call `kanban_complete` with its results
4. **Run swarm #6** — verify improved consistency after prompt tuning
5. **Synthesis step** — test parent task completion after all children done