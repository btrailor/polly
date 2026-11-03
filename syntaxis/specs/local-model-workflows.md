# Local Model Workflows Specification

**Version:** 0.1-draft
**Date:** 2026-10-25
**Author:** The Ward (main) — with the-lexicographer framework-fit pass
**Canonical project:** `~/.openclaw/workspace/projects/syntaxis/`
**Related:** `SPEC.md` (§9 Conductor, §11 matrix, §15 future directions), `specs/story-idea-pipeline.md`, `specs/context-budgets.md`
**Measured baseline:** `reports/baseline-measurements-2026-10-26.md`
**Open-source preflight:** `~/.openclaw/workspace/research/local-model-workflows-2026-10-25.md`

> **This is a DRAFT for Brett's review. `SPEC.md` is deliberately NOT edited by this task.**
> No pack, scaffold, or domain manifest was modified. Nothing was promoted.

---

## 1. Purpose + Non-Goals

Two capability areas, verbatim from the framework owner:

1. **"Script flowing"** — flowing scripts together into pipelines, with the model invoked
   only where a decision is genuinely needed (deterministic steps bypass the model).
2. **"Isolating necessary inference work and epitomizing everything outside of what
   requires inference"** — minimize model calls and model input size; compress everything
   that does not require a model into a compact, model-ready artifact.

### 1.1 Goals

- Let a pipeline declare, per step, whether inference is required at all.
- Replace the full-state-resent-every-step pattern with a deterministic, lossless
  *epitome*: a compact artifact describing what changed and what the last step produced.
- Give every model-bearing step its own capability tier and its own budget.
- Fix the two defects that block any flow work (D10, D11) before building on them.

### 1.2 Non-Goals

- Replacing domain manifests. A flow *composes* domains; it does not re-specify them.
- Automating model selection beyond declaring a tier the router can honour.
- Changing how packs, codemaps, hooks, or scaffolds work. They are reused unmodified
  wherever possible.
- Any cloud dependency. Local models only.

### 1.3 Why now

The measured baseline shows the current conductor spends most of its prompt on material
that no model ever needed to see, and calls a 32B model after steps that called no model
at all. Full numbers in `reports/baseline-measurements-2026-10-26.md`.

---

## 2. Landscape Check

### 2.1 Against existing Syntaxis tools

| Area | Existing tool | Relationship |
|---|---|---|
| Script flowing | Conductor (§9) | The conductor is *model-driven*: the model picks the next action every step. A flow inverts this — the steps are declared, and the model is *called by* a step, not the other way round. The flow reuses the conductor's `ActionExecutor` and `GateExecutor` rather than replacing them. |
| Script flowing | Hooks (§5) | Hooks are already deterministic, file-scoped checks. A flow step can reference a shared hook (`~/.openclaw/workspace/hooks/`) as its gate. **Reused unmodified.** |
| Script flowing | Scaffolds (§7) | A flow spec is itself a scaffoldable artifact. **Reused unmodified.** |
| Epitomization | Context budgets (§8) | The budget calculator *spends* a context; the epitomizer *produces* one. The epitome is a new **input category** to the calculator. |
| Epitomization | State map (`conductor.py:326`) | The state map is the current model-facing artifact. The epitome is its **delta-based successor**. |

### 2.2 Against `SPEC.md` §15 future directions

Explicitly — this section exists so the proposal does not re-plan what is already planned.

| §15 item | Status | Note |
|---|---|---|
| Conductor state-map diffing | **SUBSUMED** | The epitome *is* a state-map diff plus structured context. Implementing the epitome implements this item. |
| Conductor gate composition | **SUBSUMED** | Flow steps declare `gates` + `on_fail` policies — a static composition of gate → policy. |
| Conductor action retries with parameter adjustment | **SUBSUMED** | `on_fail: {policy: "adjust", adjustments: {...}}` is exactly this, declared up front rather than inferred. |
| Dynamic budget rebalancing | **ADJACENT** | Rebalancing *shrinks* a budget during a session. The epitomizer *creates* the content that fills it. Complementary, not overlapping. |
| Confidence scorer extensibility | **ADJACENT** | Extension point exists; this proposal adds a *scoring target* (model-bearing steps only) rather than a new check. |
| Conductor multi-domain orchestration | **ADJACENT** | A flow may name multiple domains. Multi-domain orchestration in §15 is about a *live* session crossing domains; a flow is a *static* declaration of the same crossing. |
| Domain pack registry | **ADJACENT** | Flows would eventually live in such a registry. Not a prerequisite. |
| **A first-class step kind meaning "no model needed"** | **GENUINELY NEW** | Nothing in Syntaxis or §15 has this. Every existing tool treats the model as the default. |
| **A deterministic, lossless epitomizer** | **GENUINELY NEW** | §15 has "diffing"; it does not have a model-ready artifact schema with MUST/MUST-NOT content rules. |
| **A portable per-step capability tier** | **GENUINELY NEW** | Tiers exist in Polly-Router's *routing* config, not in a *pipeline manifest*. |
| **A flow format auditable as a file** | **GENUINELY NEW** | Distinct from Windmill/Kestra/Dify, whose flows live in a database or a platform-owned YAML. |

---

## 3. Proposed New Tool(s)

**Primary: `Flow`** — a declarative JSON spec describing a DAG of steps, each typed by
the kind of work it requires.

**Satellite: `Epitome`** — a structured artifact schema for model-ready, compressed,
non-inference context.

### 3.1 Why "Flow" and not "Workflow" / "Pipeline" / "Graph"

- *Flow* is the owner's own word, and it implies **ordered, linear-ish** composition.
  "Workflow" implies a general state machine; "graph" implies arbitrary DAGs.
- The measured case is a **linear pipeline with optional decision points** (loom:
  review → generate → validate → report). "Flow" describes that honestly.
- If a DAG is later needed, a flow spec with explicit `depends_on` is a superset of a
  linear flow — the name does not foreclose it.

### 3.2 Why `Epitome` and not "Summary" / "Digest" / "Context"

- *Summary* implies lossy compression of content. The epitome is **lossless with respect to
  what matters**: it drops raw bodies but keeps every symbol, delta, and failure class.
