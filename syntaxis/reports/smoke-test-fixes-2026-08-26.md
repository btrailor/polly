# Hermes Smoke Test Fix Plan — 2026-08-26

> Context: Aug 24 smoke test ran 70 minutes with 0/9 workers completing. Prompt bloat (28K/22K system prompts for trivial tasks), infrastructure issues (exec timeouts, Telegram polling conflicts, missing Codex auth), and incorrect delegation commands caused systemic failure.

---

## 1. Prompt Bloat — Worker Profile Has 80+ Skills Loaded

### Root cause

The `worker` profile inherits **all** skills from `~/.hermes/skills/` (the global skills directory) with zero filtering. The `.skills_prompt_snapshot.json` for worker is **47,952 bytes** vs main's **19,101 bytes**. The `hermes prompt-size --profile worker` command confirms:

- System prompt total: **27,173 B** (26.5 KB) — for a trivial task
- Skills index: **8,024 B** (7.8 KB) — 80+ skill entries in the index
- Tool schemas: **26,867 B** (26.2 KB) — 13 tools, including `skills` and `web` toolsets that a worker doesn't need
- Total fixed prompt cost: **~54 KB** before the worker sees its task

The worker profile has `skills: disabled: []` (nothing disabled) and loads skills from 14 category directories (apple, autonomous-ai-agents, creative, devops, email, github, media, mlops, note-taking, productivity, research, smart-home, social-media, software-development).

By contrast, main profile has 30 skills (19 KB snapshot) and only loads toolsets: `hermes-cli`, `polly_vault`, `polly_web` on CLI; `hermes-telegram`, `polly_vault`, `polly_web` on Telegram. No `skills` or `web` toolset.

### Concrete fix

**A. Strip the worker's skill list to only what it needs.** A worker executing delegated kanban tasks needs at most: `polly-vault` (vault access), `polly-web` (web search), and any task-specific skill passed via `--skill` on `hermes kanban create`. Disable everything else in the worker config:

```yaml
# ~/.hermes/profiles/worker/config.yaml
skills:
  disabled:
    - apple-notes
    - apple-reminders
    - findmy
    - imessage
    - claude-code
    - codex
    - computer-use
    - opencode
    - architecture-diagram
    - ascii-art
    - ascii-video
    - baoyu-infographic
    - claude-design
    - comfyui
    - design-md
    - excalidraw
    - humanizer
    - manim-video
    - p5js
    - popular-web-designs
    - pretext
    - sketch
    - songwriting-and-ai-music
    - touchdesigner-mcp
    - email-inbox-triage
    - himalaya
    - codebase-inspection
    - github-auth
    - github-code-review
    - github-issue-to-pr
    - github-issues
    - github-pr-workflow
    - github-repo-management
    - gif-search
    - songsee
    - youtube-content
    - evaluating-llms-harness
    - weights-and-biases
    - huggingface-hub
    - llama-cpp
    - serving-llms-vllm
    - airtable
    - box
    - document-to-action-items
    - docx
    - google-workspace
    - maps
    - meeting-action-items
    - nano-pdf
    - notion
    - ocr-and-documents
    - pdf
    - powerpoint
    - product-price-monitor
    - session-librarian
    - teams-meeting-pipeline
    - weekly-review-planning
    - xlsx
    - arxiv
    - blocked-page-recovery
    - blogwatcher
    - competitor-news-monitor
    - grounded-citations
    - llm-wiki
    - research-paper-writing
    - openhue
    - xurl
    - dogfood
    - hermes-agent-skill-authoring
    - inspecting-hermes-desktop-dom
    - node-inspect-debugger
    - plan
    - python-debugpy
    - requesting-code-review
    - simplify-code
    - spike
    - systematic-debugging
    - test-driven-development
    - merge-reconciler
    - sdlc-review
    - obsidian
    - codemap
    - hermes-agent
```

This leaves only the skills that a worker might legitimately need from `--skill` injection. The skills index drops from ~8 KB to near zero.

**B. Remove the `skills` and `web` toolsets from the worker's CLI platform_toolsets.** The worker doesn't need to browse skills at runtime or do web searches for delegated tasks:

