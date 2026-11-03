# Hermes Worker Profile Fixes — Aug 29, 2026

**Applied by:** subagent (main dispatch)
**Date:** 2026-08-29
**Context:** Preparing for a fresh swarm test after the Aug 25 kanban audit findings.

---

## F1: Auto-populate `tasks.result` from `run.summary`

### Problem
Workers call `kanban_complete(summary=...)` but never pass `result=...`. The `tasks.result` column stays NULL, making it look like tasks produced no output when queried directly (dashboard, `kanban show`, external queries). The `task_runs.summary` field is the primary result channel and works correctly, but `tasks.result` is a legacy column some code paths still check.

### File Changed
`~/.hermes/hermes-agent/hermes_cli/kanban_db.py`

### Diff (before/after)

**Before** (line ~5442, inside `complete_task()`):
```python
    metadata = _merge_completion_prose_artifacts(
        conn, task_id, metadata, summary=summary, result=result,
    )
    with write_txn(conn):
```

**After:**
```python
    # Auto-populate tasks.result from summary when result is omitted.
    # Workers consistently pass summary=... but never result=... (the tool
    # description tells them to use summary). Without this fallback, the
    # legacy tasks.result column stays NULL, which looks like the task
    # produced no output to anything reading tasks.result directly
    # (dashboard, CLI `kanban show`, external queries). build_worker_context
    # already prefers run.summary, so this is purely for backward compat.
    if result is None and summary:
        result = summary[:500] if len(summary) > 500 else summary

    metadata = _merge_completion_prose_artifacts(
        conn, task_id, metadata, summary=summary, result=result,
    )
    with write_txn(conn):
```

### Rationale
- One-line behavioral change: when `result` is None and `summary` is provided, copy `summary` (truncated to 500 chars) into `result`.
- Existing callers that pass `result` explicitly are unaffected.
- The `completed` event payload's `result_len` field will now correctly show non-zero instead of always 0.
- `build_worker_context()` already prefers `run.summary` over `tasks.result`, so this is purely backward compat for direct queries.

### Verification
- `kanban_db.py` compiles cleanly (`py_compile` passed).
- `complete_task` signature unchanged.
- Logic test: `result=None, summary="text"` → `result="text"` ✓
- Logic test: `result=None, summary="x"*600` → `result="x"*500` (truncated) ✓
- Logic test: `result="existing", summary="new"` → `result="existing"` (not overridden) ✓
- Existing tests pass `result` explicitly, so they're unaffected.

---

## F2: Add `plugins.enabled` to worker config.yaml

### Problem
The worker profile lists `polly_vault` and `polly_web` in `platform_toolsets.cli`, but the `plugins` section is entirely missing from `config.yaml`. Hermes plugins are **opt-in by default** — without a `plugins.enabled` allow-list, the `polly-vault` and `polly-web` plugins are never loaded, so the `vault_search`, `vault_graph`, `vault_health`, `web_search`, and `web_fetch` tools are unavailable to workers.

This was the root cause of the audit's "no HTTP client tool" finding. Workers in the Aug 25 test tried to use the built-in `web_extract` tool to call the Knowledge Skill API at `http://127.0.0.1:4201`, but `web_extract` has SSRF protection that blocks localhost URLs. The `polly_vault` plugin (which wraps the same API) and `polly_web` plugin (which provides `web_fetch` without SSRF restrictions) were listed in the toolset config but never loaded because the plugins weren't enabled.

### File Changed
`~/.hermes/profiles/worker/config.yaml`

### Diff (before/after)

**Before:**
```yaml
skills:
  disabled: []
auxiliary:
```

**After:**
```yaml
skills:
  disabled: []
plugins:
  enabled:
    - polly-vault
    - polly-web
  disabled: []
  entries:
    polly-vault:
      allow_tool_override: false
    polly-web:
      allow_tool_override: false
auxiliary:
```

### Rationale
- Matches the `plugins` section already present in `main` and `coder` profiles.
- `polly-vault` provides: `vault_search`, `vault_graph`, `vault_health` — all wrapping the Knowledge Skill API at `http://127.0.0.1:4201`.
- `polly-web` provides: `web_search` (DuckDuckGo, no API key), `web_fetch` (fetch any URL including localhost — no SSRF blocking).
- With these plugins loaded, workers can call the Knowledge Skill API via `vault_search` instead of trying to use `web_extract` (which blocks localhost).

### Verification
- YAML parses correctly, all required sections present.
- `polly-vault` and `polly-web` confirmed in `plugins.enabled`.
- `polly_vault` and `polly_web` confirmed in `platform_toolsets.cli`.
- Plugin toolset names match the `toolset=` value in each plugin's `register()` function.

