# Decomposer Fix & Kanban Cleanup — Aug 29, 2026

**Performed by:** subagent (main dispatch)  
**Date:** 2026-08-29 10:08 EDT  

---

## Task 1: Fix Decomposer Default Assignee

### Problem

When the decomposer creates child tasks from a parent, the LLM picks assignees from the profile roster. When it returns `null` (no profile fits), `_normalize_assignee_choice` falls back to `default_assignee`, which resolves from `kanban.default_assignee` in config (set to `main`). This means child tasks that don't match a specific profile get routed to `main` (the orchestrator profile, which processes sequentially) instead of `worker` (Muse Glimmer, parallel 4).

The `default_assignee` config option serves double duty: it's the fallback for both the root orchestrator task AND fan-out child tasks. There was no way to set a separate default for children.

### Fix Applied

Added a new `kanban.default_child_assignee` config option and a `_resolve_default_child_assignee()` function.

**New function** (inserted after `_resolve_default_assignee`):

```python
def _resolve_default_child_assignee(cfg: dict, fallback: str) -> str:
    """Resolve which profile catches **fan-out child tasks** when the LLM
    returns ``null`` for the assignee.

    Checks ``kanban.default_child_assignee`` first (lets the user route
    children to a parallel-capable profile like ``worker`` while keeping
    ``default_assignee`` for the root). Falls back to *fallback* (the
    resolved ``default_assignee``) when unset, preserving prior behavior.
    """
    kanban_cfg = cfg.get("kanban", {}) if isinstance(cfg, dict) else {}
    explicit = (kanban_cfg.get("default_child_assignee") or "").strip()
    if explicit:
        try:
            if profiles_mod.profile_exists(explicit):
                return explicit
        except Exception:
            pass
    return fallback
```

**In `decompose_task()`**, added `default_child_assignee` resolution and used it for child task assignee normalization:

```python
# Before:
default_assignee = _resolve_default_assignee(cfg)
# ...
chosen = _normalize_assignee_choice(assignee, default_assignee=default_assignee, ...)

# After:
default_assignee = _resolve_default_assignee(cfg)
default_child_assignee = _resolve_default_child_assignee(cfg, fallback=default_assignee)
# ...
chosen = _normalize_assignee_choice(assignee, default_assignee=default_child_assignee, ...)
```

**Config change** in `~/.hermes/config.yaml`:

```yaml
kanban:
  orchestrator_profile: main
  default_assignee: main
  default_child_assignee: worker    # <-- NEW: children default to parallel worker
  auto_decompose: true
```

### Design Decisions

1. **Config option (not hardcoded)** — lets users change it without code edits. If `default_child_assignee` is unset, behavior falls back to `default_assignee` (prior behavior preserved).
2. **Only affects fan-out children** — the root orchestrator task still uses `default_assignee`. The single-task (fanout=false) path also still uses `default_assignee` since that's a spec promotion, not a child creation.
3. **LLM-picked assignees still honored** — if the LLM explicitly picks `coder` or `researcher` for a child, that choice is respected. Only `null`/invalid choices fall back to `default_child_assignee`.

### Diff

```diff
*** kanban_decompose.py.bak.20260829 → kanban_decompose.py
233a234,253
> def _resolve_default_child_assignee(cfg: dict, fallback: str) -> str:
>     """Resolve which profile catches **fan-out child tasks** when the LLM
>     returns ``null`` for the assignee.
> 
>     Checks ``kanban.default_child_assignee`` first (lets the user route
>     children to a parallel-capable profile like ``worker`` while keeping
>     ``default_assignee`` for the root). Falls back to *fallback* (the
>     resolved ``default_assignee``) when unset, preserving prior behavior.
>     """
>     kanban_cfg = cfg.get("kanban", {}) if isinstance(cfg, dict) else {}
>     explicit = (kanban_cfg.get("default_child_assignee") or "").strip()
>     if explicit:
>         try:
>             if profiles_mod.profile_exists(explicit):
>                 return explicit
>         except Exception:
>             pass
>     return fallback
> 
> 
312a333
>     default_child_assignee = _resolve_default_child_assignee(cfg, fallback=default_assignee)
424c445
<             default_assignee=default_assignee,
---
>             default_assignee=default_child_assignee,
434,435c455,456
<                 "routing to default_assignee %r",
<                 task_id, idx, assignee, default_assignee,
---
>                 "routing to default_child_assignee %r",
>                 task_id, idx, assignee, default_child_assignee,
```

### Verification

- ✅ `python3 -m py_compile kanban_decompose.py` — passes
- ✅ Config YAML valid with `default_child_assignee: worker` added
- ✅ Backward compatible: if `default_child_assignee` is unset, falls back to `default_assignee`
- ✅ `worker` profile exists at `~/.hermes/profiles/worker/`

### Files Changed

| File | Change |
|------|--------|
| `~/.hermes/hermes-agent/hermes_cli/kanban_decompose.py` | Added `_resolve_default_child_assignee()` function + wired into child task creation |
| `~/.hermes/config.yaml` | Added `default_child_assignee: worker` under `kanban:` |

### Backups

- `~/.hermes/hermes-agent/hermes_cli/kanban_decompose.py.bak.20260829` (pre-edit)
- `~/.hermes/kanban.db.bak.20260829` (pre-cleanup)

---

## Task 2: Clear Old Test Tasks from Kanban

### Pre-Cleanup State

The kanban DB contained **98 test tasks** spanning Aug 19–26, all from swarm/smoke tests:

| Test batch | Date | Task count | Statuses |
|---|---|---|---|
| Thermostat swarm (repeated) | Aug 19 | 33 | All archived |
| Haiku/security/product tests | Aug 19 | 3 | All archived |
| Smoke test: vault domains | Aug 24 | 4 | done/archived |
| Vault structure research | Aug 24 | 9 | archived |
| Haiku swarm | Aug 24 | 5 | done/archived |
| Vault structure summarization | Aug 24 | 9 | archived |
| Decomposer verification test | Aug 25 | 3 | done |
| Vault domain test suite | Aug 25 | 7 | archived |
| **Aug 25 swarm: Audit vault domains** | Aug 25 | **11** | 5 done, 3 blocked, 3 todo |
| Smoke test (post-fixes) | Aug 26 | 1 | done |
| **Total** | | **98** | |

### Deletion

All rows in all tables were deleted (all 98 tasks were test data — no production tasks existed):

```sql
BEGIN TRANSACTION;
DELETE FROM task_runs;        -- 151 rows
DELETE FROM task_links;        -- 88 rows
DELETE FROM task_comments;     -- 24 rows
DELETE FROM task_events;       -- 2,282 rows
DELETE FROM task_attachments;  -- 3 rows
DELETE FROM kanban_notify_subs; -- 0 rows
DELETE FROM tasks;             -- 98 rows
COMMIT;
```

### Post-Cleanup Verification

```
tasks:               0
task_runs:           0
task_links:          0
task_comments:       0
task_events:         0
task_attachments:    0
kanban_notify_subs:  0
```

DB is clean and ready for a fresh swarm test.

### Backup

- `~/.hermes/kanban.db.bak.20260829` — full DB backup before deletion (contains all 98 tasks + 151 runs + 2,282 events)

---

## Summary

| Task | Status | Key change |
|------|--------|-----------|
| Decomposer default assignee | ✅ Fixed | Added `kanban.default_child_assignee` config option; set to `worker` |
| Kanban cleanup | ✅ Done | Deleted 98 test tasks + all associated runs, links, comments, events, attachments |