```yaml
# ~/.hermes/profiles/worker/config.yaml
platform_toolsets:
  cli:
    - kanban
    - file
    - terminal
    - memory
    - clarify
    - polly_vault
    - polly_web
  # Remove: skills, web
```

This drops tool schemas from 26,867 B (13 tools) to ~20 KB (10 tools).

**C. Optional: Create a `smoke-test-worker` profile with a minimal SOUL.md and zero skills.** For smoke tests specifically, a dedicated profile with only `kanban`, `file`, `terminal` toolsets and no skills directory is the cleanest approach:

```bash
mkdir -p ~/.hermes/profiles/smoke-worker
cat > ~/.hermes/profiles/smoke-worker/SOUL.md << 'EOF'
# Smoke Test Worker
Execute the delegated task. Be concise. Report results.
EOF
cat > ~/.hermes/profiles/smoke-worker/config.yaml << 'EOF'
model:
  default: muse-glimmer-30b
  provider: custom
  base_url: http://127.0.0.1:4211/v1
  api_key: local-no-key-required
  context_length: 65536
agent:
  max_turns: 50
  reasoning_effort: low
terminal:
  timeout: 120
platform_toolsets:
  cli:
    - kanban
    - file
    - terminal
    - memory
skills:
  disabled: []
auxiliary:
  provider: custom
  model: muse-glimmer-30b
  base_url: http://127.0.0.1:4211/v1
  api_key: local-no-key-required
  reasoning_effort: low
  free_only: true
  kanban_decomposer:
    provider: custom
    model: muse-glimmer-30b
    base_url: http://127.0.0.1:4211/v1
    api_key: local-no-key-required
    timeout: 120
EOF
```

### Verification

```bash
# After applying the skill disable list:
hermes prompt-size --profile worker
# Expect: system prompt total < 12 KB, skills index < 500 B, tool schemas < 22 KB
```

---

## 2. `hermes chat -q` ≠ Delegation — Correct Command for Swarm Tests

### Root cause

`hermes chat -q "task"` sends a prompt directly to the model — it does **not** create a kanban task. The auto-decompose dispatcher only fires on tasks in the `triage` column of the kanban board. The smoke test used `hermes chat -q` (or equivalent inline commands) which bypassed the kanban entirely, so workers were never dispatched through the proper lifecycle.

### Correct commands

**For single delegated tasks (recommended for smoke tests):**

```bash
# Create a task assigned to the worker profile, in triage for auto-decompose
hermes kanban create "Smoke test: list 3 vault domains" \
  --assignee worker \
  --body "Query the vault API for the list of domains and return the first 3." \
  --triage

# Or create directly in todo (skip triage/specifier if the task is already specified):
hermes kanban create "Smoke test: list 3 vault domains" \
  --assignee worker \
  --body "Query the vault API at http://127.0.0.1:4201 for the list of domains and return the first 3."

# Then dispatch to spawn the worker:
hermes kanban dispatch
```

**For swarm tests (parallel workers → verifier → synthesizer):**

```bash
hermes kanban swarm "Smoke test: write a haiku about autumn" \
  --worker "writer:Draft a haiku about autumn" \
  --worker "writer:Draft a haiku about autumn (alternate style)" \
  --worker "writer:Draft a haiku about autumn (third style)" \
  --verifier "main:Verify all haikus follow 5-7-5 syllable pattern" \
  --synthesizer "main:Pick the best haiku and explain why"
```

This creates a root card with linked child cards for each worker, a verifier, and a synthesizer. The dispatcher handles claiming and spawning.

**For decomposed tasks (auto-decompose):**

```bash
# Create in triage — the decomposer (running on the gateway) will:
# 1. Call the specifier to flesh out the task spec
# 2. Promote to todo
# 3. Auto-decompose into child tasks (up to auto_decompose_per_tick=3)
hermes kanban create "Audit vault domains" \
  --assignee worker \
  --triage \
  --body "List all vault domains and count notes in each."
```

The decomposer runs as part of the gateway (not a separate daemon). Ensure the gateway is running:

```bash
hermes gateway status
# Or start it:
hermes gateway start
```

### Verification

```bash
# After creating a task:
hermes kanban list --status triage
hermes kanban list --status todo
# After dispatch:
hermes kanban list --status running
# Watch a specific task:
hermes kanban show <task_id>
```

---