---

## F3: Add complete-vs-block semantics to worker SOUL.md

### Problem
Workers call `kanban_complete` (success) even when they failed, because the SOUL.md doesn't distinguish complete from block. In the Aug 25 test, Domain 8 "completed" with a failure summary ("Unable to query Knowledge Skill API") instead of calling `kanban_block`. This marked the task as `done` with a failure message, polluting the task graph — the synthesis task thought Domain 8 was complete and would have tried to use its non-results.

### File Changed
`~/.hermes/profiles/worker/SOUL.md`

### Diff (before/after)

**Before:**
```markdown
## Vault Access
- Knowledge Skill API: `http://127.0.0.1:4201`
  - POST `/search` with `{"query": "...", "top_k": N}` for semantic search
  - GET `/health` for status
- Vault path (only if API is down): `/Volumes/polly-workspace/vault`
- Domains: 01-Sigils, 02-Signals, 03-Scrolls, 04-Glyphs, 05-Grids, 10-Archive, 20-Active, 30-Ideas, 40-Learning
```

**After:**
```markdown
## Task Completion — complete vs block

You MUST call exactly one terminal kanban tool before exiting. Choose correctly:

### `kanban_complete` — work is done
Use ONLY when you have actually done the work and have results to report.
- Include your findings in the `summary` parameter.
- Include structured facts (changed files, counts, paths) in `metadata`.
- Example: `kanban_complete(summary="Retrieved 39 notes from Domain 1 via vault_search", metadata={"count": 39, "domain": "01-Sigils"})`

### `kanban_block` — cannot proceed
Use when you CANNOT do the work. Legitimate reasons:
- A required tool is missing or broken (e.g., `vault_search` returns errors).
- The Knowledge Skill API is unreachable and filesystem fallback is not possible.
- The task is ambiguous and you don't have enough context to proceed.
- Include what you tried and what you need in the `reason` parameter.
- Example: `kanban_block(reason="vault_search tool not available and filesystem access insufficient for semantic queries")`

### Never do this
- NEVER call `kanban_complete` with a failure message ("Unable to...", "No tool available...").
  If you couldn't do the work, use `kanban_block`.
- NEVER exit without calling one of these two tools. The dispatcher will
  count it as a protocol violation and waste retry budget.

## Vault Access
- Knowledge Skill API: `http://127.0.0.1:4201`
  - POST `/search` with `{"query": "...", "top_k": N}` for semantic search
  - GET `/health` for status
- Vault path (only if API is down): `/Volumes/polly-workspace/vault`
- Domains: 01-Sigils, 02-Signals, 03-Scrolls, 04-Glyphs, 05-Grids, 10-Archive, 20-Active, 30-Ideas, 40-Learning
- Prefer `vault_search` (polly_vault toolset) over `web_extract` for vault
  queries — `web_extract` blocks localhost URLs via SSRF protection.
```

### Rationale
- Clear, concise section that distinguishes the two terminal tools.
- Explicit "Never do this" section addresses the exact failure mode from the audit.
- Added a note about `vault_search` vs `web_extract` to prevent the SSRF-blocked localhost issue.
- Kept the profile lean — no operations manual, just the rules that matter.

### Verification
- SOUL.md reads correctly and is concise.
- The section is placed before "Vault Access" for logical flow.
- Both `kanban_complete` and `kanban_block` are referenced with examples.

---

## Summary of All Changes

| Fix | File | Change |
|-----|------|--------|
| F1 | `~/.hermes/hermes-agent/hermes_cli/kanban_db.py` | Auto-populate `tasks.result` from `summary` when `result` is None (6 lines added in `complete_task()`) |
| F2 | `~/.hermes/profiles/worker/config.yaml` | Added `plugins.enabled` section with `polly-vault` and `polly-web` (10 lines added) |
| F3 | `~/.hermes/profiles/worker/SOUL.md` | Added "Task Completion — complete vs block" section with clear rules + examples (~20 lines added) |

## Verification Results

- ✅ `kanban_db.py` compiles cleanly
- ✅ `complete_task` signature unchanged
- ✅ Auto-populate logic tested (normal, truncation, no-override cases)
- ✅ Worker `config.yaml` is valid YAML with all required sections
- ✅ Plugin names match between `plugins.enabled` and `platform_toolsets.cli`
- ✅ Existing tests unaffected (all pass `result` explicitly)
- ✅ Worker SOUL.md is concise and readable