- *Digest* implies a cryptographic or bulk-data flavour.
- *Context* is too broad — it names the whole problem, not the artifact.
- *Epitome* means "a perfect example of a quality or type" — the artifact is a
  representative distillation, which is exactly the intent.

### 3.3 Why one primary and one satellite

A flow without an epitomizer still saves the **6 → 2 model-call reduction** (the larger
win). An epitomizer without a flow has no defined producer — it would need the
conductor to know which state to compress. The flow is the natural home for the
epitomizer, so they ship together, but the flow is the primary because it is the thing
Brett named first.

---

## 4. Schemas

### 4.1 Flow Spec

```json
{
  "syntaxisVersion": "3.1.0-draft",
  "@@flowId@@": "loom-revise-scene",
  "description": "Revise one scene in a Loom project, validate the arc, report.",
  "domain": "loom",
  "workspace": "${LOOM_ROOT}",
  "defaultModel": "qwen2.5-coder:32b",
  "budgetHint": {
    "maxContextTokens": 8192,
    "reserveOutputTokens": 512,
    "epitomeAllocation": 1024
  },
  "steps": [
    {
      "id": "review_state",
      "kind": "script",
      "command": "python3 story-tracker.py --project {{project}} --json",
      "params": { "project": "${params.project}" },
      "gates": ["exit_zero"],
      "timeout": 60,
      "on_fail": "abort",
      "emits": { "state": "scene_index" }
    },
    {
      "id": "decide_target",
      "kind": "infer",
      "tier": "light",
      "purpose": "Confirm which scene to revise and what to change.",
      "context": ["scene_index"],
      "output": { "scene": "integer", "feedback": "string" },
      "budget": { "maxTokens": 400, "expectChars": 700 },
      "on_fail": "escalate"
    },
    {
      "id": "revise_scene",
      "kind": "script",
      "command": "python3 scene-dispatcher.py --project {{project}} --scene {{scene}} --revise --feedback-file ${CONTEXT_FILE} --words {{words}}",
      "params": {
        "project": "${params.project}",
        "scene": "${decide_target.scene}",
        "feedback": "${decide_target.feedback}",
        "words": { "default": 2000 }
      },
      "gates": ["scene_file_exists", "frontmatter_valid", "word_count_gt_500"],
      "timeout": 600,
      "on_fail": { "policy": "retry", "max": 1, "adjust": "words" },
      "emits": { "artifact": "scene_path" }
    },
    {
      "id": "validate_arc",
      "kind": "script",
      "command": "python3 arc-validator.py --project {{project}}",
      "params": { "project": "${params.project}" },
      "gates": ["exit_zero"],
      "timeout": 120,
      "on_fail": { "policy": "warn" },
      "emits": { "state": "arc_report" }
    },
    {
      "id": "summarize",
      "kind": "infer",
      "tier": "light",
      "purpose": "One-sentence summary of the revision for the user.",
      "context": ["arc_report", "scene_index"],
      "output": { "summary": "string" },
      "budget": { "maxTokens": 120, "expectChars": 220 },
      "on_fail": { "policy": "fallback", "value": "Scene revised." }
    }
  ],
  "epitome": {
    "maxChars": 1200,
    "include": ["state_delta", "gate_results", "artifact_paths", "failure_class"],
    "exclude": ["raw_stdout", "file_bodies", "full_state", "prose"]
  }
}
```

#### Field rules

- `kind` — **`script` | `embed` | `infer` | `gate` | `branch`**. Describes **what the
  flow itself does**, not what the step's command costs:
  - `script` — the flow runs a command. The flow consults no model.
  - `embed` — the flow calls an embedding model to produce a value.
  - `infer` — the flow calls a generative model to produce a value.
  - `gate` — a deterministic check with no side effects.
  - `branch` — conditional; declared as `when` + `then`/`else`.
  - **Three kinds, not two.** `embed` is a real category: `search_corpus` runs
    `nomic-embed-text` at query time. Collapsing it into `script` would be a lie.
  - **A `script` step may still be expensive** — if its command calls a model itself
    (§6.1). See `model` below.
- `tier` — `light` | `medium` | `heavy` | `cloud` | `none`. The capability tier of the
  model this step should use. Maps onto Polly-Router's existing `weight` field.
  - For `kind: infer` / `kind: embed`, the flow resolves the tier to a model and calls it.
  - For `kind: script`, the tier is **declarative** and only takes effect if the
    underlying command accepts a model override. See §7.3 — today only
    `idea-init.py` does.
- `model` — optional explicit model id, overriding the tier resolution. Same caveat:
  honoured only by commands that accept a model override.
- `command` — shell template. **Must not receive raw substitution** — see §7.1.
- `params` — values may be literals or references: `${params.x}`, `${steps.<id>.<field>}`.
  Values are passed via the **context file**, never spliced into the command string.
- `gates` — gate names resolved exactly as today: domain gates → shared hook library
  (`~/.openclaw/workspace/hooks/`) → built-ins. See `conductor.py:450` for the existing
  resolution order.
- `on_fail` — `abort` | `warn` | `escalate` | `retry` (with `max`) | `adjust` (with
  `adjustments`) | `fallback` (with `value`).
- `emits` — names the step's output for downstream reference.
- `context` — which prior outputs/epitome fields the step may see.

### 4.2 Epitome Artifact

```json
{
  "version": "1.0",
  "epitomeId": "loom-revise-scene@step-3",
  "generatedAt": "2026-10-26T03:40:00Z",
  "source": "state-map-diff",
  "@@flowStep@@": "revise_scene",
  "symbols": {
    "project": { "slug": "quarry", "sceneCount": 15, "pov": "Sestet" },
    "availableScenes": ["01-the-sleeping-house", "02-..."],
    "knownSymbols": ["scene-dispatcher.py:dispatch", "loom_config.find_project"]
  },
  "deltas": [
    { "op": "replace", "path": "projects.0.scenes.3.status", "was": "draft", "now": "revised" },
    { "op": "add", "path": "projects.0.scenes.15", "summary": "new scene 16" }
  ],
  "constraints": [
    "Scene frontmatter must include scene, title, pov, status, word_count.",
    "Word count must exceed 500.",
    "No Underlight series lore beyond what is in the project brief."
  ],
  "failureClasses": [
    {
      "name": "word_count_below_threshold",
      "severity": "medium",
      "fixGuidance": "Expand the scene; the prior draft was under the 500-word gate.",
      "relatedGate": "word_count_gt_500"
    }
  ],
  "artifacts": {
    "scene_path": "/Volumes/polly-workspace/vault/.../04-new-scene.md"
  },
  "excluded": ["raw_stdout", "file_bodies", "full_state", "full_logs", "prose"]
}
```

