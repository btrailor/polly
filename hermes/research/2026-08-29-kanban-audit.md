# Hermes Kanban Audit — Aug 25 Swarm Smoke Test

**Investigation date:** 2026-08-29  
**Test date:** 2026-08-25 ~22:50 EDT  
**Investigator:** subagent (main dispatch)  
**Source:** `~/.hermes/kanban.db` (SQLite)

---

## 1. Schema Overview — How Results Are Stored

### `tasks` table

The `result` column is `TEXT`, nullable. It is written by `complete_task()` when a worker calls `kanban_complete(result=...)`.

Key columns for result tracking:
- `result TEXT` — legacy field, maps from the `result` arg of `kanban_complete`
- `completed_at INTEGER` — set on transition to `done`
- `consecutive_failures INTEGER` — incremented on spawn failure / timeout / crash; reset on successful completion
- `last_failure_error TEXT` — short excerpt of the most recent failure
- `current_run_id INTEGER` — pointer to the active run in `task_runs`

### `task_runs` table

Each dispatch attempt creates a row. Result data is stored here, not just in `tasks.result`:
- `summary TEXT` — the worker's handoff narrative (this is what workers actually populate)
- `metadata TEXT` — free-form JSON dict (changed_files, tests_run, findings, etc.)
- `outcome TEXT` — `completed | blocked | crashed | timed_out | spawn_failed | gave_up | reclaimed`
- `error TEXT` — error text on failure outcomes

### `task_links` table

Simple `(parent_id, child_id)` pairs. A child task is blocked until all its parent tasks reach `done`.

### `task_events` table

Append-only event log. `completed` events include a payload with `result_len` and `summary` — confirming whether `result` was populated.

### How `kanban_complete` works (tool layer → DB layer)

1. Worker calls the `kanban_complete` tool with `summary` and/or `result` (+ optional `metadata`, `created_cards`, `artifacts`).
2. Tool layer (`kanban_tools.py`) requires **at least one of** `summary` or `result`.
3. `complete_task()` in `kanban_db.py` writes `result` to `tasks.result` and `summary` to the closing `task_runs.summary`.
4. The `completed` event payload records `result_len` (length of `result` string) and a truncated `summary`.

### How parent results flow to child workers

`build_worker_context()` constructs the worker's prompt. For parent results it:
1. Queries `task_links` for parent tasks in `done` status.
2. **Prefers `run.summary`** from the most recent `completed` run on each parent.
3. Falls back to `task.result` only when no run rows exist (legacy).
4. Passes `run.metadata` as JSON if present.

**Critical insight:** The `summary` field IS the primary result channel. `task.result` is a legacy field that the tool description even tells workers to avoid: *"Short result log line (legacy field, maps to task.result). Use `summary` instead when possible."*

---

## 2. Task Status — All 11 Tasks from the Aug 25 Test

### Parent task

| ID | Title | Status | Assignee | Created | Completed |
|---|---|---|---|---|---|
| `t_4accb9ae` | Audit vault domains: list top 3 notes by recency in each domain | **todo** | coder | 22:50:30 | — |

Stuck in `todo` because it's linked as a child of the synthesis task, which never ran.

### 9 Domain child tasks

| ID | Domain | Status | Completed | Run outcome | Summary |
|---|---|---|---|---|---|
| `t_0e446123` | Domain 1 | **done** | 23:48:45 | completed | Retrieved 39 notes from Domain 1 (01-Sigils) via filesystem stat |
| `t_932dc4a5` | Domain 2 | **done** | 23:45:50 | completed | Retrieved Domain 2 (02-Signals) notes via Knowledge Skill API + filesystem; 45 markdown notes |
| `t_830fcf75` | Domain 3 | **done** | 00:07:33 | completed | Retrieved all 50 notes in Domain 3 (03-Scrolls) via filesystem stat |
| `t_b7814b50` | Domain 4 | **done** | 23:41:02 | completed | Retrieved Domain 4 (04-Glyphs) notes via Knowledge API health check + filesystem; 6 markdown notes |
| `t_25c0a9ce` | Domain 5 | **done** | 23:41:58 | completed | Retrieved Domain 5 (05-Grids) via filesystem listing; 53 markdown notes |
| `t_f5b51041` | Domain 6 | **blocked** | — | gave_up | Iteration budget exhausted (100/100) — task could not complete |
| `t_7deb2ffb` | Domain 7 | **blocked** | — | gave_up | Iteration budget exhausted (100/100) — task could not complete |
| `t_0f2b003d` | Domain 8 | **done** | 23:14:46 | completed | Unable to query Knowledge Skill API — no tool available for HTTP requests |
| `t_a797e157` | Domain 9 | **blocked** | — | gave_up | Iteration budget exhausted (100/100) — task could not complete |

