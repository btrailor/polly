# Syntaxis Context Budgets Specification

**Version:** 2.0.0-draft
**Date:** 2026-08-12
**Author:** The Lexicographer
**Canonical project:** `~/.openclaw/workspace/projects/syntaxis/`

## 1. Overview

Small local models have limited context windows (4K–32K tokens). Syntaxis injects structured material — packs, codemaps, hooks output, scaffold context — into the prompt to improve model output quality. Without a budget calculator, two failure modes occur:

1. **Context exhaustion:** Injection material consumes the entire window, leaving no room for conversation history, the task itself, or model output. The model stalls or truncates.
2. **Injection starvation:** The injection is too thin to help. A norns Lua script with 500 tokens of pattern material and 28K tokens of empty context gets no benefit from the pack.

The context budget calculator solves this by allocating tokens across all injection sources deterministically, with a defined trim order when the total exceeds the model's window.

## 2. Budget model

The context window is divided into six allocation categories:

| Category | Description | Source |
|----------|-------------|--------|
| **patterns** | Pack pattern/technique entries injected into the prompt | Packs loaded by the runtime |
| **codemap** | Project structure summary (compact or full mode) | Codemap generator |
| **system** | System prompt — framework instructions, agent identity | Fixed overhead |
| **conversation** | Conversation history — prior turns | Runtime-managed |
| **task** | Current task payload — the user's request or current work item | Runtime-managed |
| **output** | Output reserve — tokens set aside for the model's response | Fixed overhead |

Each category gets a token allocation. The sum of all allocations must not exceed the model's context window.

### 2.1 Injection sources

- **Packs:** Each pack entry has a known token size at load time (pattern body length / 4 as a rough token estimate). The total packs allocation is the sum of injected entry sizes, capped by the budget.
- **Codemaps:** Two modes — *compact* (symbols + file tree, ~500–1500 tokens) and *full* (symbols + full file contents, ~2000–8000 tokens). The scaffold declares which mode to use.
- **Hooks:** Hook output is a fixed overhead — each hook produces a bounded diagnostic message (~50–200 tokens). Hooks are always included if enabled; their overhead is reserved first.
- **Scaffold context:** The scaffold's own context budget declaration provides default allocation guidance. This is the starting point for the calculator, not a hard override.
- **System prompt:** Estimated at 500–2000 tokens depending on agent complexity. This is a fixed cost.
- **Conversation history:** Grows over time. The budget calculator sets the maximum conversation history that fits after all other allocations.
- **Task payload:** The current task — typically 200–2000 tokens. This is a fixed cost.
- **Output reserve:** Set aside for the model's response. Minimum 10% of the context window, configurable.

### 2.2 Scaffold context budget declaration

Each scaffold declares a `contextBudget` in `scaffold.json`:

```json
"contextBudget": {
  "total": 8000,
  "allocation": {
    "packs": 3000,
    "codemap": 0,
    "conversation": 5000
  }
}
```

- `total` — the recommended total injection budget for this domain.
- `allocation.packs` — recommended max tokens for pack injection.
- `allocation.codemap` — recommended max tokens for codemap (0 = disabled).
- `allocation.conversation` — recommended max tokens for conversation history.

The `system`, `task`, and `output` categories are not in the scaffold declaration because they are runtime-determined, not domain-specific.

## 3. Calculator

### 3.1 Inputs

```js
calculate({
  modelWindow,     // number — total context window size in tokens
  domain,          // string — optional domain tag (e.g. 'norns', 'nodejs')
  scaffold,        // object — scaffold manifest (or null)
  scaffoldId,      // string — scaffold id to look up if scaffold not provided directly
  packs,           // array — loaded pack entries with token estimates
  codemap,         // object — { mode: 'compact'|'full', tokenSize: number }
  hooks,           // array — hook descriptors with token estimates
  systemPrompt,    // number — estimated system prompt token length
  taskPayload,     // number — estimated task payload token length
  outputReserve,   // number — desired output reserve (optional, defaults to 10% of window)
})
```

### 3.2 Outputs

```js
{
  allocations: {
    patterns: number,      // tokens allocated to pack patterns
    codemap: number,       // tokens allocated to codemap
    system: number,        // tokens allocated to system prompt
    conversation: number,  // tokens allocated to conversation history
    task: number,          // tokens allocated to task payload
    output: number,        // tokens reserved for model output
  },
  total: number,           // sum of all allocations
  warnings: string[],      // diagnostic warnings
}
```

### 3.3 Algorithm

