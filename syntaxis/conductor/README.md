# Syntaxis Conductor

Domain-agnostic orchestration scaffolding for small local models.

## The Problem

Small local models (7B–32B) are cheap, private, and fast — but they can't reliably orchestrate multi-step tool pipelines. They forget state, produce malformed tool calls, make poor routing decisions after 2-3 context-heavy steps, and have no deterministic recovery when they go off-rails.

## The Solution

The Conductor is a thin wrapper that constrains a local model's action space, maintains machine-generated state, and enforces deterministic decision gates. The model picks actions from a fixed menu; the conductor executes, validates, and feeds results back.

```
User: "generate scene 4"
     ↓
Conductor:
  1. Load domain manifest (what actions exist)
  2. Run state-map generator (where are we now)
  3. Present state + action menu to model
  4. Model picks: {"action": "generate_scene", "params": {...}}
  5. Conductor validates + executes the action
  6. Decision gates check the result (deterministic)
  7. Feed result + gates back to model
  8. Repeat until model says "done" or max steps
```

## Design Principles

Mirrors the Syntaxis SPEC:

1. **Local-first** — no cloud API calls for orchestration infrastructure
2. **Token-free scaffolding** — state maps, gates, and validation are deterministic
3. **Constrained action space** — the model picks from declared actions, never calls tools free-form
4. **Machine-generated state** — the conductor scans the workspace, doesn't trust model memory
5. **Deterministic decision gates** — file checks, exit codes, output validation. No LLM judgment for things that can be checked deterministically

## State maps never break (D11)

The state map is the model-facing artifact, so it must always be valid JSON.
An earlier implementation truncated the map by byte count when it exceeded a
size limit, which cut JSON mid-structure and produced output the model could
not parse. **Measured break point: 18 scenes.**

Compaction is now **structure-aware**:

- Valid JSON always comes out — the map is never byte-truncated.
- A dropped list tail is replaced by a sibling `"<key>_omitted"` key holding
  the number of omitted items.
- Sections dropped by a size limit are listed under `"omitted_sections"`.
- If compaction cannot produce a valid map, it falls back to a summary object
  rather than emitting broken JSON.

A saved 15-scene baseline is **3,779 characters** with hash `0cfbe833310ac47f`
and no omission marker — so a project that fits is unaffected.

Regression test: `test_d11_state_map.py` covers 5, 15, 17, 18, 19, 20, 25, 40,
100, and 500 scenes, asserting valid JSON at every size and the correct
omission markers past the threshold.

## Architecture

```
conductor/
├── conductor.py          # Core loop (domain-agnostic)
└── domains/
    └── loom/             # Loom domain pack
        ├── manifest.json     # Action declarations
        ├── state-gen.sh      # State-map generator
        └── gates/            # Decision gate scripts
            ├── scene_file_exists.sh
            ├── frontmatter_valid.sh
            └── word_count_gt_500.sh
```

### Domain Packs

Each domain provides three things:

**1. Action manifest** (`manifest.json`) — declares what the model can do:

```json
{
  "domain": "loom",
  "actions": [
    {
      "id": "generate_scene",
      "description": "Generate a scene draft",
      "params": {
        "project": {"type": "string", "required": true},
        "scene": {"type": "integer", "required": true},
        "words": {"type": "integer", "default": 2000}
      },
      "execute": "python3 scene-dispatcher.py --project {{project}} --scene {{scene}} --words {{words}}",
      "gates": ["scene_file_exists", "frontmatter_valid", "word_count_gt_500"],
      "timeout": 600
    }
  ],
  "decision_points": [...],
  "system_prompt": "..."
}
```

**2. State-map generator** (`state-gen.sh`) — scans the workspace and emits compact JSON:

```json
{
  "domain": "loom",
  "services": {"loom_api": "running", "muse_glimmer": "stopped", "ollama": "running"},
  "projects": [{"slug": "Underlight", "scenes": [...], "pending_scenes": [...]}]
}
```

**3. Decision gates** (`gates/*.sh`) — deterministic pass/fail checks:

```bash
#!/bin/bash
# Gate: scene_file_exists
# Exit 0 = pass, Exit 1 = fail
```

### Built-in Gates

The conductor provides two built-in gates that don't need scripts:

- `exit_zero` — passes if the action's exit code is 0
- `valid_json_output` — passes if stdout is valid JSON

### Gate Context

Gates receive context via environment variables:
- `CONDUCTOR_GATE_CONTEXT_FILE` — path to a temp JSON file containing full context (action_id, stdout, stderr, exit_code, params)
- `CONDUCTOR_WORKSPACE` — workspace path
- `GATE_PARAM_<KEY>` — individual params (e.g. `GATE_PARAM_PROJECT=quarry`)
- `GATE_<KEY>` — individual context fields (e.g. `GATE_ACTION_ID`, `GATE_EXIT_CODE`)

## Usage