### Synthesis task

| ID | Title | Status | Assignee | Completed |
|---|---|---|---|---|
| `t_926395aa` | Identify top 3 recent notes per domain | **todo** | coder | — |

Stuck in `todo` because it depends on all 9 domain tasks completing. 3 are blocked, so it can never be promoted to `ready`.

### Summary: 5/9 done, 3/9 blocked (gave_up), 1/9 done-with-failure-summary

---

## 3. Run History — The Full Timeline

### Phase 1: Initial dispatch with `coder` profile (22:53:27 - 22:57:29)

All 9 domain tasks were dispatched simultaneously with the `coder` profile. **All 9 crashed within ~60 seconds** with the same error:

> "worker exited cleanly (rc=0) without calling kanban_complete or kanban_block — protocol violation"

Each crashed 3 times (runs 85-120), consuming the retry budget. This is the "protocol violation" pattern — the worker process exits successfully (rc=0) but never calls a terminal kanban tool.

**Root cause:** The `coder` profile likely lacks the kanban toolset or its system prompt doesn't instruct workers to call `kanban_complete`.

### Phase 2: Manual reclaim + re-dispatch with `worker` profile (23:05:01 - 23:08:07)

All 9 tasks were manually reclaimed (lock=Brett-Mac-Studio:59215) and re-dispatched with the `worker` profile. Two sub-phases:

#### Phase 2a: First worker runs (23:09:30 - 23:14:46)

Workers discovered they had **no HTTP client tool** to call the Knowledge Skill API at `http://127.0.0.1:4201`. All 9 workers hit this wall:
- Domain 8 (`t_0f2b003d`): called `kanban_block` with "Unable to query Knowledge Skill API" → status flipped to `done` via blocked path
- Domains 1, 2, 3, 4, 5: also blocked, then reclaimed again
- Domains 6, 7, 9: also blocked

#### Phase 2b: Second worker runs (23:22:06 - 00:07:33)

After reclaiming, workers tried alternative approaches:
- **Domain 1** (23:22:06 - 23:48:45): Used filesystem `stat` to list 39 notes. ✅ completed
- **Domain 2** (23:22:06 - 23:45:50): Used Knowledge Skill API + filesystem listing. Found 45 notes. ✅ completed
- **Domain 3** (23:22:10 - 00:07:33): Used filesystem stat. Found 50 notes. ✅ completed
- **Domain 4** (23:22:06 - 23:41:02): Used Knowledge API health check + filesystem. Found 6 notes. ✅ completed
- **Domain 5** (23:22:10 - 23:41:58): Used filesystem listing. Found 53 notes. ✅ completed
- **Domain 6** (23:22:06 - 00:39:47): **timed_out** after 100 iterations. ❌
- **Domain 7** (23:22:06 - 00:30:55): **crashed** (pid not alive), then gave_up. ❌
- **Domain 8**: Already "done" from Phase 2a (blocked → done with failure summary). No further runs.
- **Domain 9** (23:22:06 - 00:28:17): **timed_out** after 100 iterations. ❌

#### Phase 2c: Final attempts on stuck domains (01:35 - 02:13)

Domains 6, 7, 9 got one more retry each:
- Domain 9 (01:42:51): gave_up — iteration budget exhausted
- Domain 7 (01:40:12): gave_up — iteration budget exhausted  
- Domain 6 (02:13:43): gave_up — iteration budget exhausted

---

## 4. Root Cause Analysis — Why All `result` Columns Are NULL

### The core finding

**Every single completed task has `result_len: 0` in its `completed` event payload.** This is not specific to Domain 8 — it's universal across the entire test run.

### Why it happened