1. **Reserve fixed costs first:** output reserve, system prompt, task payload. These are non-negotiable — if they don't fit, the model can't function.
2. **Reserve hooks overhead:** hooks are small and always-on if enabled.
3. **Determine domain defaults from scaffold:** If a scaffold is provided (or looked up by id), use its `contextBudget.allocation` as starting allocations for patterns, codemap, and conversation.
4. **Cap patterns at actual pack size:** The scaffold may allocate 3000 tokens for packs, but if the loaded packs only contain 1200 tokens of material, the excess returns to the pool.
5. **Cap codemap at requested size:** If codemap is disabled (mode is null or tokenSize is 0), allocation is 0.
6. **Give remaining budget to conversation:** Conversation history gets whatever is left after all other allocations.
7. **Trim if over budget:** If the sum exceeds the model window, trim in priority order (see §3.4).
8. **Generate warnings:** Warn if total exceeds window, if any source is starved (< 100 tokens when it should have more), or if the model window is too small for the domain.

### 3.4 Trim order

When the total allocation exceeds the model window, trim in this order (first trimmed first):

1. **conversation** — history is the most expendable; the model can work with recent context only.
2. **codemap** — a compact codemap or no codemap is better than no task payload.
3. **patterns** — reduce pack injection; the scaffold structure still provides guidance.
4. **task** — reduce task payload, but never below 200 tokens (a task must be describable).
5. **system** — reduce system prompt, but never below 200 tokens (minimum framing).
6. **output** — reduce output reserve, but never below 10% of the model window (the model must be able to respond).
7. **hooks** — hooks are never trimmed; they are small and critical for error catching.

### 3.5 Starvation warnings

A source is "starved" if its allocation is below 100 tokens but the source has material to inject. This indicates the model window is too small for the domain's needs. Starvation warnings are advisory — the calculator still returns allocations.

## 4. Integration

### 4.1 Scaffolds

Each scaffold's `contextBudget` provides domain-specific defaults. When `calculate()` receives a `scaffoldId`, the runtime looks up the scaffold manifest and extracts its `contextBudget.allocation` fields. When a scaffold is passed directly, the same extraction occurs.

The scaffold's `total` field is advisory — it tells the calculator "this domain typically needs N tokens of injection material." If the model window is smaller than `total + system + task + output`, the calculator will trim injection sources.

### 4.2 Packs

Pack entries have a `tokenSize` property (estimated as `Math.ceil(body.length / 4)` for pattern entries). The calculator sums the token sizes of all injected entries and caps the patterns allocation at this sum. If the scaffold allocates more than the actual pack material, the excess is reclaimed.

### 4.3 Codemaps

The codemap input specifies `mode` ('compact' or 'full') and `tokenSize` (estimated tokens for the generated codemap). If `mode` is null or `tokenSize` is 0, codemap allocation is 0. The calculator caps codemap allocation at `tokenSize`.

### 4.4 Hooks

Hooks are reserved first (after fixed costs) because they are small and critical. Each hook's `tokenSize` is typically 50–200 tokens. The total hooks allocation is the sum of all hook token sizes. Hooks are never trimmed.

### 4.5 Runtime integration

The `SyntaxisRuntime.calculateBudget(config)` method delegates to the `ContextBudget` calculator. When `scaffoldId` is provided in the config, the runtime looks up the scaffold manifest and passes the scaffold's `contextBudget` to the calculator. When `packs` are loaded in the runtime, their token sizes are computed automatically.

## 5. Escalation policy

When the calculator determines that the model window is too small for the domain (total injection exceeds window even after trimming conversation to zero), the warnings include an escalation recommendation:

- **Trim conversation to zero + still over:** Recommend a larger model window or a more compact domain configuration.
- **Any source starved (< 100 tokens):** Warn that the injection may be too thin to help.
- **Model window < 2000:** Warn that the window is too small for any meaningful Syntaxis injection.

The escalation policy is advisory. The runtime does not automatically switch models — that is the confidence scorer's job. The budget calculator provides the data; the confidence scorer acts on it.

## 6. Future directions

- **Dynamic rebalancing:** As conversation grows during a session, the calculator can be re-run to shrink injection sources and grow conversation allocation.
- **Pack priority:** Allow packs to declare priority levels so that high-priority patterns are kept when trimming.
- **Codemap refresh:** Track when the codemap was last generated and recommend refresh if files have changed.
- **Multi-model routing:** Use the budget calculation to decide whether a task fits a small model or needs escalation to a larger one.