#### MUST contain (model-ready)

| Field | Why a model needs it |
|---|---|
| `symbols` | Known names/paths so the model does not invent them |
| `deltas` | What actually changed since the last step — the *only* state that matters |
| `constraints` | Rules the model must obey, distilled from gates and prior failures |
| `failureClasses` | The failure that just happened, plus how to fix it |
| `artifacts` | Where the output landed, so the model can reference it |

#### MUST NOT contain

| Excluded | Why |
|---|---|
| Raw file bodies | The dominant size cost; the model can read the file if it needs detail |
| Full logs | Deterministic gates already reduced them to a pass/fail + detail |
| Full state | This is the defect being fixed — delta replaces it |
| Redundant prose | A summary of a summary is noise; the summary *is* the artifact |

---

## 5. Integration Matrix Delta

### 5.1 Per-tool disposition

| Tool | Disposition | What changes |
|---|---|---|
| **Packs** (§3) | reused unmodified | A flow step may declare a pack to inject. No pack change needed. |
| **Codemaps** (§4) | reused unmodified | Epitome `symbols.knownSymbols` may draw from a codemap's export surfaces. No codemap change. |
| **Hooks** (§5) | reused unmodified | Already resolvable as gates via the shared library (`conductor.py:450`). A flow step references them by name. |
| **Confidence scoring** (§6) | **needs extension** | `confidenceScorer.ts` must score **only model-bearing steps**. Today `scoreOutput` (`confidenceScorer.ts:382`) scores any text. Add a flow-step context so a `script` step's output is not scored, and a tier-aware calibration (`confidenceScorer.ts:639` `hook-validation`, `:673` `conductor-gates` are the existing weight-0.20 checks to extend). |
| **Scaffolds** (§7) | reused unmodified | A flow spec is a scaffoldable project artifact. |
| **Context budgets** (§8) | **needs extension** | New allocation category `epitome`. `contextBudget.js:22` `DEFAULT_RATIOS` gains `epitome: 0.10`; `:62` `calculate` accepts an `epitome` input; `:151` `trimTargets` gains an `epitome` entry (trim order: after `patterns`, before `task`). |
| **Conductor** (§9) | **new** (`FlowExecutor`) + **extension** | See §7. |
| **Polly-Router** | **needs extension** | The router must honour a flow step's `tier`. It already has `weight: light/medium/heavy` per model — but it registers only **2 distinct models** out of 6 installed (D14). |

### 5.2 New matrix rows

The 7×7 matrix in `SPEC.md:1100` gains two rows:

| | … | Flow | Epitome |
|---|---|---|---|
| **Flow** | — | — | Flow steps consume an epitome; the flow declares which fields each step may see |
| **Epitome** | — | — | — |

And two columns, with the same pattern as the existing rows: the Flow row is populated for
every existing tool (what a flow step does with it), and every existing tool's row gains a
Flow cell (what the tool does for a flow).

---

## 6. Worked Example — the real story-idea and loom pipelines

### 6.1 The model census

Every action in all three live domain manifests, traced to its underlying script. **Two
different questions must be asked of each step, and conflating them is the main design
trap in this area:**

- **Flow axis** — does the *flow* consult a model to produce a value? (This is what
  `kind` in the flow spec means.)
- **Cost axis** — does the step's *command* cause inference internally? (This is what
  the step actually costs, and it is the axis the savings come from.)

A step can be `script` on the flow axis and still be the most expensive step in the
pipeline, because its command calls a model on its own.

| Domain | Action | Underlying script | Flow axis | Cost axis (internal) | Model chosen by |
|---|---|---|---|---|---|
| loom | `review_state` | `story-tracker.py --json` | script | none | — |
| loom | `generate_scene` | `scene-dispatcher.py` | script | **generative** | script (hardcoded) |
| loom | `validate_arc` | `arc-validator.py` | script | none | — |
| loom | `search_corpus` | `incisive.py` | script | **embed** | script (hardcoded) |
| loom | `list_projects` | inline `list_projects()` | script | none | — |
| loom | `revise_quality` | `revision-pipeline.py` | script | **generative** | script (hardcoded) |
| loom | `revise_scene` | `scene-dispatcher.py --revise` | script | **generative** | script (hardcoded) |
| story-idea | `capture_idea` | `idea-init.py` | script | **generative** | script (has `--model`) |
| story-idea | `scaffold_project` | `helpers/scaffold_project.py` | script | none | — |
| story-idea | `build_world_domain` | `worldbuild.py` | script | **generative** | script (hardcoded) |
| story-idea | `list_world_domains` | `worldbuild.py --list-domains` | script | none | — |
| story-idea | `review_world_bible` | `world-bible-index.py --json` | script | none | — |
| story-idea | `list_ideas` | `helpers/list_ideas.py` | script | none | — |
| norns | `generate_script` | `echo` placeholder | script | none (stub) | — |
| norns | `validate_script` | `echo` placeholder | script | none (stub) | — |
| norns | `list_projects` | `ls` | script | none | — |

**Totals: 10 steps cost no generative model, 1 costs embedding only, 5 cost generative
inference. 16 total.** (2 of the 10 are norns stubs.)

**The flow axis is `script` for all 16.** In the current architecture every action is
"run a command"; what differs is whether that command reaches a model. The flow's
`kind` field therefore describes *the flow's own* model use — and for these existing
domains, that is **none**. The `infer` kind in the flow spec (§4.1) is for steps the
flow itself introduces, such as `decide_target` or `summarize` in the worked example
(§4.1), where the flow must produce a value before a later step can run.

