# Hermes smoke-worker Prompt Size Investigation

**Date:** 2026-08-27
**Profile:** smoke-worker (`~/.hermes/profiles/smoke-worker/`)
**Goal:** Identify and reduce system prompt from 15.6 KB to under 5 KB

## Summary

The system prompt was reduced from **15,881 B (15.5 KB)** to **4,452 B (4.3 KB)** — under the 5 KB target with 668 bytes of margin. This required two classes of changes:

1. **config.yaml changes** to disable Hermes default guidance scaffolding (stable tier)
2. **`.env` file** to skip AGENTS.md injection from the working directory (context tier)

**Important caveat:** `hermes prompt-size` does NOT reflect the `.env` change because its `_build_inspection_agent` function constructs the agent directly without reading `HERMES_IGNORE_RULES`. The real-session prompt will be 4,452 B, but `prompt-size` will still report 10,679 B (stable 3,910 + context 6,663 + volatile 102).

## Before / After

### Original (from `hermes prompt-size --profile smoke-worker --json`)

| Tier | Bytes | KB |
|------|-------|-----|
| Stable (identity/guidance/skills) | 7,347 | 7.2 KB |
| Context (AGENTS.md/cwd files) | 8,428 | 8.2 KB |
| Volatile (memory/profile/timestamp) | 102 | 0.1 KB |
| **System prompt total** | **15,881** | **15.5 KB** |
| Tool schemas (7 tools) | 15,170 | 14.8 KB |

### After config.yaml + .env changes (simulated real-session)

| Tier | Bytes | KB |
|------|-------|-----|
| Stable (identity/guidance/skills) | 4,348 | 4.2 KB |
| Context (AGENTS.md/cwd files) | 0 | 0.0 KB |
| Volatile (memory/profile/timestamp) | 102 | 0.1 KB |
| **System prompt total** | **4,452** | **4.3 KB** |
| Tool schemas (7 tools) | 15,170 | 14.8 KB (unchanged) |

### After config.yaml changes only (what `prompt-size` reports)

| Tier | Bytes | KB |
|------|-------|-----|
| Stable (identity/guidance/skills) | 3,910 | 3.8 KB |
| Context (AGENTS.md/cwd files) | 6,663 | 6.5 KB |
| Volatile (memory/profile/timestamp) | 102 | 0.1 KB |
| **System prompt total** | **10,679** | **10.4 KB** |

## What Was in the Original 7.3 KB Stable Tier

The stable tier is built from hardcoded blocks in `agent/prompt_builder.py` assembled by `agent/system_prompt.py`. Each block is gated by config flags or tool availability. Here's the full breakdown:

| Block | Bytes | Config Gate | Disables |
|-------|-------|-------------|----------|
| SOUL.md (smoke-worker) | 75 | `skip_context_files=False` (default) | HERMES_IGNORE_RULES=1 replaces with DEFAULT_AGENT_IDENTITY (513 B) |
| DEFAULT_AGENT_IDENTITY | 513 | Fallback when SOUL.md not loaded | (replaces SOUL.md) |
| HERMES_AGENT_HELP_GUIDANCE | 560 | Always injected (no config gate) | **Cannot disable via config** |
| TASK_COMPLETION_GUIDANCE | 769 | `agent.task_completion_guidance` (default true) | Set to `false` |
| PARALLEL_TOOL_CALL_GUIDANCE | 618 | `agent.parallel_tool_call_guidance` (default true) | Set to `false` |
| MEMORY_GUIDANCE | 1,426 | `memory` tool in toolset | Only removed by dropping `memory` toolset |
| STEER_CHANNEL_NOTE | 1,091 | Any tools loaded (no config gate) | **Cannot disable via config** |
| PLATFORM_HINTS['cli'] | 950 | Platform is 'cli' (no config gate) | Override via `platform_hints.cli.replace` |
| Active profile hint | ~593 | Always injected (no config gate) | **Cannot disable via config** |
| Environment probe | ~158 | `agent.environment_probe` (default true) | Set to `false` |
| Coding context parts | ~1,766 | `agent.coding_context` (default 'auto') | Set to `false` |
| Bot mode protocol | 0 | `agent.bot_mode_protocol` (default true) | Set to `false` (was 0 for this profile) |
| Separators (\n\n) | ~24 | — | — |
| **Total (measured)** | **7,347** | | |

## What Was in the 8.4 KB Context Tier

The entire context tier was from **AGENTS.md** in the working directory (`~/.openclaw/workspace/AGENTS.md`, 6,553 bytes). Hermes auto-discovers context files (AGENTS.md, .cursorrules, CLAUDE.md, SOUL.md) from the cwd and injects them into the system prompt.

The file is loaded by `build_context_files_prompt()` in `run_agent.py`, gated by `agent.skip_context_files`. When `HERMES_IGNORE_RULES=1` is set (via CLI flag `--ignore-rules` or the `.env` file), `skip_context_files=True` and the entire context tier is skipped.

The context tier was 8,428 B originally but dropped to 6,663 B after disabling `coding_context` (the coding workspace snapshot is part of the context tier).

## Changes Applied

### 1. `~/.hermes/profiles/smoke-worker/config.yaml`

```yaml
agent:
  max_turns: 50
  reasoning_effort: low
  task_completion_guidance: false      # -769 B
  parallel_tool_call_guidance: false   # -618 B
  environment_probe: false            # -158 B
  bot_mode_protocol: false             # (0 B for this profile)
  verify_guidance: false               # (0 B — verify_guidance block not in stable tier?)
  coding_context: 'false'             # -1766 B (coding_prefix + workspace snapshot)
```

```yaml
platform_hints:
  cli:
    replace: '.'                       # -949 B (replaces 950 B CLI hint with 1 B)
    append: ''
```

