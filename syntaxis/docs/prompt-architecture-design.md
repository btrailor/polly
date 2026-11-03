# Syntaxis Prompt Architecture: Tiered Injection for Local Models

**Version:** 1.0.0-draft
**Date:** 2026-08-26
**Author:** The Lexicographer (subagent draft for Brett review)
**Status:** DRAFT — awaiting Brett's review

---

## 1. Problem Statement: The Injection Contradiction

Syntaxis exists to make local models (7B–32B) produce better output by injecting structured procedural material — pattern packs, codemaps, hooks, scaffold context. The premise is sound: A/B validation showed 87.5% violation reduction on norns Lua tasks with the `norns-lua` pattern pack.

**The contradiction:** Local models have small context windows (32K for qwen2.5-coder:32b). The Hermes smoke tests (2026-08-24) demonstrated the anti-pattern:

| Platform | Identity (SOUL.md + guidance) | Tool schemas | Total system prompt |
|----------|-------------------------------|-------------|---------------------|
| CLI | 6.7 KB | 21.0 KB | ~28 KB (~7K tokens) |
| Telegram | 22.3 KB | 61.6 KB | ~84 KB (~21K tokens) |

For a 32K-token model, a 28K-token system prompt leaves 4K for conversation + task + output. A 22K-token system prompt (the measured Telegram figure including 82 skills' index at ~8 KB) leaves 10K — still wasteful for a trivial task like "list 3 vault domains."

**The failure mode is stuffing, not injection.** Every installed skill, every tool schema, every identity instruction is loaded into the system prompt regardless of whether the task needs it. A worker writing a norns Lua script gets the same 28K prompt as one summarizing a document. Syntaxis is supposed to do *targeted* injection — the right 2–4K of procedural material for the task, not everything the system knows.

This design doc resolves the contradiction by defining a tiered prompt architecture where:

1. A minimal base layer (always present, ~1.5K tokens) lets the model function as a competent worker.
2. A task layer (~2–4K tokens) is assembled by the router based on the classified task type, pulling only the relevant pack patterns and domain context.
3. An on-demand layer (tool-accessible, not prompt-injected) makes everything else available via tool calls when the model explicitly needs it.

---

## 2. Proposed Architecture: Three-Layer Injection

### 2.1 Layer 1: Base (always present, ~1.5K tokens)

The base layer is the minimum system prompt that lets a local model function as a worker. It contains:

| Component | Content | Tokens |
|-----------|---------|--------|
| **Agent identity** | 2–3 sentences: who you are, what you do | ~100 |
| **Tool interface** | Compact tool list (names + one-line descriptions, NOT full JSON schemas) | ~300 |
| **Output protocol** | How to report results, when to use tools vs. respond directly | ~200 |
| **Safety rails** | Don't exfiltrate, don't run destructive commands, ask when unsure | ~150 |
| **Task framing** | "You are working on: [task type]. Follow the injected procedures." | ~100 |
| **Syntaxis pointer** | "Procedural guidance is injected below. If you need more context, use the `syntaxis_lookup` tool." | ~50 |
| **Context budget notice** | "You have N tokens of conversation budget. Be concise." | ~50 |

**Total base layer: ~950–1,500 tokens** (model-dependent, see §3).

**What is NOT in the base layer:**
- Full tool JSON schemas (those are tool-accessible, summarized in the base)
- Skills index (8 KB / ~2K tokens in Hermes — eliminated entirely)
- SOUL.md / personality text (demoted to on-demand unless the task is conversational)
- Pack patterns / codemaps / hooks output (in the task layer, loaded by router)
- Agent workspace files (AGENTS.md, TOOLS.md, etc. — on-demand via `read` tool)
- Coding guidance, platform hints, plugin documentation (on-demand)

**Key insight:** The base layer replaces the "stable tier" in Hermes's current assembly (identity + tool guidance + platform hints + coding guidance = 6.7–22.3 KB) with a ~1.5K summary. Everything else moves to tool-accessible retrieval.

### 2.2 Layer 2: Task (router-assembled, ~2–4K tokens)

The task layer is assembled by the prompt assembler (a new Syntaxis component, see §4) based on the classified task type. It contains only the procedural material relevant to the task:

| Component | Content | Tokens | Source |
|-----------|---------|--------|--------|
| **Pack patterns** | Pattern entries from the relevant pack (e.g., norns-lua's 5 entries) | ~600–1,500 | Pack `.json` files |
| **Codemap** | Compact codemap for the target codebase (if coding task) | 0–1,500 | Codemap generator |
| **Hooks result** | Pre-validation hook output (if hooks are enabled for this task type) | 50–200 | Hook scripts |
| **Domain context** | Task-type-specific framing (e.g., "This is a norns Lua script. Follow the lifecycle pattern.") | ~100 | Capability manifest |
| **Scaffold pointer** | "Scaffold files are available at [path]. Use `read` to access them." | ~50 | Scaffold manifest |

**Total task layer: ~800–3,350 tokens** (task-type-dependent).

**Concrete example — norns-scripts task:**

The `norns-lua` pack has 5 pattern entries totaling ~3,433 tokens of raw JSON. But the `body` fields (the actual injection content) total ~3,063 tokens, with metadata (id, name, description, techniqueIds, requires) adding ~370 tokens. The assembler injects only the `body` fields with minimal framing:

```
## Norns Script Lifecycle
[body: 573 tokens]

## Norns Params
[body: 572 tokens]

## Norns Engine Interface
[body: 658 tokens]

## Norns Screen
[body: 549 tokens]

## Norns Clock
[body: 611 tokens]
```

Total: ~2,963 tokens of pattern bodies + ~100 tokens of section headers = ~3,063 tokens.

For a 32K model, this leaves ~27K for conversation, task, and output — ample. For the Hermes smoke test's trivial "list 3 vault domains" task, the task layer would be ~0 (no pack relevant), leaving the full ~30.5K for the task.

### 2.3 Layer 3: On-Demand (tool-accessible, not prompt-injected)

Everything that is not in the base or task layer is available via tool calls. The model can retrieve it when needed, but it doesn't consume context budget unless explicitly requested.

| Component | Tool | Content |
|-----------|------|---------|
| Full tool schemas | `tools.describe` (or implicit in tool-calling protocol) | Complete JSON schemas for any tool |
| Skills index | `syntaxis_lookup(category="skills")` | Available skills, descriptions, locations |
| SOUL.md / personality | `read("~/.openclaw/workspace/SOUL.md")` | Full identity, rules, preferences |
| Workspace files | `read(path)` | AGENTS.md, TOOLS.md, project STATE.md, etc. |
| Codemap (full mode) | `syntaxis_codemap(codebase, mode="full")` | Full symbol + file contents codemap |
| Pack entries (non-task) | `syntaxis_lookup(pack="spatial-composition")` | Pack entries not in the task layer |
| Memory / knowledge | `memory_search(query)` | Relevant past context |
| Web | `web_search(query)`, `web_fetch(url)` | External information |

**The on-demand layer is not a prompt component.** It is the set of tools the model can call to pull context into the conversation as needed. This is the fundamental shift: Syntaxis becomes a retrieval and assembly system, not a stuffing system.

### 2.4 Assembly flow

```
Request arrives
    │
    ├─ 1. Router classifies task type (existing capability manifest lookup)
    │
    ├─ 2. Prompt assembler builds system prompt:
    │     ├─ Base layer (always present, ~1.5K tokens)
    │     ├─ Task layer (pack patterns for classified task type, ~0–3K tokens)
    │     └─ (On-demand layer is implicit — tools are available, not injected)
    │
    ├─ 3. Budget calculator verifies total system prompt ≤ budget
    │     └─ If over: trim task layer (drop least-relevant pack entries first)
    │
    ├─ 4. Send to model with tool definitions
    │
    └─ 5. Model works, calling tools (read, syntaxis_lookup, etc.) as needed
```

---

## 3. Token Budget Model

### 3.1 Budget allocation per model

| Model | Context window | Base layer | Task layer | System total | Conversation | Task payload | Output reserve |
|-------|---------------|------------|------------|--------------|--------------|--------------|----------------|
| qwen2.5-coder:32b | 32,768 | 1,500 | 2,500 | 4,000 | 20,000 | 2,000 | 6,768 |
| Muse Glimmer 30B | 65,536 (per-slot) | 1,500 | 3,500 | 5,000 | 45,000 | 3,000 | 12,536 |
| Muse Glimmer 30B (128K) | 131,072 | 1,500 | 4,000 | 5,500 | 95,000 | 4,000 | 26,572 |
| Kimi K2.7/K3 (cloud) | 256K+ | 2,000 | 4,000 | 6,000 | 200,000+ | 4,000 | 46,000+ |

**Rationale for qwen2.5-coder:32b (32K window):**

- **Base layer: 1,500 tokens.** This is the minimum viable system prompt. It includes identity, compact tool list, output protocol, safety rails, and the Syntaxis pointer. Without this, the model cannot function as a worker.
- **Task layer: 2,500 tokens.** The norns-lua pack's 5 pattern bodies total ~3,063 tokens. With a 2,500-token budget, the assembler would inject 4 of the 5 most relevant patterns and make the 5th available via `syntaxis_lookup`. This is the right tradeoff: most norns scripts don't need all 5 patterns simultaneously. For simpler task types (e.g., summarization with no pack), the task layer is near zero.
- **System total: 4,000 tokens.** This leaves 28,768 tokens for conversation + task + output. The Hermes smoke test's "list 3 vault domains" would get a ~1.5K system prompt (base only, no task layer) — down from 28K.
- **Conversation: 20,000 tokens.** Ample for multi-turn coding work. The budget calculator trims this first when over budget (per existing trim order in the context budget spec).
- **Task payload: 2,000 tokens.** The task description, code context, or user request. Most tasks fit in 500–2,000 tokens.
- **Output reserve: 6,768 tokens.** ~21% of the window. A norns Lua script with comments is typically 1,500–3,000 tokens. This reserve is generous for single-file code generation.

**Rationale for Muse Glimmer (65K per-slot):**

Muse Glimmer's llama-server runs with `--ctx-size 131072` and `--parallel 2`, giving 65,536 tokens per slot. The larger window allows:
- Larger task layer (3,500 tokens): full norns-lua pack + compact codemap.
- Larger conversation (45,000 tokens): supports longer multi-turn sessions.
- Larger output reserve (12,536 tokens): supports multi-file generation.

### 3.2 Budget enforcement

The existing context budget calculator (`projects/syntaxis/runtime/js/contextBudget.js`, 240 lines) already implements the algorithm:

1. Reserve fixed costs (output, system, task payload)
2. Reserve hooks overhead
3. Determine domain defaults from scaffold
4. Cap patterns at actual pack size
5. Give remaining to conversation
6. Trim if over budget (conversation → codemap → patterns → task → system → output → hooks)

**What changes:** The "system" category in the current budget calculator is a single number. The new architecture splits it into base + task layers. The calculator needs to:

1. Accept `baseLayerTokens` and `taskLayerTokens` as separate inputs (not a single `systemPrompt` number).
2. The task layer is capped at the sum of relevant pack entry body sizes + codemap + hooks.
3. If base + task + conversation min + task payload + output reserve > model window, trim the task layer first (not conversation), because an over-stuffed task layer defeats the purpose.

**Updated trim order:**

1. **task layer (patterns)** — reduce pack injection; the base layer still provides framing
2. **conversation** — history is next most expendable
3. **task layer (codemap)** — drop the codemap; the model can call `syntaxis_codemap` if needed
4. **task payload** — never below 200 tokens
5. **base layer** — never below 1,000 tokens (minimum viable worker)
6. **output reserve** — never below 10% of model window
7. **hooks** — never trimmed

### 3.3 Concrete budget comparison: before vs. after

| Scenario | Before (Hermes CLI) | Before (Hermes Telegram) | After (Syntaxis) |
|----------|--------------------|--------------------------|-------------------|
| System prompt | ~28 KB (~7K tokens) | ~84 KB (~21K tokens) | ~4K tokens (base 1.5K + task 2.5K) |
| Available for work (32K model) | ~25K tokens | ~11K tokens | ~28.7K tokens |
| "List 3 vault domains" system prompt | ~28 KB | ~84 KB | ~1.5K tokens (base only) |
| Norns Lua script system prompt | ~28 KB + 0 pack | ~84 KB + 0 pack | ~4K tokens (base + norns-lua pack) |

---

## 4. Integration with the Capability Manifest

### 4.1 The manifest is the routing source — the prompt assembler is the injection source

The existing integration spec (§3) defines `capabilities.yaml` as the routing signal: the router checks the manifest to decide local vs. cloud. The prompt architecture adds a second consumer of the same manifest: the prompt assembler reads it to decide what to inject.

```
capabilities.yaml
    │
    ├─ Router reads: "Is this task type supported? → Route to local model"
    │
    └─ Prompt assembler reads: "What pack/scaffold/hooks are assigned to this task type? → Inject them"
```

### 4.2 Extended manifest schema

The existing manifest schema declares task types, their status, and the local model. The prompt assembler needs additional fields to know what to inject:

```yaml
capabilities:
  - domain: coding
    task_types:
      - id: norns-scripts
        status: active
        local_model: null  # inherit domain default
        # --- New: prompt assembly config ---
        prompt:
          pack: norns-lua              # pack to inject in task layer
          scaffold: norns-script         # scaffold for file generation
          codemap: null                 # no codemap (norns scripts are single-file)
          hooks: [lua-syntax-check, import-resolution-check]
          task_layer_budget: 3000       # max tokens for task layer
      - id: avr32-firmware
        status: active
        local_model: null
        prompt:
          pack: null                    # no pack yet (stub)
          scaffold: null
          codemap: aleph                # inject compact aleph codemap
          hooks: [lua-syntax-check]
          task_layer_budget: 1500       # codemap only, no pack
      - id: python-data
        status: beta
        local_model: null
        prompt:
          pack: null
          scaffold: null
          codemap: null
          hooks: []
          task_layer_budget: 0          # no task layer yet
  - domain: general
    task_types:
      - id: summarization
        status: active
        local_model: muse-glimmer
        prompt:
          pack: null
          scaffold: null
          codemap: null
          hooks: []
          task_layer_budget: 0          # base layer only
      - id: creative-writing
        status: active
        local_model: muse-glimmer
        prompt:
          pack: null                    # no pack yet; when built, add here
          scaffold: null
          codemap: null
          hooks: []
          task_layer_budget: 0
```

**Design decisions:**

1. **`prompt.pack`** references a pack ID (matching `pack.json`'s `packId`). The assembler loads the pack, extracts `body` fields from all entries, and injects them in the task layer. If the pack's total body tokens exceed `task_layer_budget`, the assembler injects the most relevant entries (see §4.3).

2. **`prompt.scaffold`** references a scaffold ID. The assembler does NOT inject scaffold files into the prompt — it injects a one-line pointer ("Scaffold files available at [path]. Use `read` to access them.") and the model pulls files on demand. This keeps scaffold templates (which can be 2–8 KB each) out of the system prompt.

3. **`prompt.codemap`** references a codebase name (matching the codemap registry). The assembler injects a compact codemap into the task layer. If the compact codemap exceeds the remaining task layer budget, it is omitted and the model is told to use `syntaxis_codemap` as a tool.

4. **`prompt.hooks`** lists hook IDs to enable for this task type. Hooks run after the model generates output (pre-validation), not during prompt assembly. Their token overhead (~50–200 tokens per hook) is reserved in the task layer budget.

5. **`prompt.task_layer_budget`** is the hard cap for the task layer. The assembler never exceeds this. If the pack + codemap + hooks + framing exceed it, the assembler trims in priority order: codemap first, then least-relevant pack entries.

### 4.3 Pack entry selection (when budget is tight)

When a pack's total body tokens exceed the task layer budget, the assembler selects entries by relevance. Selection heuristic:

1. **All entries** if total ≤ budget (common case for norns-lua: ~3,063 tokens ≤ 3,000 budget → drop 1 entry).
2. **Relevance scoring** if total > budget: score each entry by keyword overlap between the entry's `description` / `techniqueIds` and the task payload. Inject the top-N entries that fit.
3. **Always include "DO NOT" entries** — these are the highest-value patterns (they prevent known failure modes). If a pack entry's body contains a "DO NOT" section, it gets priority.

For the `norns-lua` pack with a 3,000-token budget:

| Entry | Body tokens | Has "DO NOT" | Priority |
|-------|------------|--------------|----------|
| norns-script-lifecycle | 573 | Yes | 1 (always include) |
| norns-params | 572 | Yes | 2 (always include) |
| norns-engine-interface | 658 | Yes | 3 (always include) |
| norns-screen | 549 | Yes | 4 (include if budget allows) |
| norns-clock | 611 | Yes | 5 (include if budget allows) |

Total: 3,063 tokens. Budget: 3,000. Drop `norns-clock` (611 tokens), inject 4 entries (2,452 tokens + ~100 headers = 2,552). The 5th entry is available via `syntaxis_lookup(pack="norns-lua", entry="norns-clock")`.

### 4.4 New tool: `syntaxis_lookup`

A new tool that lets the model retrieve pack entries, scaffold files, or other Syntaxis material on demand:

```typescript
// Tool definition (compact schema for the base layer's tool list)
syntaxis_lookup({
  pack?: string,      // pack ID (e.g., "norns-lua")
  entry?: string,     // specific entry ID (optional; omit for all entries)
  scaffold?: string,  // scaffold ID to list files for
  codemap?: string,   // codebase name to get codemap for
}): string            // returns the requested material as text
```

This tool is the bridge between the on-demand layer and the model. It is always available (declared in the base layer's compact tool list) but only invoked when the model needs material not in the task layer.

**Implementation:** This is a thin wrapper over the existing SyntaxisRuntime's `listEntries()` and `apply()` methods. The runtime already loads packs and can return entry bodies. The tool exposes this to the model via the standard tool-calling interface.

---

## 5. Migration Path from Uncontrolled Injection

### Phase 0: Baseline measurement (1 day)

Before changing anything, measure the current state:
1. Instrument the existing system prompt assembly to log the token count of each component (identity, tool schemas, skills index, etc.)
2. Run 3 representative tasks through the current pipeline and record: system prompt tokens, conversation tokens, output tokens, task success/failure
3. This baseline confirms the 28K/22K figures and establishes a "before" for comparison

**Deliverable:** `syntaxis/docs/baseline-measurement.md` with measured numbers.

### Phase 1: Base layer extraction (2–3 days)

Extract the base layer from the current system prompt:
1. Write a `base-layer.md` template that contains the ~1.5K-token base layer (identity, compact tool list, output protocol, safety rails, Syntaxis pointer)
2. Write a `prompt-assembler.js` that takes (baseLayer, taskLayer, toolDefs) and produces the final system prompt
3. The assembler replaces the current "stuff everything" approach with "base + task"
4. Run the same 3 tasks from Phase 0 and compare

**Key risk:** The base layer may be too thin for some task types. If the model can't function with ~1.5K of system prompt, increase to 2K and re-measure. The goal is the minimum viable base, not an arbitrary number.

**Deliverable:** `syntaxis/runtime/js/promptAssembler.js` + test suite.

### Phase 2: Task layer assembly (2–3 days)

Wire the task layer to the capability manifest:
1. Create `capabilities.yaml` with `prompt.*` fields for each task type (from the survey's known task types)
2. Extend `promptAssembler.js` to read the manifest, load the relevant pack, and inject pattern bodies
3. Implement the `syntaxis_lookup` tool (thin wrapper over SyntaxisRuntime)
4. Wire the assembler into the request pipeline (replacing the current system prompt construction)
5. Run the norns-lua A/B validation suite again with the new assembly — compare violation rate to the original 87.5% reduction

**Key risk:** The task layer may not select the right pack entries. If the A/B validation shows worse results than the original (which injected all 5 entries), increase `task_layer_budget` or improve the entry selection heuristic.

**Deliverable:** Updated `capabilities.yaml` + `promptAssembler.js` with task layer + A/B validation report.

### Phase 3: Budget enforcement (1–2 days)

Wire the context budget calculator to the new two-layer system:
1. Update `contextBudget.js` to accept `baseLayerTokens` and `taskLayerTokens` as separate inputs (not a single `systemPrompt` number)
2. Update the trim order (task layer patterns first, then conversation, then codemap)
3. Add a "budget report" to the assembler's output (logged, not shown to the model) showing how tokens were allocated

**Deliverable:** Updated `contextBudget.js` + test suite.

### Phase 4: On-demand layer tooling (2–3 days)

Build out the `syntaxis_lookup` tool and verify the model can use it:
1. Implement `syntaxis_lookup` as an OpenClaw tool (or Hermes plugin, depending on which system is the first consumer)
2. Test with a task that deliberately withholds a pack entry from the task layer (inject only 4 of 5 norns-lua entries) and verify the model calls `syntaxis_lookup` to get the 5th
3. Measure latency: the lookup should return in < 100ms (it's a file read, not an API call)

**Deliverable:** Working `syntaxis_lookup` tool + test results.

### Phase 5: Hermes integration (if applicable, 3–5 days)

If Hermes is the first consumer:
1. Replace Hermes's `system_prompt.py` assembly with a call to the Syntaxis prompt assembler
2. The assembler produces the base + task layers; Hermes's tool schemas are NOT injected (they become tool definitions, which the model discovers via the tool-calling protocol, not via system prompt text)
3. Run the smoke tests again (the same "list 3 vault domains" and decompose tasks) and compare system prompt size and task success rate

**Deliverable:** Hermes integration PR + smoke test comparison report.

### Phase timeline

| Phase | Duration | Dependency | Deliverable |
|-------|----------|------------|-------------|
| 0: Baseline | 1 day | None | Measurement report |
| 1: Base layer | 2–3 days | Phase 0 | promptAssembler.js + base layer |
| 2: Task layer | 2–3 days | Phase 1 | capabilities.yaml + task layer assembly |
| 3: Budget | 1–2 days | Phase 2 | Updated context budget calculator |
| 4: On-demand | 2–3 days | Phase 2 | syntaxis_lookup tool |
| 5: Hermes | 3–5 days | Phases 1–4 | Hermes integration + smoke test |
| **Total** | **11–17 days** | | |

Phases 3 and 4 can run in parallel with Phase 2 (they have different dependencies).

---

## 6. What Already Exists vs. What Must Be Built

| Component | Status | Location | What's needed |
|-----------|--------|----------|---------------|
| Pack loading & entry extraction | **Complete** | `projects/syntaxis/runtime/js/syntaxis-runtime.js` (929 lines) | Nothing — the runtime already loads packs and can return entry bodies |
| Context budget calculator | **Complete** | `projects/syntaxis/runtime/js/contextBudget.js` (240 lines) | Update to accept split base/task layer inputs; update trim order |
| Context budget tests | **Complete** | `projects/syntaxis/runtime/js/contextBudget.test.js` (366 lines) | Update tests for new input shape |
| Capability manifest format | **Defined in spec** | `projects/polly/.context/syntaxis-router-integration-spec.md` | Create `capabilities.yaml` file with new `prompt.*` fields |
| Pack entries with body content | **Complete** | `projects/syntaxis/packs/norns-lua/patterns/*.json` | Nothing — body fields are the injection content |
| Codemap generator | **Complete** | `syntaxis/codemap/codemap.sh` (778 lines) | Nothing — compact mode already exists |
| Pre-validation hooks | **Complete** | `hooks/*.sh` | Nothing — hooks run post-generation, not during assembly |
| Scaffold manifests | **Complete** | `projects/syntaxis/scaffolds/*/scaffold.json` | Add `contextBudget` field (currently NOT SET in all 3 scaffolds) |
| Confidence scorer | **Complete** | `polly-router/src/confidenceScorer.ts` (482 lines) | Nothing — operates post-generation |
| **Prompt assembler** | **Does not exist** | — | **New file:** `syntaxis/runtime/js/promptAssembler.js` |
| **`syntaxis_lookup` tool** | **Does not exist** | — | **New tool:** thin wrapper over SyntaxisRuntime |
| **Base layer template** | **Does not exist** | — | **New file:** `syntaxis/docs/base-layer.md` |
| **`capabilities.yaml`** | **Does not exist** | — | **New file:** `syntaxis/capabilities.yaml` |
| **Router → assembler wiring** | **Does not exist** | — | Integration code in Polly-Router or Hermes |

---

## 7. Open Questions

### 7.1 Base layer calibration

The 1.5K-token base layer is a hypothesis. It needs empirical validation:
- Can a 32B model function competently with 1.5K tokens of system prompt?
- What is the minimum tool interface description that lets the model use tools without full JSON schemas? (The tool-calling protocol already provides schemas to the model — does the system prompt need to repeat them?)
- Does the base layer need task-type-specific framing, or is a generic "follow the injected procedures" sufficient?

**Proposed experiment:** Run 10 norns Lua tasks with (a) current 28K system prompt, (b) 1.5K base + 3K task layer, (c) 1.5K base only. Compare violation rate and task success.

### 7.2 Tool schema injection vs. tool-calling protocol

Modern tool-calling APIs (OpenAI-compatible, which Ollama exposes) provide tool schemas as a separate parameter to the model, not in the system prompt. If the model discovers tool schemas via the tool-calling protocol, the 21–62 KB of tool schema text in the Hermes system prompt is redundant.

**Question:** Does removing tool schemas from the system prompt and relying solely on the tool-calling protocol degrade model performance? This needs testing per model. Some local models may benefit from tool descriptions in the system prompt even if the protocol also provides them.

**If schemas can be removed:** The system prompt drops by 21–62 KB (the largest single component). This alone solves the budget problem for most tasks.

### 7.3 Entry selection heuristic

The current proposal uses keyword overlap between entry descriptions and the task payload. This is crude:
- Does the model perform better with all entries injected (even if some are irrelevant) or with a focused subset?
- Should the entry selection consider conversation history (e.g., if the model already called `syntaxis_lookup` for an entry, don't re-inject it)?
- Should there be a "core" set of entries that are always injected regardless of budget (e.g., the lifecycle pattern for norns scripts)?

**Proposed:** Start with "inject all entries if they fit; drop by relevance score if they don't." Measure with A/B validation. Refine the heuristic only if the data shows it matters.

### 7.4 Hermes vs. OpenClaw as first consumer

The design is framework-agnostic, but implementation must target one first:
- **Hermes:** The smoke tests showed the 28K/22K problem most acutely. Hermes's `system_prompt.py` is the assembly point. But Hermes is a third-party codebase — changes are patches that may be overwritten on update.
- **OpenClaw:** The agent system prompt is assembled by the gateway. OpenClaw is the home system, so changes are first-class. But OpenClaw's current system prompt (for this subagent) is ~15K chars (~3.75K tokens) — already more reasonable than Hermes's 28K. The problem is less acute.

**Recommendation:** Start with OpenClaw as the first consumer (lower friction, home codebase), validate the architecture, then port to Hermes as a plugin or patch.

### 7.5 Multi-turn session budget dynamics

The budget calculator runs at prompt assembly time (the start of a conversation). But conversation history grows over a session:
- Should the budget calculator re-run mid-session to shrink the task layer and grow conversation?
- Should the task layer be "sticky" (injected once, kept for the session) or "refreshable" (re-evaluated per turn)?
- If the model calls `syntaxis_lookup` to retrieve a pack entry that was trimmed from the task layer, does that entry's content count against the conversation budget?

**Proposed:** Start with "assemble once at session start, task layer is sticky." Monitor for budget exhaustion in long sessions. Add dynamic rebalancing if it becomes a problem.

### 7.6 Scaffold `contextBudget` fields are unset

All 3 existing scaffolds (`norns-script`, `design-engine`, `nodejs-generic`) have `"contextBudget": {}` — the field exists in the spec but was never populated. The prompt assembler needs these values to know the task layer budget per domain. This should be fixed as part of Phase 2:

```json
// norns-script/scaffold.json
"contextBudget": {
  "total": 4000,
  "allocation": {
    "packs": 3000,
    "codemap": 0,
    "conversation": 20000
  }
}
```

### 7.7 Interaction with OpenClaw's workspace hardening standard

OpenClaw's workspace hardening standard requires SOUL.md, IDENTITY.md, DOMAIN.md, TOOLS.md, PROCEDURES.md, STATE.md, AGENTS.md in each agent workspace. These files are currently injected into the system prompt (the "Project Context" section visible in this very session). Under the new architecture:
- These files move to the on-demand layer (the model can `read` them when needed).
- The base layer contains a one-line pointer: "Workspace files are available at `~/.openclaw/workspace-[agent]/`. Use `read` to access them."
- This is a significant change that may reduce agent performance if agents rely on workspace files being in context.

**Question:** Should workspace files stay in the base layer (adding ~3–5K tokens) or move to on-demand? Test with and without.

### 7.8 Codemap as a tool vs. injected content

The compact codemap for the aleph codebase is ~12.5K tokens. For a 32K model, injecting it consumes 38% of the context window. The design proposes:
- Inject a compact codemap in the task layer (up to `task_layer_budget` tokens).
- If it doesn't fit, omit it and tell the model to use `syntaxis_codemap` as a tool.
- The model calls the tool with a query (e.g., "show me the AVR32 build system") and gets a filtered codemap section.

**Question:** Does a 32B model use a codemap tool effectively, or does it need the codemap in-context to navigate a codebase? This is the same question as §7.1 but for codebase context rather than pack patterns.

**Proposed:** A/B test: (a) inject compact codemap in task layer, (b) provide codemap as tool only. Compare task success rate on aleph AVR32 tasks.

---

## 8. Summary

| Aspect | Current state | Target state |
|--------|--------------|--------------|
| System prompt size | 28K tokens (CLI), 22K tokens (Telegram) | 1.5–4K tokens (base + task) |
| Injection strategy | Stuff everything | Tiered: base (always) + task (router-assembled) + on-demand (tool-accessible) |
| Pack injection | None (packs exist but not wired to prompt) | Relevant pack entries injected by task type, budget-capped |
| Tool schemas | 21–62 KB in system prompt | Tool-calling protocol (0 tokens in system prompt) |
| Skills index | ~8 KB in system prompt | `syntaxis_lookup` tool (0 tokens in system prompt) |
| Workspace files | ~3–5K in system prompt | On-demand via `read` (0 tokens in system prompt) |
| Budget enforcement | None (stuffing) | Context budget calculator with split base/task layers |
| Codemap | Not injected | Compact in task layer (if budget allows) or tool-accessible |
| Hooks | Not in prompt (run post-generation) | Same — hooks are post-generation, overhead reserved in budget |

The architecture turns Syntaxis from a stuffing system into a retrieval and assembly system. The capability manifest becomes the single source of truth for both routing (local vs. cloud) and injection (what goes in the task layer). The context budget calculator enforces hard limits. The `syntaxis_lookup` tool makes everything else available on demand without consuming context budget.

---

## Revision history

- 2026-08-26: Initial draft