# R7 Brief — Customizable Mental Models: Reasoning Frameworks for Polly

**Workboard card:** `4baadf80-a158-4871-ba76-9eadbc4f296d`
**Parent portfolio:** `89690c71-743e-4400-95e2-7f955b4d76b6`
**Researcher:** main
**Date:** 2026-08-12
**Status:** brief delivered

---

## 1. Executive Summary

Polly's core value is progressive autonomy—migrating complex reasoning from frontier models to local, personalized systems. While **Personas** define the *behavioral substrate* (who the agent is, what it owns), **Mental Models** provide the *cognitive lenses* (how the agent reasons about a specific class of problem).

This brief proposes a decoupled system where reasoning frameworks are treated as modular, user-definable "lenses" that can be attached to any persona. This allows a single agent (e.g., `the-researcher`) to switch from a "First Principles" lens to an "Infinite Game" lens without changing its core identity or domain ownership.

The deliverable defines the ontology of a mental model, its storage location in the Polly ecosystem, its integration with the Polly-Router and Mode system, and a schema for implementation.

---

## 2. Ontology of a Mental Model

A mental model is not a prompt; it is a structured set of heuristics used to bias information processing and decision-making.

### 2.1 The Components

| Element | Description | Example (First Principles) |
|----------|-------------|---------------------------|
| **ID & Name** | Unique identifier and human-readable label. | `first-principles` / "First Principles" |
| **Trigger Conditions** | Heuristics for when this model should be invoked (automatic or explicit). | "When existing solutions are suboptimal" or "User explicitly requests 'from scratch'". |
| **Moves/Heuristics** | The specific reasoning steps the model mandates. | 1. Deconstruct to fundamental truths. 2. Discard assumptions. 3. Rebuild from base. |
| **Anti-Patterns** | Common reasoning traps this model is designed to avoid. | Reasoning by analogy; accepting "that's how it's always been done". |
| **Examples** | Gold-standard reasoning traces using this model. | Case study of SpaceX reducing rocket costs. |
| **Provenance** | Source of the model (e.g., "Farnam Street", "User-defined", "Polly-extracted"). | "Farnam Street / Elon Musk" |

### 2.2 Distinction: Persona vs. Mental Model

| Feature | Persona (Behavioral Substrate) | Mental Model (Reasoning Framework) |
|----------|-------------------------------|-----------------------------------|
| **Focus** | Identity, Boundaries, Ownership | Process, Heuristics, Logic |
| **Duration** | Persistent (Session-long) | Ephemeral (Task-specific) |
| **Nature** | "I am the Archivist" | "I am reasoning via Optionality" |
| **File** | `SOUL.md`, `DOMAIN.md` | `mental-models/*.json` or `FRAMEWORKS.md` |

---

## 3. Architecture & Integration

### 3.1 Where it Lives

To ensure mental models are reusable across different personas, they should live in a **separate vault layer** rather than inside a persona's private workspace.

- **Primary Store:** `~/.openclaw/polly/mental-models/` (JSON manifests for programmatic routing).
- **Human-Readable Documentation:** A `Mental Models` folder in the Obsidian vault for long-form descriptions and examples.

### 3.2 Routing & Invocation

The Polly-Router decides which model to invoke based on three priority tiers:

1. **User Explicit (Highest):** `/model-lens first-principles` $\rightarrow$ Force-inject model.
2. **Agent Self-Selection:** Agent recognizes a problem class (via `DOMAIN.md` triggers) and requests the lens.
3. **Automatic Domain Routing (Lowest):** Router matches request keywords to the `applies_to_domains` field in the model manifest.

### 3.3 Interaction with Dual-Persona/Mode System

Mental models act as a **modifier** to the current Mode:
- **Mode** $\rightarrow$ Sets the *Hardware* (Model tier, Tool set).
- **Mental Model** $\rightarrow$ Sets the *Software* (Reasoning steps, Prompt emphasis).

*Example:* `Mode: Frontier` + `Lens: First Principles` $\rightarrow$ High-power model executing a rigorous deconstruction process.

---

## 4. Schema & Examples

### 4.1 Technical Schema (`mental-model.json`)

```json
{
  "model_id": "string",
  "name": "string",
  "version": "string",
  "description": "string",
  "trigger": {
    "domains": ["string"],
    "keywords": ["string"],
    "confidence_threshold": 0.7
  },
  "reasoning_framework": {
    "steps": ["string"],
    "constraints": ["string"],
    "anti_patterns": ["string"]
  },
  "prompt_injection": "string",
  "provenance": "string"
}
```

### 4.2 Example: Infinite Games Lens

- **ID:** `infinite-games`
- **Trigger:** Strategic planning, long-term relationship management, brand building.
- **Reasoning Steps:**
    1. Identify if the goal is "winning" (finite) or "continuing the play" (infinite).
    2. If infinite, shift metrics from "victory" to "sustainability" and "resilience".
    3. Identify how to bring more participants into the game.
- **Anti-Pattern:** Optimizing for a short-term win that kills the long-term game.
- **Prompt Inject:** "Reason through this using the Infinite Games framework. Prioritize the longevity of the system over the immediate victory of the transaction."

---

## 5. Integration Path (No Implementation)

1. **Manifest Layer:** Create the `~/.openclaw/polly/mental-models/` directory and populate with JSON manifests.
2. **Router Hook:** Update `polly-router` to include a `lens_probe` in the decision flow, checking for active lenses before finalizing the prompt.
3. **Prompt Assembler:** Modify the context packer to inject the `prompt_injection` string from the active mental model into the system prompt, positioned above the user request but below the persona substrate.
4. **CSDS Extension:** Add `define_mental_model` intent to the Conversational Self-Development Shell, allowing Brett to create new lenses via chat.