**Why `list_world_domains` is `none` and not generative:** `worldbuild.py` imports the
model client and defines `generate_content()` at `worldbuild.py:616`, but the
`--list-domains` path prints the domain keys and returns at `worldbuild.py:816-821`
*before* `generate_content()` is reachable at `worldbuild.py:747`. A file-level grep
over-counts it. The census above is **path-aware**, and the script that derives it is
`/tmp/census_clean.py`.

**The finding:** 11 of 16 live actions require no generative model. In the current
architecture the orchestrator model is still called after every one of them. `generate_scene`
costs **two** model calls today — one inside the script (the real work) and one to pick the
next action.

### 6.2 Measured savings

From `reports/baseline-measurements-2026-10-26.md` §5c–5d:

| Metric | Current conductor | Flow + epitome |
|---|---|---|
| Orchestrator model calls per loom run | 6 | **2** (−67%) |
| Orchestrator prompt per step (loom) | 9,364 ch | 6,285 ch (−33%) |
| Orchestrator prompt per step, reachable-only menu | — | ~4,600 ch (−51%) |
| Orchestrator tokens per run | ~14,226 | **~835** (−94%) |
| State map JSON validity | breaks at 18 scenes | always valid (delta-based) |

**The 5 inferential steps keep their own in-script model call** — that is the real work and
it is unchanged. What the flow removes is the *orchestrator* call that followed every
step, including the 11 model-free ones.

**After epitomization, the action menu (2,886 ch) and fixed boilerplate (2,699 ch) are
89% of what remains.** A flow knows which steps are reachable at each point, so only those
need to be live: a 4-action reachable menu is 1,232 ch instead of 2,886.

### 6.3 How the state-map diff becomes the epitome substrate

The flow executor holds the previous state map and the current one. The epitome is their
**deep diff**, rendered as `deltas` — plus the action-result epitome (gate outcomes, stdout
tail, artifact path) that D12 shows the model currently never receives.

Prototype measured this at 692–741 ch per step, against a 3,779 ch full state map.

**Side effect: D11 is fixed for free.** A diff never exceeds the original size, so it never
truncates, so it never produces invalid JSON. The `max_chars` truncation path in
`StateMap.compact()` (`conductor.py:405-407`) becomes unnecessary for the model-facing view.

---

## 7. Conductor Changes Required

All line numbers verified against `conductor/conductor.py` (1,506 lines).

### 7.1 D10 — param passing (BLOCKING PREREQUISITE)

**Current behaviour** (`conductor.py:806-809`):

```python
command = command_template
for key, val in params.items():
    placeholder = "{{" + key + "}}"
    command = command.replace(placeholder, str(val))
```

Naive `str.replace()` into a shell string. **Proven exploitable:** a param containing
`$(touch /tmp/marker)` results in the marker file being created by the shell. The
`story-idea` `mktemp`/`--idea-file` mitigation does **not** close it, because substitution
happens *before* the temp file is created.

**Live free-text params exposed today:** `story-idea.capture_idea.idea`,
`story-idea.scaffold_project.title`, `loom.search_corpus.query`, `loom.revise_scene.feedback`.

**Fix:** write params to a `CONDUCTOR_CONTEXT_FILE` JSON payload and pass values to the
command via `env` or `--arg`, never by splicing. This is the same temp-file pattern the
gate context already uses (`conductor.py:545` sets `env["CONDUCTOR_GATE_CONTEXT_FILE"]`).
Failing that, `shlex.quote()` every substituted value.

**A flow spec makes this worse**, because a flow step *is* a shell template by
construction, and flow specs are meant to be authored and shared. **This fix lands first.**

### 7.2 Step-kind dispatch

`ActionExecutor.execute` (`conductor.py:792`) currently assumes every action is a
model-invoking action. It needs a dispatch on `kind`:

- `script` → run the command, **no model call**. Reuse the existing subprocess path
  (`conductor.py:845` captures stdout; `:812` handles `~` expansion).
- `embed` → run the command; classify the call as non-generative inference for cost
  accounting.
- `infer` → existing behaviour, plus per-step model selection (§7.3).
- `gate` → delegate to `GateExecutor` (`:415`), which already resolves gates in the right
  order: inline → domain `gates/` → shared hook library → built-ins (`:450`).
- `branch` → evaluate `when` against the current step state.

**New class:** `FlowExecutor`, alongside `Conductor` (`conductor.py:1140`). It owns flow
state, step sequencing, and epitome generation. It should **reuse** `ActionExecutor`,
`GateExecutor`, and `StateMap` rather than reimplement them.

### 7.3 Per-step model tier

`ModelInterface` (`conductor.py:862`) takes one `model` in its constructor, and the CLI
exposes one global `--model` (`conductor.py:1400`). The manifest schema
(`SPEC.md:917-928` field rules) has no per-action model field.

A flow step's `tier` maps to a concrete model at run time — **but only for steps where
the flow itself calls the model.** For the 5 steps whose *script* calls the model
(§6.1), the flow has no say: the model is chosen inside the script.

Verified, per script:

| Script | Model source | Accepts a model override? |
|---|---|---|
| `scene-dispatcher.py` | `GEN_MODEL = _cfg.get("generation_model", "muse-glimmer-30b")` (`:55-56`) | **no** |
| `revision-pipeline.py` | `OLLAMA_MODEL = "qwen2.5-coder:32b"` (`:42-43`), hardcoded | **no** |
| `worldbuild.py` | `GEN_MODEL = _cfg.get("generation_model", "qwen2.5-coder:32b")` (`:57-58`) | **no** |
| `idea-init.py` | `_cfg.get("generation_model", ...)` (`:27-28`) | **yes** — `--model` flag (`:278`) |

All four read from `loom_config.load_config()`, so a config change redirects them — but
that is a *global* switch, not a per-step one. A flow cannot say "this step should use
the 7B" and have it honoured.

**Consequence for the design.** A flow spec's `tier` on a `script` step is therefore
**declarative only** until the underlying script gains an override. Two options:

- **(a) Add a model override to the scripts.** Add `--model` to `scene-dispatcher.py`,
  `revision-pipeline.py`, and `worldbuild.py` (as `idea-init.py` already has), and have
  the flow pass the tier-resolved model. This is a small, local change to four files
  and it is the only way per-step tiering is real.
- **(b) Declare `tier` as advisory** and have the flow *report* the model a step will
  actually use, without controlling it.

