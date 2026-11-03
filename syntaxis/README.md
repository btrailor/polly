# Syntaxis

**Syntaxis** is a local-first agent-augmentation toolkit. It provides six deterministic tools that improve the output quality of small local models (7B–32B parameters) without consuming AI tokens at consumption time.

## The tool suite

| Tool | What it does | Failure mode it fixes |
|---|---|---|
| **Packs** (Lexicon) | Versioned domain knowledge — patterns, techniques, skill-bundles — that a model loads and applies. | Domain ignorance: invented APIs, misused conventions, reimplemented utilities. |
| **Codemaps** | Compact, injectable codebase summary: file tree, export surfaces, dependency graph, type index, call graph. | Codebase blindness: invented functions, duplicated logic, getting lost in unfamiliar repos. |
| **Pre-validation hooks** | Deterministic shell scripts that check files for errors (syntax, imports, types, formatting) with an automatic retry loop. | Silent errors: syntax errors, bad imports, missing statements reaching the user unchecked. |
| **Confidence scoring** | Five weighted structural checks that produce a 0–1 quality signal for model output, driving router escalation. | Untrustworthy output: plausible-looking code that is structurally wrong. |
| **Scaffolds** | Domain-specific project templates that give a model a known-good starting structure instead of a blank file. | Cold-start waste: boilerplate, file layout, and import structure wasting tokens and introducing errors. |
| **Context budgets** | Per-domain token allocation that prevents injection material from exhausting the model's context window. | Context exhaustion: injection consuming the entire window, or injection too thin to help. |

All six tools are deterministic and token-free at consumption time. The only token cost is the injected material itself (pack patterns, codemap text, scaffold context), which the context budget calculator keeps within the model's window.

## Quick links

- **Framework spec**: `SPEC.md` (v2.0.0-draft — full tool suite)
- **API surface for consuming agents**: `API.md`
- **Scaffold spec**: `specs/scaffolds.md`
- **Context budget spec**: `specs/context-budgets.md`
- **Reference runtime**: `runtime/js/syntaxis-runtime.js`
- **Context budget calculator**: `runtime/js/contextBudget.js`
- **Codemap generator**: `~/.openclaw/workspace/syntaxis/codemap/codemap.sh`
- **Pre-validation hooks**: `~/.openclaw/workspace/hooks/`
- **Confidence scorer**: `~/.openclaw/workspace/polly-router/src/confidenceScorer.ts`

## Current packs

| Pack | Type | Description |
|---|---|---|
| `spatial-composition` | `technique` | Spatial composition moves for design engines. Self-growing via deterministic mutation and structural scoring. |
| `norns-lua` | `pattern` | Reusable patterns and constraints for monome norns Lua scripting, extracted from real failures. |

## Current scaffolds

| Scaffold | Domain | Description |
|---|---|---|
| `norns-script` | monome norns Lua | Single-file Lua script with correct lifecycle structure. |
| `design-engine` | Generative design | Design engine project with spatial composition pack integration. |
| `nodejs-generic` | Node.js | Generic Node.js project with linting, type checking, and formatting hooks. |

## Polly-Router integration

Syntaxis and Polly-Router integrate at two points:

1. **Confidence scoring → routing escalation.** The scorer inspects local model output before returning it. If the score falls below threshold, the router falls through to the next provider.
2. **Context budgets → model selection.** If the budget calculator determines the model window is too small for the domain, it emits an escalation warning that can trigger proactive routing to a larger model.

The integration is advisory, not hard-wired. Syntaxis produces signals; Polly-Router acts on them.

## Human-gated growth pipeline

```
Live pack
    │
    ▼
deterministic mutation ──► structural scoring ──► staging/
                                                  │
                                                  ▼
                                          Brett review artifact
                                                  │
                                                  ▼
                                           approved candidates
                                                  │
                                                  ▼
                                             live promotion
```

No candidate enters the live pack without explicit human approval. The pipeline consumes zero AI tokens for generation or scoring.

## Status

Project bootstrapped 2026-07-28. SPEC v2 (full tool suite) drafted 2026-08-12. See `.context/STATE.md` for current priorities and blockers.