```bash
# List available domains
python3 conductor.py --list-domains

# Dry run (generate state + prompt, don't call model or execute)
python3 conductor.py --domain loom --goal "review story state" --dry-run

# Live run with a local model
python3 conductor.py --domain loom --goal "generate scene 4" --model qwen2.5-coder:32b

# With options
python3 conductor.py \
  --domain loom \
  --goal "generate scene 4 and validate the arc" \
  --model qwen2.5-coder:32b \
  --max-steps 10 \
  --step-timeout 600 \
  --temperature 0.3
```

### Model Output Format

The model must respond with a single JSON object:

```json
{
  "action": "generate_scene",
  "params": {"project": "Underlight", "scene": 4, "words": 2000},
  "reasoning": "Scene 3 is complete and scene 4 is next in the outline."
}
```

Special actions:
- `{"action": "done"}` — goal is complete
- `{"action": "help"}` — model is unsure what to do next

The conductor handles:
- Pure JSON responses
- JSON in code blocks (` ```json ... ``` `)
- JSON embedded in prose (extracts first `{...}` block)

## Relationship to Syntaxis

This is the 7th tool in the Syntaxis suite:

| Tool | Failure mode |
|------|-------------|
| Packs (§3) | Domain ignorance |
| Codemaps (§4) | Codebase blindness |
| Pre-validation hooks (§5) | Silent errors |
| Confidence scoring (§6) | Untrustworthy output |
| Scaffolds (§7) | Cold-start waste |
| Context budgets (§8) | Context exhaustion |
| **Conductor (§9)** | **Orchestration unreliability** |

Domain packs are a new pack type (`orchestration`), parallel to `technique` and `pattern` packs. The conductor is the runtime that consumes them.

## Creating Your Own Domain

A domain is a directory with a `manifest.json`, an optional `state-gen.sh`, and optional gate scripts. You don't need to write any Python or TypeScript — just JSON and shell scripts.

### Quick start

```bash
# 1. Create the directory
mkdir -p domains/my-domain/gates

# 2. Copy the manifest template
cp domains/manifest.example.json domains/my-domain/manifest.json
# Edit it: set your domain name, description, actions, triggers

# 3. (Optional) Copy the state-gen template
cp domains/state-gen.example.sh domains/my-domain/state-gen.sh
chmod +x domains/my-domain/state-gen.sh
# Edit it: scan your workspace and emit JSON to stdout

# 4. (Optional) Copy a gate template
cp domains/gate.example.sh domains/my-domain/gates/my_gate.sh
chmod +x domains/my-domain/gates/my_gate.sh
# Edit it: check whether your action produced the expected output

# 5. Test with the conductor
python3 conductor.py --domain my-domain --goal "do something" --dry-run
```

### What each file does

**`manifest.json`** (required) — the action menu. Declares:
- `domain` — stable identifier
- `description` — used for keyword matching against user queries
- `actions[]` — what the model can do:
  - `id`, `description` — what the action is
  - `triggers` — phrases that boost match score when they appear in the query
  - `params` — typed parameters with `{{param}}` substitution into the execute command
  - `execute` — the shell command template to run
  - `gates` — names of gate scripts to run after execution
  - `timeout` — max execution time in seconds
- `system_prompt` — optional extra instructions injected into the model's prompt
- `decision_points` — optional checkpoints after specific actions

**`state-gen.sh`** (optional) — scans your workspace and emits JSON to stdout. The conductor runs this fresh at each step so the model always sees current state. Keep output under 4000 chars. See `state-gen.example.sh` for a template.

**`gates/*.sh`** (optional) — deterministic pass/fail checks. Exit 0 = pass, exit 1 = fail. Receive context via `GATE_PARAM_<KEY>` env vars and `CONDUCTOR_GATE_CONTEXT_FILE`. See `gate.example.sh` for a template.

### Built-in gates (no script needed)

| Gate | What it checks |
|------|---------------|
| `exit_zero` | Action exited with code 0 |
| `valid_json_output` | Action stdout is valid JSON |

### Wiring into Polly-Router

If you use Polly-Router, add the conductor config block to your `polly-router.config.json`:

```json
{
  "conductor": {
    "domainsDir": "~/.openclaw/workspace/projects/syntaxis/conductor/domains",
    "timeoutMs": 2000,
    "minScore": 0.35
  }
}
```

When a user query matches your domain (via keyword + trigger matching), Polly-Router will:
1. Inject the action menu as context
2. Inject gate verification instructions for the matched action
3. Bias routing toward local models

### The boundary: what's framework vs. what's yours

The conductor core (`conductor.py`) and the Polly-Router probe (`conductorProbe.ts`) are domain-agnostic. They know nothing about scenes, Lua, canvases, or any specific domain. Adding a new domain requires zero changes to either — only a new `domains/<id>/` directory with your manifest, state-gen, and gates.

The Loom domain (`domains/loom/`) is an example, not part of the framework. It demonstrates the pattern: a creative writing pipeline with scene generation, arc validation, and corpus search. Your domain will look completely different — and that's the point.