**Recommendation: (a), scoped to the scripts a flow actually uses.** A tier field that
does not control anything is worse than no tier field.

**Second constraint:** Polly-Router's `config.json` registers 3 model entries covering
only **2 distinct models** (`qwen2.5:7b` light, `qwen2.5-coder:32b` medium+heavy).
Installed but unregistered: `qwen2.5-coder:32b-8k`, `qwen2.5:72b`, `mistral:7b`,
`llama3.1:8b`, plus `muse-glimmer-30b` via llama.cpp on `:4211`. So a tier→model table
in the flow runtime (option b's mechanism, still needed) must either extend the
router's registry or define its own local table. **A local table is cheaper and stays
local-first.**

### 7.4 Action-result epitome

`PromptBuilder._format_history` (`conductor.py:1073`) reduces each action result to a
character count:

```python
stdout_len = len(h.get("stdout", ""))
parts.append(f"[step {step}] action={action} exit={exit_code} "
             f"gates={gate_summary} stdout={stdout_len} chars")
```

The stdout *is* stored in history (`conductor.py:1286`) — it is simply never rendered. The
epitome replaces the char count with a structured summary: gate outcomes, exit code,
artifact path, and a bounded stdout tail.

**This also fixes D12**, where the model never sees what the previous step produced.

### 7.5 State-map diffing

`StateMap.compact` (`conductor.py:387`) currently returns a full snapshot, truncated at a
raw character offset (`:405-407`) — which produces **invalid JSON** past ~18 scenes
(D11). The flow executor keeps the previous state map and diffs it.

The existing `truncate()` helper (`:399`) caps lists at 20 items, silently dropping
scenes beyond 20. A diff-based view should carry an explicit `total` alongside the listed
subset, so omission is visible rather than silent.

### 7.6 Flow state persistence

Flow runs must be resumable — the LangGraph/Mastra "durable execution" pattern, which the
preflight flagged as prior art worth adopting conceptually. A flow run writes a
`flow-state.json` recording completed steps, their outputs, and the current epitome
substrate.

### 7.7 D13 — fix the SPEC claim

`SPEC.md:1111` and `SPEC.md:990` claim the conductor uses the context budget calculator.
**It does not** — `conductor.py` contains no import of `contextBudget.js`; its budget is a
hardcoded `max_chars=4000` on the state map (`conductor.py:388`). Either wire the
calculator in (Phase 3) or correct the claim.

### 7.8 D15 — remove the double menu injection

Polly-Router's conductor probe injects the full action list (id, description, params,
execute template, gates) into a system message — measured **4,792 ch for loom**. The
conductor then builds its own menu — measured **2,886 ch**. The same information is
transmitted twice in one request.

A flow spec defines the step vocabulary **once**; the router probe injects the flow's
step list and the flow executor does not re-send it.

---

## 8. Risk Register

| # | Risk | Severity | Mitigation |
|---|---|---|---|
| **R1** | **D10 amplification.** Flow steps are shell templates by construction, and flow specs are meant to be authored and shared. The unescaped `{{param}}` substitution becomes a supply-chain-shaped injection surface. | **High / Blocking** | Land the context-file param fix (§7.1) **before** any flow executor exists. Add a regression test that asserts a payload containing `$(...)` does not execute. |
| **R2** | **Ambiguity about which steps truly need a model.** A step misclassified as `script` when it needed inference will fail obscurely; misclassified as `infer` wastes a call and a 32B load. | **High** | Treat classification as a **reviewed, human-gated** artifact — same promotion path as pack entries (§3.5). Provide a dry-run mode that reports each step's kind and cost. Start from the measured census in §6.1 rather than classifying from scratch. |
| **R3** | **Deterministic step drift.** A `script` step may depend on an upstream artifact that a later step changes, invalidating a cached or assumed result. | **Medium** | Declare each step's `depends_on` and record the artifact hash it consumed; a flow step whose input hash changed is re-run, not skipped. The flow state file makes this auditable. |
| **R4** | **Epitomization loses detail the model needed.** A diff omits unchanged-but-relevant context; a model may need a fact that did not change. | **Medium** | The epitome keeps *pointers* (artifact paths), not just diffs, so the model can request the full artifact. Use `llama.cpp` tool calling or a `read_artifact` step to pull detail on demand. Measure regression: run the A/B harness (`scripts/run-ab-validation.js`) with and without epitomization. |
| **R5** | **A static flow is less adaptive than a live orchestrator.** Today the model can re-plan mid-run; a fixed flow cannot. | **Medium** | Keep the conductor as the escape hatch: a flow step may be `branch`, and a flow may hand back to the conductor at a declared decision point. Do not replace the conductor — **add** a flow runner beside it. |
| **R6** | **Tier declarations point at models that do not exist** (D14: router knows 2 of 6 installed models). | **Medium** | Ship a local tier→model table with the flow runtime (Phase 2), independent of Polly-Router. Validate tier targets at flow-load time and fail loudly. |
| **R6b** | **A `tier` on a `script` step is decorative** (**D16**, see `reports/baseline-measurements-2026-10-26.md` §4b) — the model is chosen inside the script, and 3 of the 4 generative scripts accept no override (§7.3). | **Medium** | Add `--model` to those scripts in Phase 2, and have the flow report the model a step will *actually* use. Until then, treat `tier` on `script` steps as documentation, and say so in the schema. |
| **R7** | **Scope creep into a new tool in the SPEC.** A flow tool changes §1.2, the matrix, the terminology table, and the version. | **Low** | This document is a draft; nothing is merged until Brett decides. Phase 0 delivers a working spike with **no** SPEC change. |
| **R8** | **Two specialists failed to deliver** (timeout; prompt echo), so parts of this design lack independent review. | **Low** | Every number in this spec was measured directly by the main agent and is reproducible from the scripts in `reports/baseline-measurements-2026-10-26.md` §8. A second review pass is a Phase 1 gate. |

---

## 9. Phased Plan

### Phase 0 — Spike on the existing story-idea domain