The `kanban_complete` tool has two result-capturing parameters:
1. `summary` (preferred) — stored on `task_runs.summary`, surfaced to downstream workers
2. `result` (legacy) — stored on `tasks.result`, only used as a fallback in `build_worker_context`

The tool description explicitly tells workers:
> "Short result log line (legacy field, maps to task.result). Use `summary` instead when possible."

Workers consistently call `kanban_complete` with `summary=...` but **never** pass `result=...`. This means:
- `task_runs.summary` is populated ✅
- `tasks.result` stays NULL ❌

### Is this actually a bug?

**Mostly no, partially yes.**

For **child task → parent task handoff**: NOT a bug. `build_worker_context()` prefers `run.summary` over `task.result`, so the synthesis task WOULD receive the domain results via summary. The data flows correctly through the run-level summary.

For **direct inspection of `tasks.result`** (e.g., `hermes kanban show <id>`, dashboard, external queries): YES, this is a gap. Anyone querying `tasks.result` sees NULL, which looks like the task produced no output. The data exists only in `task_runs.summary`.

For **the original observation "Domain 8 result=None"**: This was the checkpoint observer querying `tasks.result` and seeing NULL. The actual worker output IS captured in `run.summary` = "Unable to query Knowledge Skill API - no tool available for HTTP requests." So the result was not truly None — it was just in the wrong field for the observer's query.

### The deeper problem with Domain 8

Domain 8 "completed" but its summary is a **failure message**, not a result:
> "Unable to query Knowledge Skill API - no tool available for HTTP requests. Task blocked pending API access method."

The worker called `kanban_block` (which transitioned to `done` via the blocked path), not `kanban_complete` with actual data. It produced no vault notes — just an error report. This is semantically wrong: the task is marked `done` but the work was not done.

Looking at run 137: `status=done, outcome=completed, summary="Unable to query Knowledge Skill API..."`. The run outcome says `completed` but the content is a failure. The worker should have called `kanban_block` (which would have left it in `blocked` status), not `kanban_complete`.

Wait — checking the run data more carefully: run 137 has `status=done` and `outcome=completed`. But the summary says "Task blocked pending API access method." This suggests the worker called `kanban_complete` with a failure summary instead of calling `kanban_block`. The task transitioned to `done` with a failure message as its summary.

---

## 5. Why 3 Domains Failed (6, 7, 9)

All three exhausted their iteration budget (100/100). From the run history:

- **Domain 6** (`t_f5b51041`): 3 runs — blocked (no HTTP tool), timed_out (100 iters), gave_up (100 iters)
- **Domain 7** (`t_7deb2ffb`): 3 runs — blocked (no HTTP tool), crashed (pid not alive), gave_up (100 iters)
- **Domain 9** (`t_a797e157`): 3 runs — blocked (no HTTP tool), timed_out (100 iters), gave_up (100 iters)

The workers couldn't use the Knowledge Skill API (no HTTP client tool) and couldn't figure out the filesystem approach within 100 iterations. The 5 that succeeded all fell back to filesystem `stat`/`ls` — but 3 couldn't find that path.

---

## 6. Other Findings

### No task_links between parent and children for the root

The decomposer creates links in two directions:
1. **Sibling dependencies**: `task_links (parent_id=sibling, child_id=dependent_sibling)` — for the synthesis task waiting on domain tasks
2. **Root waits for all**: `task_links (parent_id=each_child, child_id=root)` — root is a child of every leaf

The root `t_4accb9ae` has NO outgoing links (is not a parent of anything). It IS a child of `t_926395aa` (synthesis). This is by design — the root wakes when synthesis completes.

### Initial `coder` profile dispatch was wasteful

All 9 tasks were initially assigned to `coder` and crashed 3 times each (27 crashed runs total) before manual reclaim. The `coder` profile workers exit cleanly without calling kanban terminal tools. This suggests the `coder` profile either:
- Lacks the `kanban_complete`/`kanban_block` tools in its toolset, or
- Has a system prompt that doesn't instruct workers to use them

### Assignee mismatch

Tasks were created with `assignee=worker` by the decomposer, but initially dispatched with `profile=coder`. This means the dispatcher used the `coder` profile instead of the `worker` profile the decomposer assigned. This was likely a manual override or a dispatcher routing issue.