## 3. Exec Timeouts — 45 Fires Across 3 Sessions

### Root cause

Local model invocations (via `muse-glimmer-30b` at `http://127.0.0.1:4211/v1`) take longer than the default exec timeout. When multiple workers fire simultaneously, the local model server queues requests, causing cascading timeouts. The `exec` tool's default timeout (varies by context) is too short for local model inference, especially under load.

### Concrete fix

**A. Serialize worker dispatches.** Don't fire 9 workers simultaneously against a single local model. The `hermes kanban dispatch --max 2` flag limits spawns per pass:

```bash
hermes kanban dispatch --max 2
```

**B. Increase per-task runtime caps.** The `--max-runtime` flag on `hermes kanban create` controls how long a worker can run before being SIGTERM'd:

```bash
hermes kanban create "Task title" --assignee worker --max-runtime 10m
```

**C. Increase terminal timeout in worker config.** The worker's `terminal.timeout` is 120s — increase to 300s for tasks that involve model inference:

```yaml
# ~/.hermes/profiles/worker/config.yaml
terminal:
  timeout: 300
```

**D. For OpenClaw-side exec calls targeting Hermes:**
- Use `timeout: 120` minimum for any `hermes` command
- For `hermes kanban dispatch` or model-touching commands, use `timeout: 300`
- Never use `background: true` for open-ended Hermes commands — they need foreground completion

### Verification

```bash
# Create a single test task with generous runtime:
hermes kanban create "Test task" --assignee worker --max-runtime 10m --body "Do X"
hermes kanban dispatch --max 1
# Watch for completion:
hermes kanban list --status running
```

---

## 4. Telegram Polling Conflicts — 9 Fires

### Root cause

**Multiple Hermes gateways are running simultaneously**, all with Telegram bot polling enabled:

1. **Root `~/.hermes/` gateway** (pid 69227, started Tue 06AM) — Telegram state: `disconnected` (was likely polling during the smoke test)
2. **Main profile gateway** (pid 10411) — Telegram state: `connected`, `needs_attention: true`, `retrying_since: 2026-08-19`
3. **Worker profile gateway** (pid 61473) — Telegram state: `disconnected`
4. **6 other profile gateways** (coder, writer, norns, ops, researcher, creative) — all running

Telegram's `getUpdates` long-poll is exclusive — only one connection per bot token can poll at a time. When multiple gateways use the same bot token, they fight over `getUpdates`, causing 409 Conflict errors.

The archived `telegram` profile (`_archived_telegram_20260824`) no longer has a running gateway, but the root `~/.hermes/` gateway (pid 69227) is still alive and was likely polling Telegram with the same bot token as the main profile.

### Concrete fix

**A. Kill the root `~/.hermes/` gateway.** It's running without a profile and serves no purpose — all real work goes through profile-specific gateways:

```bash
kill 69227
# Verify it's gone:
ps -p 69227
```

**B. Ensure only the `main` profile polls Telegram.** Other profiles should not have Telegram configured. Verify:

```bash
# Check each profile's config for telegram toolsets
for p in ~/.hermes/profiles/*/config.yaml; do
  echo "=== $p ==="
  grep -A5 'telegram' "$p" 2>/dev/null || echo "(no telegram config)"
done
```

**C. Disable Telegram polling on the worker profile.** The worker's `config.yaml` already has `telegram: []` (empty toolsets), which is correct. But verify the worker gateway isn't trying to poll Telegram by checking its gateway state:

```bash
cat ~/.hermes/profiles/worker/gateway_state.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('platforms',{}).get('telegram',{}).get('state','none'))"
# Should print: disconnected
```

**D. For smoke tests: don't start the worker gateway at all.** Worker profiles don't need a gateway for kanban dispatch — the dispatcher spawns `hermes chat` CLI sessions, not gateway-connected sessions. Stop the worker gateway:

```bash
# Stop the worker gateway
hermes --profile worker gateway stop 2>/dev/null || kill 61473
```

### Verification

```bash
# After killing the root gateway and worker gateway:
ps aux | grep "hermes.*gateway" | grep -v grep
# Should show only: main, coder, writer, norns, ops, researcher, creative gateways
# None of the non-main profiles should have telegram in their config
```

---

## 5. Python Tracebacks from Ad-Hoc Exec Scripts — 9 Fires