### 2. `~/.hermes/profiles/smoke-worker/.env` (new file)

```
HERMES_IGNORE_RULES=1
```

This env var is read by `cli.py` (line 5157) and sets `skip_context_files=True` on the AIAgent constructor, which:
- Skips AGENTS.md injection from the cwd (-6,663 B)
- Skips SOUL.md loading (replaced by DEFAULT_AGENT_IDENTITY, net +438 B)
- Skips memory loading (no effect — memory store was already empty)

## What Cannot Be Disabled via config.yaml

These blocks have no config gate and are always injected when tools are loaded:

| Block | Bytes | Why It's There |
|-------|-------|----------------|
| HERMES_AGENT_HELP_GUIDANCE | 560 | Points to Hermes docs/skills for self-help |
| STEER_CHANNEL_NOTE | 1,091 | Tells the model about mid-turn user steering markers |
| Active profile hint | ~593 | Tells the model which Hermes profile it's running under |
| DEFAULT_AGENT_IDENTITY | 513 | Fallback identity when SOUL.md is skipped |
| MEMORY_GUIDANCE | 1,426 | Memory tool usage guidance (only when `memory` toolset is loaded) |

To remove MEMORY_GUIDANCE (1,426 B), the `memory` toolset would need to be dropped from `platform_toolsets.cli`. However, this would also remove the memory tool from the worker.

To remove STEER_CHANNEL_NOTE (1,091 B), a code change would be needed — there's no config gate.

## Remaining Stable Tier Breakdown (4,348 B)

After all config changes, the stable tier contains:

| Component | Bytes | Source |
|-----------|-------|--------|
| DEFAULT_AGENT_IDENTITY | 513 | `prompt_builder.py` (fallback, replaces SOUL.md) |
| HERMES_AGENT_HELP_GUIDANCE | 560 | `prompt_builder.py` (always injected) |
| MEMORY_GUIDANCE | 1,426 | `prompt_builder.py` (memory tool loaded) |
| STEER_CHANNEL_NOTE | 1,091 | `prompt_builder.py` (tools loaded) |
| Active profile hint | ~593 | `system_prompt.py` (always injected) |
| Environment hints (host/cwd) | ~165 | `system_prompt.py` (always injected) |
| Platform hint (replaced) | 1 | `system_prompt.py` (replaced with `.`) |
| Separators | ~4 | `\n\n` between parts |
| **Total** | **~4,348** | |

## How to Verify in Real Sessions

`hermes prompt-size` cannot reflect the `.env` change. To verify the actual prompt size in a real session:

```python
# Run this Python snippet to simulate a real session with HERMES_IGNORE_RULES=1
import sys, os
sys.path.insert(0, '~/.hermes/hermes-agent')
os.environ['HERMES_HOME'] = '~/.hermes/profiles/smoke-worker'

from hermes_cli.config import load_config
cfg = load_config()
model_cfg = cfg.get('model', {})
model = model_cfg.get('default') or ''

from hermes_cli.tools_config import _get_platform_tools
enabled_toolsets = sorted(_get_platform_tools(cfg, 'cli'))

from run_agent import AIAgent
agent = AIAgent(
    model=model, api_key='inspect-only',
    base_url='https://openrouter.ai/api/v1',
    quiet_mode=True, save_trajectories=False,
    platform='cli', enabled_toolsets=enabled_toolsets,
    skip_context_files=True,  # Simulates HERMES_IGNORE_RULES=1
)

from agent.system_prompt import build_system_prompt
full = build_system_prompt(agent)
print(f'Total: {len(full.encode("utf-8"))} bytes')
```

## Side Effects of HERMES_IGNORE_RULES=1

1. **SOUL.md is not loaded** — the 75-byte custom identity ("Smoke Test Worker") is replaced by the 513-byte DEFAULT_AGENT_IDENTITY. The worker won't know it's a "smoke test worker" — it will identify as "Hermes Agent." If custom identity matters, use `--ignore-rules` with `load_soul_identity=True` (requires code change or a separate env var).

2. **AGENTS.md is not loaded** — the worker won't have workspace context. This is the intended behavior for a smoke worker that doesn't need project-specific instructions.

3. **Memory is not loaded** — no effect since the smoke-worker has no memories.

4. **Preloaded skills from config are skipped** — no effect since no skills are preloaded.

## Further Reduction Options (If Needed)

If an even smaller prompt is required:

1. **Drop the `memory` toolset** (-1,426 B for MEMORY_GUIDANCE, -3,178 B for tool schema) — edit `platform_toolsets.cli` to remove `memory`. But this also removes the memory tool from the worker's capabilities.

2. **Use a smaller platform hint** — the platform hint is already replaced with `.` (1 byte). No further reduction possible.

3. **Patch `system_prompt.py`** to add config gates for HERMES_AGENT_HELP_GUIDANCE and STEER_CHANNEL_NOTE — would require a Hermes source modification.

## Config Files (Final State)

### `~/.hermes/profiles/smoke-worker/config.yaml`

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
platform_hints:
  cli:
    replace: '.'
    append: ''
```

### `~/.hermes/profiles/smoke-worker/.env`

```
HERMES_IGNORE_RULES=1
```

### `~/.hermes/profiles/smoke-worker/SOUL.md` (unchanged, 75 bytes)

```markdown
# Smoke Test Worker
Execute the delegated task. Be concise. Report results.
```

Note: SOUL.md is not loaded when `HERMES_IGNORE_RULES=1` is set. The agent uses DEFAULT_AGENT_IDENTITY instead. If you need the custom identity, you would need to patch Hermes to add a config option for `load_soul_identity=True` while `skip_context_files=True`, or use `display.personality` / `agent.system_prompt` as an alternative identity injection path.