---

## 7. Recommended Fixes

### Fix 1: Workers should pass `result` as well as `summary` to `kanban_complete`

**Problem:** `tasks.result` is always NULL because workers only pass `summary`.

**Options:**
- **(a) Deprecate `tasks.result` entirely** — make `run.summary` the canonical result. Update all queries, dashboard, and tooling to read from `task_runs.summary`. This is the cleanest fix since `build_worker_context` already prefers `run.summary`.
- **(b) Auto-populate `tasks.result` from `summary`** — in `complete_task()`, when `result` is None but `summary` is provided, set `result = summary[:200]` (or full summary). This preserves backward compat for anything reading `tasks.result`.
- **(c) Update worker instructions** — tell workers to pass both `summary` and `result`. Hacky and fragile.

**Recommendation:** **(b)** — auto-populate `tasks.result` from `summary` when `result` is omitted. One-line change in `complete_task()`, immediate effect, no worker changes needed.

### Fix 2: Workers need an HTTP client tool

**Problem:** Workers can't call the Knowledge Skill API because they have no HTTP client tool. 5/9 workers worked around this by using filesystem `stat`/`ls`, but 3/9 couldn't figure it out and exhausted their iteration budget.

**Fix:** Add an `http_get`/`http_post` tool to the worker toolset, or remove the Knowledge Skill API requirement from task bodies and replace with explicit filesystem instructions.

### Fix 3: `coder` profile workers don't call `kanban_complete`

**Problem:** The initial dispatch with `coder` profile produced 27 protocol violations — workers exited cleanly without calling any terminal kanban tool.

**Fix:** Audit the `coder` profile's toolset and system prompt. Ensure `kanban_complete` and `kanban_block` are in the tool list and the prompt instructs workers to call one of them before exiting.

### Fix 4: Failed work marked as `done` instead of `blocked`

**Problem:** Domain 8 "completed" with a failure summary. The worker should have called `kanban_block` (staying in `blocked` status) instead of `kanban_complete` (transitioning to `done`).

**Fix:** Either:
- Update worker instructions to distinguish "I finished the work" (→ `kanban_complete`) from "I can't do this" (→ `kanban_block`)
- Add a validation check in `kanban_complete` that scans the summary for failure indicators ("unable to", "cannot", "no tool available") and suggests `kanban_block` instead

### Fix 5: Iteration budget exhaustion should transition to `blocked`, not stay in `todo`

**Problem:** Domains 6, 7, 9 exhausted 100 iterations and ended in `blocked` status with `consecutive_failures=2`. But the synthesis task is stuck in `todo` because its parents (the blocked domains) will never reach `done`.

**Fix:** When a task hits `gave_up`, either:
- Auto-block it with a clear `block_kind` so the orchestrator knows it needs intervention
- Send a notification to the root task's orchestrator so they can decide to re-decompose, skip, or manually resolve

---

## 8. Task Graph Summary

```
t_4accb9ae (root: "Audit vault domains")
  ↓ decomposed into
  ├── t_0e446123 (Domain 1) → done ✅ (39 notes, filesystem stat)
  ├── t_932dc4a5 (Domain 2) → done ✅ (45 notes, API + filesystem)
  ├── t_830fcf75 (Domain 3) → done ✅ (50 notes, filesystem stat)
  ├── t_b7814b50 (Domain 4) → done ✅ (6 notes, API + filesystem)
  ├── t_25c0a9ce (Domain 5) → done ✅ (53 notes, filesystem listing)
  ├── t_f5b51041 (Domain 6) → blocked ❌ (gave_up, 100 iterations)
  ├── t_7deb2ffb (Domain 7) → blocked ❌ (gave_up, 100 iterations)
  ├── t_0f2b003d (Domain 8) → done ⚠️ (false success — failure summary)
  ├── t_a797e157 (Domain 9) → blocked ❌ (gave_up, 100 iterations)
  └── t_926395aa (synthesis) → todo (waiting on all 9 domains)
       ↓
       t_4accb9ae (root, waiting on synthesis)
```

**Final state:** 5/9 domains done, 3/9 blocked, 1/9 false-done. Synthesis never ran. Root never woke. Test stalled.