### Root cause

Smoke test subagents wrote ad-hoc Python scripts inline via `exec` (e.g., parsing JSON, querying APIs) with bare `except Exception:` blocks that swallowed error context and produced unhelpful tracebacks. No committed wrapper scripts existed for common operations (vault API queries, kanban inspection, prompt-size measurement).

### Concrete fix

**A. Create committed wrapper scripts for common smoke test operations:**

```bash
mkdir -p ~/.openclaw/workspace/scripts/hermes-smoke
```

Write the following scripts:

**`scripts/hermes-smoke/vault-query.sh`** — query the vault API with error handling:
```bash
#!/bin/zsh
export PATH="/opt/homebrew/bin:$PATH"
# Query the Knowledge Skill API
QUERY="$1"
TOP_K="${2:-5}"
API_URL="http://127.0.0.1:4201"

# Health check
if ! curl -sf "${API_URL}/health" >/dev/null 2>&1; then
  echo "ERROR: Knowledge Skill API at ${API_URL} is not responding"
  exit 1
fi

# Search
curl -sf "${API_URL}/search" \
  -H "Content-Type: application/json" \
  -d "{\"query\": \"${QUERY}\", \"top_k\": ${TOP_K}}" | python3 -m json.tool
```

**`scripts/hermes-smoke/kanban-create-task.sh`** — create a kanban task with proper error handling:
```bash
#!/bin/zsh
export PATH="/opt/homebrew/bin:$PATH"
TITLE="$1"
ASSIGNEE="${2:-worker}"
BODY="${3:-No body provided}"
MAX_RUNTIME="${4:-10m}"

if [ -z "$TITLE" ]; then
  echo "Usage: $0 <title> [assignee] [body] [max-runtime]"
  exit 1
fi

hermes kanban create "$TITLE" \
  --assignee "$ASSIGNEE" \
  --body "$BODY" \
  --max-runtime "$MAX_RUNTIME" \
  --json 2>&1
```

**`scripts/hermes-smoke/prompt-size-check.sh`** — measure prompt size for a profile:
```bash
#!/bin/zsh
export PATH="/opt/homebrew/bin:$PATH"
PROFILE="${1:-main}"
hermes prompt-size --profile "$PROFILE" 2>&1 || echo "ERROR: prompt-size failed for profile $PROFILE"
```

**B. Subagents should use `exec` to run these scripts, not write inline Python.** Update the smoke test procedure to reference these scripts.

### Verification

```bash
chmod +x ~/.openclaw/workspace/scripts/hermes-smoke/*.sh
~/.openclaw/workspace/scripts/hermes-smoke/vault-query.sh "test query" 2
~/.openclaw/workspace/scripts/hermes-smoke/kanban-create-task.sh "Test task" worker "Test body" 5m
~/.openclaw/workspace/scripts/hermes-smoke/prompt-size-check.sh worker
```

---

## 6. Codex Credentials Missing — 5 Fires

### Root cause

The `codex` skill is loaded in the worker profile but `codex` CLI is not installed (`which codex` returns "not found") and Codex auth is not configured (`hermes auth status codex` returns "logged out"). When a worker or subagent tries to use the codex skill, it fails with "No Codex credentials stored."

This is a red harring for smoke tests — the smoke test tasks (list vault domains, write haikus) don't need Codex. The error fires because the skill is loaded in the worker's prompt, so the worker sometimes tries to use it.

### Concrete fix

**A. Disable the codex skill in the worker profile** (already covered by the skill disable list in §1):

```yaml
# ~/.hermes/profiles/worker/config.yaml
skills:
  disabled:
    - codex
    - claude-code
    - opencode
    # ... (see full list in §1)
```

**B. If Codex is needed later, install and authenticate:**

```bash
npm install -g @openai/codex
hermes auth add openai-codex
# Follow the OAuth flow
```

**C. For any profile that needs Codex (e.g., `coder`), verify auth before running:**

```bash
hermes auth status codex
# If "logged out", run:
hermes auth add codex
```

### Verification

```bash
# After disabling the skill:
hermes prompt-size --profile worker | grep -i codex
# Should not appear in the skills index
```

---

## 7. Report Path Not Found — 14 Attempts

### Root cause