**Ships:** a standalone `flow_runner.py` (outside `conductor.py`) that executes one
hand-written flow spec against the `story-idea` domain. No conductor changes.
**Verified by:** running the flow end-to-end and asserting (a) the model call count equals
the number of `infer` steps, (b) the generated world bible contains zero Underlight lore
(the existing D1 regression check), and (c) the existing world bible is byte-identical to
its pre-run baseline (md5).
**Effort:** M. **Impact:** proves the concept end-to-end with zero risk to the conductor.

### Phase 1 — Flow executor + D10 + D11 fixes

**Ships:** `FlowExecutor` in `conductor.py`; step-kind dispatch in `ActionExecutor`
(`:792`); context-file param passing (`:806-809`); diff-based state view replacing the
truncation path (`:405-407`).
**Verified by:** (a) a test asserting `$(touch …)` in a param does **not** create a file;
(b) a test asserting the state view at 40 scenes is **valid JSON** and lists all scenes
with a `total`; (c) a golden-file test of the diff output.
**Effort:** L. **Impact:** the two blocking defects are gone; flows become shippable.

### Phase 2 — Inference-surface classifier + per-step tier

**Ships:** the `kind` classification as a reviewed, human-gated artifact; **a `--model`
override added to `scene-dispatcher.py`, `revision-pipeline.py`, and `worldbuild.py`**
(as `idea-init.py` already has); per-step `tier` → model resolution with a local tier
table; cost accounting per step.
**Verified by:** re-running the §6.1 census against the shipped manifests and asserting
the classifier agrees on all 16 actions; asserting `scene-dispatcher.py --model X` is
honoured; asserting the 6-step loom run makes exactly 2 orchestrator calls (currently 6).
**Effort:** M. **Impact:** the 6 → 2 call reduction becomes real and measured, and the
tier field stops being decorative.

### Phase 3 — Epitome schema + budget + confidence integration

**Ships:** the epitope artifact schema; the new `epitome` allocation category in
`contextBudget.js`; the confidence scorer scoring only model-bearing steps; D13 corrected
or wired.
**Verified by:** a prompt-size assertion (loom per-step prompt ≤ 6,300 ch, down from
9,364); an A/B run comparing output quality with and without the epitome using the existing
`scripts/run-ab-validation.js` harness; the confidence scorer asserting a `script` step's
output is not scored.
**Effort:** L. **Impact:** the ~94% orchestrator-token reduction, and the D12 fix.

---

## 10. Open Questions for Brett

1. **Naming.** "Flow" + "Epitome", or different words? The framework already has
   "Packs", "Codemaps", "Hooks", "Scaffolds" — should the new tool match that register
   (e.g. "Flows" / "Digests")?
   **ANSWERED 2026-10-31: "Flow" + "Epitome" (Brett).** Collision-checked before
   committing to the name: no `flow` skill, no `flow` pack, no framework use of the
   term, and no `digest` collision. A bonus argument surfaced during the check — the
   router ALREADY uses "chain" for the *provider fallback chain* (`ChainEntry` is one
   attempt at one provider), so "chain" meant two unrelated things. "Flow" removes the
   ambiguity. Shipped as a rename: `chain_runner.py` → `flow_runner.py`, `*.chain.json`
   → `*.flow.json`, spec field `chainId` → `flowId`, CLI `--chain` → `--flow`. The
   router's wire fields `metadata.chainId`/`chainStep` deliberately KEEP their names,
   because in the router "chain" correctly means the provider fallback chain.
2. **New tool or conductor capability?** A flow is arguably a *conductor* feature (a
   domain whose steps are fixed) rather than an 8th tool. A new tool means a SPEC version
   bump and a new matrix row; a conductor capability means none. **Recommendation:
   conductor capability first** — ship it inside §9, promote to a tool section only if it
   earns its own lifecycle.
   **ANSWERED 2026-10-31: conductor capability (Brett).** Written into SPEC.md as
   **§9.14 "Flows"** — a subsection of §9, not a new top-level section, and **no spec
   version bump** (additive subsection of an existing section). The decisive distinction:
   a flow is **operator-invoked** (`conductor/flow_runner.py`, a separate process) and is
   **not reachable from the runtime API surface (§10)**, whereas every other tool is
   agent-invocable through that surface. That is why it takes **no row in the §11 tool
   integration matrix**. The spec-of-record was edited for the first time since
   2026-09-14 to record this.
3. **Human gating.** Should flow specs go through the same human-gated promotion path as
   pack entries (§3.5)? A flow executes shell commands, so an unreviewed flow is a
   supply-chain risk. **Recommendation: yes, mandatory.**
   **ANSWERED 2026-10-31: yes, mandatory (Brett).** Shipped and verified: a flow spec
   cannot run without a human approval record under `conductor/flows/approvals/`, bound
   to the spec's SHA-256 and naming the approver. Any edit invalidates the approval and
   the runner refuses (`FLOW_APPROVAL_STALE`, exit 3) until it is re-signed — verified
   live by tampering with a live spec and watching it be refused. `--dry-run` is the one
   exception: it may inspect an unapproved spec, because that is how a reviewer sees
   what would execute. Recorded in SPEC.md §9.14.4.
4. **Default tier policy.** When a flow step declares no tier, should it default to
   `light` (cheapest, may fail) or inherit the flow's `defaultModel`? This determines
   whether "tier" is opt-in or opt-out.
   **ANSWERED 2026-10-31 (Brett): tier is opt-in, with a flow-level default.** The
   resolution order is `step.tier` → the flow's `defaultTier` → `light`. So a step can
   opt into a tier, a flow can set a default for all its steps, and the floor is `light`
   (cheapest) rather than inheriting anything expensive. Implemented in
   `flow_runner.py` and recorded in SPEC.md §9.14.3.
5. **Does an `embed` step count as inference for the "isolate inference" goal?** It is
   real inference, but cheap and non-generative. Treating it as `script` would overstate
   the savings; treating it as `infer` would overstate the cost.
   **ANSWERED 2026-10-31 (Brett): it counts as inference, but is accounted on its own
   axis.** `embed` is a distinct step kind — not folded into `script` (which would
   overstate the savings) and not folded into `infer` (which would overstate the cost).
   The cost census (`census_costs.py`) reports generative and embedding inference
   separately, and the chain summary prints "1 generative, 0 embedding". Recorded in
   SPEC.md §9.14.1.
