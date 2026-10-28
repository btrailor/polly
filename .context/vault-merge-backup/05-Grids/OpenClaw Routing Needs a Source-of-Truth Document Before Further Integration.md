---
title: "OpenClaw Routing Needs a Source-of-Truth Document Before Further Integration"
created: 2026-08-13
updated: 2026-08-17
domain: grids
stage: principle
tags:
  - openclaw
  - routing
  - poly-router
  - syntaxis
  - systems
  - verification
  - cognitive-debt
aliases: []
pocket_source: pocket-ai
pocket_conversation_date: "2026-08-13"
pocket_conversation_title: "Unifying OpenClaw Routing Layers"
pocket_fragment_source: summary.md
bloomed: 2026-08-17
---

# OpenClaw Routing Needs a Source-of-Truth Document Before Further Integration

*The OpenClaw infrastructure unification project has reached "cognitive debt" — the complexity of subsystems has outpaced current tracking methods, necessitating a shift from raw execution to systematic verification and architectural legibility.*

---

## Infrastructure Architecture

The ecosystem relies on a tiered routing logic designed to prioritize local model autonomy and specialized task execution.

### Poly Router (The Routing Layer)
- **Primary logic:** Prioritizes local models when capable of the task
- **Knowledge retrieval:** Utilizes RAG to search a local knowledge base. If a hit is found, the query is routed locally
- **Current state:** Theoretical/experimental; not yet in active production. Underlying knowledge base is suffering from "decay" and requires maintenance

### Syntaxis (The Task-Specific Layer)
- **Function:** Improves local model performance on complex tasks (e.g., code generation)
- **Lexicon:** Subsystem for reusable patterns and code maps extracted from complex codebases
- **Integration goal:** Poly Router must recognize tasks within the Syntaxis domain and route to local models (e.g., Qwen 2.5 Coder) with defined fallbacks (e.g., Kimi K3/K2.7)

## Critical Blind Spots

- **Tracking failure:** Current reliance on "agent session follow-ups" and workboard cards is insufficient. Project state is "lost in the weeds"
- **Verification gap:** Distrust in agent's self-reported "green checkboxes." No systematic mechanism to verify completed work meets functional standards
- **Resource constraints:** 90% of weekly Ollama Pro budget consumed. Development paused until budget reset
- **Human-in-the-loop (HITL):** Desperate need for a testing protocol involving human verification before production

## Operational Directives

1. **Legibility Audit:** Analyze the current state of the unification project and present in structured format
2. **Protocol Design:** Build a "tracking class" or formal protocol to replace fragmented workboard cards
3. **HITL Testing:** Establish a systematic testing suite requiring manual human sign-off
4. **KB Maintenance:** Perform upkeep on the decaying RAG knowledge base

## Mindmap

- Poly Router Integration Strategy
  - Prioritize local models for RAG-based queries
  - Implement fallback routing for local model failures
  - Address decaying knowledge base maintenance needs
- Syntaxis System Optimization
  - Utilize Lexicon layer for reusable code patterns
  - Research pre-validation hooks for complex tasks
  - Link Syntaxis instructions to Poly Router logic
- Project Management and Verification
  - Develop status tracking protocol for agent sessions
  - Implement human-in-the-loop testing requirements
  - Audit automated test results for quality assurance
- Resource and Timeline Constraints
  - Manage 90% consumed weekly AI token budget
  - Pause development until budget resets on Sunday

---

## Related

- [[Syntaxis Lexicon Extracts Frontier Model Patterns for Local Model Reuse]] — the Lexicon subsystem
- [[00_Grids Hub]] — systems and infrastructure domain
- [[00_Sigils Hub]] — the code that implements routing

*Domain: [[00_Grids Hub]]*