The `main` agent kept trying to read `workspace/reports/hermes-smoke-test-fixes_2026-08-24.md` (note the underscore separator) but the file was never created — the subagent that was supposed to write it either timed out or failed. The path was constructed from a naming convention assumption, not from an actual file creation. 14 attempts to read a nonexistent file wasted context budget.

### Concrete fix

**A. Use canonical report paths.** All smoke test reports go to:

```
~/.openclaw/workspace/syntaxis/reports/smoke-test-fixes-YYYY-MM-DD.md
```

Using hyphens, not underscores, and under `syntaxis/reports/` (the existing reports directory).

**B. Existence guard before reading.** Any agent reading a report should check existence first:

```bash
REPORT_PATH="$HOME/.openclaw/workspace/syntaxis/reports/smoke-test-fixes-2026-08-24.md"
if [ ! -f "$REPORT_PATH" ]; then
  echo "Report not found at $REPORT_PATH — subagent may have failed to write it."
  # Do not retry 14 times. Report the missing file and move on.
fi
```

**C. Subagents must write the report file as their first action**, not their last. If the subagent times out, the partial report is still on disk. The subagent should:
1. Create the file with a header
2. Write each section as it's completed
3. Never hold the full report in memory

### Verification

```bash
# After a smoke test subagent completes:
ls -la ~/.openclaw/workspace/syntaxis/reports/smoke-test-fixes-*.md
# File should exist and be non-empty
wc -l ~/.openclaw/workspace/syntaxis/reports/smoke-test-fixes-*.md
```

---

## 8. `hermes kanban swarm` — Correct Usage for Swarm Smoke Tests

### Root cause

The smoke test tried to use `hermes chat -q` or inline model invocations to simulate swarm behavior, but the actual swarm command (`hermes kanban swarm`) was never used. This meant no kanban cards were created, no dispatcher was triggered, and workers were never spawned through the proper lifecycle.

### Correct usage

```bash
# Swarm: parallel workers → verifier → synthesizer
hermes kanban swarm "Write a haiku about autumn" \
  --worker "writer:Draft haiku about autumn" \
  --worker "writer:Draft haiku about autumn (alt)" \
  --worker "writer:Draft haiku about autumn (third)" \
  --verifier "main:Check 5-7-5 pattern for all haikus" \
  --synthesizer "main:Pick the best haiku"

# The swarm command creates:
# 1. A root card with the swarm goal
# 2. Worker child cards (assigned to the specified profiles)
# 3. A verifier card (depends on all workers)
# 4. A synthesizer card (depends on the verifier)
# The dispatcher handles spawning as dependencies resolve.
```

For simpler smoke tests (single worker, no swarm):

```bash
# Single task with explicit assignee
hermes kanban create "List 3 vault domains" \
  --assignee worker \
  --body "Query http://127.0.0.1:4201/search for vault domains. Return top 3."

# Dispatch to start the worker
hermes kanban dispatch --max 1
```

### Verification

```bash
# After swarm creation:
hermes kanban list --status todo
# Should show worker cards + verifier + synthesizer (all in todo, waiting for dispatch)

# After dispatch:
hermes kanban dispatch --max 2
hermes kanban list --status running
# Should show 2 worker cards running

# Monitor completion:
hermes kanban watch
# Or check stats:
hermes kanban stats
```

---

## Summary — Pre-Flight Checklist for Next Smoke Test

Before running the next smoke test, execute these fixes in order:

1. **Kill the root `~/.hermes/` gateway** (pid 69227) — eliminates Telegram polling conflict
2. **Stop the worker gateway** (pid 61473) — workers don't need a gateway for kanban dispatch
3. **Apply the worker skill disable list** in `~/.hermes/profiles/worker/config.yaml` — drops prompt from 27 KB to ~12 KB
4. **Remove `skills` and `web` from worker's `platform_toolsets.cli`** — drops tool schemas from 26 KB to ~20 KB
5. **Increase worker `terminal.timeout` to 300** — prevents timeouts on local model inference
6. **Create the committed wrapper scripts** in `scripts/hermes-smoke/`
7. **Verify `hermes prompt-size --profile worker` < 15 KB system prompt** before starting the test
8. **Use `hermes kanban create` or `hermes kanban swarm` for all task creation** — never `hermes chat -q` for delegation
9. **Use `hermes kanban dispatch --max 2`** to serialize worker spawns — never fire 9 workers at once against a local model
10. **Verify the report path exists** before reading it — don't retry 14 times on a missing file