6. **Should flows be allowed to invoke the conductor?** I.e. can a flow step delegate a
   sub-goal back to a live orchestrator for genuinely open-ended work? This is the
   escape hatch for R5.
   **ANSWERED 2026-11-02 (Brett): NOT YET — and the conductor's TERMINATION was fixed first.**
   The question turned out to be mis-framed: the obstacle was not that delegation is
   wrong, but that **the conductor itself could not terminate reliably.** A delegation
   whose goal was satisfied by ONE action ran the full 20-step budget repeating the same
   action. A delegate inside a flow step would multiply an already-unbounded loop.
   **Shipped in the conductor (six structural fixes):** `done` is now goal-conditioned in
   all three domains instead of being gated on domain preconditions; `done` was ADDED to
   `loom` and `norns` (it existed only in `story-idea`); D12 is fixed (history now renders
   the action's OUTPUT, not just "stdout=N chars"); the prompt's RULES no longer contradict
   choosing `done`; the user message offers `done` as plain prose rather than bullets
   (measured: the same content as a bullet list made the 32B pick the wrong action, as a
   plain sentence it picked `done`); and a REPEAT GUARD stops the loop after 3 identical
   actions and reports NON_CONVERGENT (measured: 20 steps → 3). `story-idea`'s system prompt
   no longer hardcodes a pipeline goal that overrides the caller's goal.
   **Model capability, measured:** qwen2.5:7b CANNOT discriminate "goal met" from "goal not
   met" — given an identical prompt and history it produced the identical answer either way.
   qwen2.5-coder:32b can, but unreliably (a coin flip: 3 `done` / 3 `list_ideas` over 6
   identical runs). **The structural defects are fixed and the failure is now bounded and
   REPORTED, but convergence remains a model-capability property.**
   **UPDATE 2026-11-02 (Brett's decision): the CONDUCTOR decides when the goal is met.**
   Rather than asking the model (which cannot answer reliably), a conductor run may declare
   a completion CONDITION that the conductor evaluates itself against the action that just
   ran: `--completion "output_nonempty and exit_zero"`. Terms: `output_nonempty`,
   `output_contains:<text>`, `output_matches:<regex>`, `exit_zero`, `gates_passed`, `any`,
   `none`; combined with `and` / `or`. **Measured live: the 7B and the 32B both now
   complete in ONE step**, where before the 7B could not tell at all and the 32B converged
   0/8. A condition that is NOT met does not end the run — the repeat guard still protects
   that path.
   **Revisit when:** (a) a `delegate` step kind exists with its own bound and repeat guard,
   and (b) flows declare which steps may delegate, so the non-determinism is visible in the
   spec.
   **DEFERRED BY DECISION (2026-11-02): implementing `branch` properly.** Brett's decision:
   do it as a DEDICATED SESSION with real-world examples of tasks that might use a branch
   — not an incidental implementation. `branch` currently computes a `matched` boolean that
   nothing reads, so every step always runs and there is no `depends_on` mechanism.
   **Still open for the flow format:** `branch` is DECORATIVE today — `run_branch()` computes
   a `matched` boolean and nothing reads it, so every step always runs and there is no
   `depends_on` mechanism. R5's "a flow step may be `branch`" is not implemented.
6b. **Do we change the Loom scripts to accept a model override?** §7.3 shows 3 of the 4
   generative scripts hardcode their model, so a flow's `tier` cannot control them.
   Adding `--model` to `scene-dispatcher.py`, `revision-pipeline.py`, and
   `worldbuild.py` is ~4 small edits, but it touches the scripts the-writer owns. Do we
   make that change, or accept `tier` as advisory on script steps?
   **ANSWERED 2026-10-31: make the change (Brett).** D16 is CLOSED — all four
   generative scripts now accept an override: `idea-init.py --model`, `worldbuild.py
   --model`, `scene-dispatcher.py --model`, and `revision-pipeline.py --analysis-model`
   / `--revision-model`. The runner reports the model a step REALLY used and tags it
   `(controlled)` or `(advisory)`, so the advisory case is still visible rather than
   hidden. The deferral that was tied to the llama.cpp backend is over: the production
   llama-server measures 0.0% failure at the production token budget.
7. **Do we fix D10 and D11 as a separate patch, before the flow work lands?** My
   recommendation is yes — they are live defects independent of flows, and D10 is a
   security issue. But they are in the conductor, which is working.
   **ANSWERED 2026-10-31 (Brett): yes, fix them first — and they are fixed.** D10
   (unescaped `{{param}}` substitution, proven exploitable) and D11 (state-map
   truncation emitting invalid JSON) are both closed with regression tests
   (`test_d10_injection.py`, `test_d11_state_map.py`), both PASS. D11's fix is
   structure-aware compaction: the map always stays valid JSON, dropped list tails are
   recorded under a `<key>_omitted` key, and sections dropped by a size limit are listed
   under `omitted_sections`. Measured break point was 18 scenes; the saved 15-scene
   baseline is 3,779 characters with no omission marker.
8. **Should the router learn the 4 unregistered local models?** This is a separate card
   (`Local Model Specialization Audit`) and may be answered there first.
   **ANSWERED 2026-11-02 (Brett): the framing was wrong — the registry is fine; the real
   defect was the tier path bypassing the size gate. Fix shipped; the 72B registration
   deferred.** Findings:
   - **The registry is correct.** 3 entries, 2 distinct ids — `qwen2.5-coder:32b` is
     registered at BOTH `medium` and `heavy` weight, which is deliberate (one model must be
     selectable at two weight classes). An earlier claim that the heavy entry was
     "unreachable" was WRONG: `pickModel` filters `order.indexOf(m.weight) >= minIdx`, so
     `tier=heavy` selects it correctly.
   - **Budgets are recomputed, not declared.** `maxCharsFor()` ignores the configured
     `maxChars` and derives the budget from `contextTokens`. Ollama reports
     `qwen2.context_length = 32768` for BOTH the 32B and the 72B, so every registered
     Ollama model holds **57,344 chars**; the declared `maxChars: 112000` is a stale,
     ignored field.
   - **The size gate works on the normal path.** Of 684 routing decisions in the recent
     window, all 252 over-budget requests went to CLOUD and zero LOCAL-targeted ones
     exceeded the budget (max LOCAL requestChars = 55,542).
   - **THE DEFECT:** `tierForcesLocal` forces LOCAL when `metadata.tier` is set, WITHOUT
     checking whether the request fits. A tier-pinned request that does not fit produced an
     empty local chain and a bare `502 "All providers failed"`. Reproduced live with a
     90,089-char request.
   - **Shipped fix:** the router now emits a `local-capacity-exceeded` entry naming the
     actual size, the largest local budget and every endpoint's budget, and the 502 body
     carries that reason. The non-tier path is unchanged — an oversized untiered request
     still routes to cloud and returns 200.
   - **DEFERRED: registering `qwen2.5:72b`.** It is installed (45 GB) and its 600 s timeout
     is already configured, so `heavy` currently points at the same 32B as `medium`. But
     MEASURED: loading the 72B drops free memory from 85% to 9%, evicts the production
     llama-server, and slows an unrelated trivial request from 15 s to 44 s. `heavy` tier
     has ZERO current users (all four live flows use `tier= light`). Registering it would
     degrade the machine for a capability nothing wants. Revisit when a flow genuinely
     needs 72B-class quality.

---

## 11. Appendix

### 11.1 Worked flow — `loom-revise-scene`

See §4.1 for the full spec. Model-call accounting for this flow:

| Step | Kind | Model call? | Tier |
|---|---|---|---|
| `review_state` | script | no | — |
| `decide_target` | infer | **yes** (light) | light |
| `revise_scene` | script (internal model) | **yes** (in-script, heavy) | heavy |
| `validate_arc` | script | no | — |
| `summarize` | infer | **yes** (light) | light |

Orchestrator calls: **2** (the two `infer` steps). The `revise_scene` script's own model
call is the real work and is unchanged.

### 11.2 Epitome artifact example

See §4.2.

### 11.3 Measurement provenance

Every measured number in this document traces to
`reports/baseline-measurements-2026-10-26.md`, which lists its own verification steps.
The four prototypes are `/tmp/prompt_budget.py`, `/tmp/epitome_proto.py`,
`/tmp/flow_economics.py`, `/tmp/d11_threshold.py`, `/tmp/d10_verify.py`,
`/tmp/d10_proof.sh`, `/tmp/router_inject_replicate.py`, and `/tmp/router_models.py`.

---

## 12. Verification

- **`SPEC.md` unchanged** — mtime confirmed `Sep 14 18:51` before and after this task.
- **`.context/STATE.md` unchanged** — not edited.
- **No pack, scaffold, or domain manifest modified.**
- **No workboard card created or modified.**
- **File:line citations machine-verified** against the live source
  (`/tmp/verify_all_citations.sh` — every line below was asserted by `sed -n` + pattern match):
  - `conductor.py:405-407` — raw-offset JSON truncation (D11) ✔
  - `conductor.py:806-809` — unescaped `{{param}}` substitution (D10) ✔
  - `conductor.py:812` — home-dir expansion on the same command string ✔
  - `conductor.py:545` — `CONDUCTOR_GATE_CONTEXT_FILE` pattern to reuse ✔
  - `conductor.py:399` — list cap at 20 items ✔
  - `conductor.py:1085` — stdout reduced to a char count (D12) ✔
  - `conductor.py:450` — gate resolution order ✔
  - `conductor.py:792` — `ActionExecutor.execute` ✔
  - `conductor.py:1178` — state map regenerated every loop iteration ✔
  - `conductor.py:1286` — stdout stored in history ✔
  - `conductor.py:1400` — global `--model` flag ✔
  - `contextBudget.js:22` / `:62` / `:151` — `DEFAULT_RATIOS`, `calculate`, `trimTargets` ✔
  - `confidenceScorer.ts:221` / `:285` / `:382` / `:639` / `:673` — `runHookValidation`, `parseCodemapDir`, `scoreOutput`, `hook-validation`, `conductor-gates` ✔
  - `SPEC.md:917-928` — manifest field rules (no per-action model field) ✔
  - `SPEC.md:990` / `:1111` — the conductor/budget claim (D13) ✔
  - `SPEC.md:1104` — the 7×7 matrix table header ✔
- **Both JSON blocks validated** with `json.load` (flow spec and epitome example).
- **Corrections applied during drafting:** an earlier draft of the D11 threshold said
  "~9 scenes" from a harness that appended the truncation marker unconditionally; the
  corrected harness mirrors `compact()` exactly and the true threshold is **18 scenes**
  (live project: 15 — three to spare). The earlier figure is superseded.
- **Second correction — citation drift.** The first draft of this section cited
  `conductor.py:404-405`, `:391-392`, `:807-812`, `:939` and `SPEC.md:900-913`. Machine
  verification showed several were off by a few lines (`939` pointed at an unrelated
  `if not choices:`; `900-913` at a closing brace). All line references in this document
  were re-derived and are now asserted by script, not by eye.
- **Third correction — census arithmetic and a new defect (D16).** Re-deriving the
  census path-aware (rather than by file-level grep) produced two corrections:
  (a) the totals line "11 `script`, 1 `embed`, 5 `infer`" summed to 17 against 16
  actions — it double-counted the embed step. The correct split is **10 steps costing no
  generative model, 1 costing embedding only, 5 costing generative inference = 16**;
  (b) it exposed **D16** — the generative model is chosen *inside* the script, so a
  flow's per-step `tier` cannot control it (`idea-init.py:278` is the only one of the
  four generative scripts that accepts `--model`). The census is now presented on two
  axes — *flow axis* (what the flow does) and *cost axis* (what the command costs) —
  because conflating them is the main design trap here. Full derivation:
  `reports/baseline-measurements-2026-10-26.md` §4 and §4b.
- **Rejected input.** A delegated design pass returned savings figures
  ("`-1654 ch (92%)`", "`-1232 ch (56%)`", "`-1479 ch (80%)`") that do not reconcile with
  the measured baseline: 1654/9376 = 17.6% and 1654/2414 = 68.5%, neither of which is
  92%. That draft also cited `conductor.py:1689` and `:2103`, which do not exist in the
  1,506-line file, and conflated D10 (shell injection) with D11 (invalid JSON
  truncation). None of its figures or citations were used.