### Expected prompt sizes after fixes

| Profile | Before | After | Reduction |
|---------|--------|-------|-----------|
| worker system prompt | 27,173 B | ~10,000 B | -63% |
| worker tool schemas | 26,867 B | ~20,000 B | -26% |
| worker total fixed | ~54 KB | ~30 KB | -44% |

### Single-worker smoke test command (minimal)

```bash
# 1. Create the task
hermes kanban create "List 3 vault domains" \
  --assignee worker \
  --body "Query the Knowledge Skill API at http://127.0.0.1:4201/search with {\"query\": \"vault domains\", \"top_k\": 3}. Return the 3 domain names." \
  --max-runtime 5m

# 2. Dispatch
hermes kanban dispatch --max 1

# 3. Monitor
hermes kanban watch

# 4. Verify
hermes kanban list --status done
hermes kanban show <task_id>
```

---

## Investigation Notes

### Hermes directory structure (`~/.hermes/`)

- `config.yaml` — global config (model, terminal, compression, platform_toolsets, plugins)
- `profiles/` — per-profile directories (main, worker, coder, writer, norns, ops, researcher, creative, _archived_telegram_20260824)
- `profiles/main/` — main orchestrator profile (30 skills, 19 KB snapshot, SOUL.md with routing/handoff protocol)
- `profiles/worker/` — worker profile (80+ skills, 47 KB snapshot, minimal SOUL.md, 9 toolsets including `skills` and `web`)
- `kanban.db` — SQLite kanban database (491 KB, 78 archived + 3 blocked + 14 done + 2 todo tasks)
- `hermes-agent/` — Hermes source code (Python, venv-based)
- `.skills_prompt_snapshot.json` — global skills snapshot (47 KB, same as worker — worker inherits global skills)

### Auth state

| Provider | Status |
|----------|--------|
| ollama-cloud | logged in |
| gemini | logged in (GOOGLE_API_KEY env) |
| copilot (GitHub) | logged in (gh auth token) |
| openrouter | **logged out** |
| chutes | **logged out** |
| nous | **logged out** |
| codex | **logged out** |

`codex` CLI is not installed (`which codex` → not found). The `codex` skill in the worker profile references OpenAI's Codex CLI, which requires separate installation and auth.

### Running gateways (as of 2026-08-26 20:32 EDT)

| PID | Profile | Telegram State | Notes |
|-----|---------|----------------|-------|
| 69227 | (root, no profile) | disconnected | **Kill this** — serves no purpose |
| 10411 | main | connected (needs_attention) | Keep — main Telegram interface |
| 56157 | writer | (not configured) | Keep |
| 76801 | coder | (not configured) | Keep |
| 76815 | creative | (not configured) | Keep |
| 76829 | researcher | (not configured) | Keep |
| 76843 | ops | (not configured) | Keep |
| 76858 | norns | (not configured) | Keep |
| 61473 | worker | disconnected | **Stop for smoke tests** — not needed |

### Kanban board state

- Board: `default` (the only board)
- 78 archived tasks (previous smoke tests and experiments)
- 3 blocked tasks (smoke test worker tasks from Aug 24 — "Retrieve notes for Domain 6/7/9")
- 14 done tasks (completed smoke tests from Aug 22-24)
- 2 todo tasks (coder-assigned "Audit vault domains" tasks)
- 0 triage tasks

### Key command reference

```bash
# Create a task
hermes kanban create "Title" --assignee worker --body "..." --triage

# Swarm
hermes kanban swarm "Goal" --worker "profile:Title" --verifier "profile:Title" --synthesizer "profile:Title"

# Dispatch (spawn ready workers)
hermes kanban dispatch --max 2

# List by status
hermes kanban list --status todo
hermes kanban list --status running
hermes kanban list --status blocked

# Show a task
hermes kanban show <task_id>

# Watch live events
hermes kanban watch

# Stats
hermes kanban stats

# Prompt size check
hermes prompt-size --profile worker

# Auth status
hermes auth status <provider>
hermes auth list
```