---
title: "Spec-Driven LLM Development Makes the Specification the Primary Artifact Code Derives From"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - llm
  - development
  - spec-as-code
  - ai-tools
  - methodology
  - reference
aliases:
  - "spec as code"
  - "spec-driven development"
  - "vibe coding alternative"
---

# Spec-Driven LLM Development Makes the Specification the Primary Artifact Code Derives From

*The spec-driven approach inverts vibe coding: extended conversations develop comprehensive specifications before any code generation. Code becomes derivative — generated from intent, not the intent itself.*

## The core tension

**Vibe coding** (Andrej Karpathy, early 2025): Accept everything the LLM generates, barely read diffs, work around bugs through random changes. Fast for throwaway prototypes. Simon Willison's caveat: "Projects should be low stakes."

**Spec-driven**: Before any code, extended conversations develop specifications that become the source of truth. Appropriate for complex systems, multi-session projects, collaborative work.

## The specification phase

**Iterative questioning pattern** (Patrick Debois): Rather than brain-dumping requirements, the LLM asks one question at a time, building specification depth through structured exploration: problem definition → user segments → use cases → features → UX flows → technical architecture → data models → edge cases → risks. Can take 50+ questions before the spec feels complete.

**Dual specifications** (Vivek Haldar): Create both a product spec (what the system should do) and a software design doc (how it's structured). Both get iterated before execution begins.

**Specification as persistence**: Because LLM API calls are stateless, each interaction rebuilds context. The spec persists across sessions, providing continuity when conversations exceed single-session capacity or when switching between models.

## Why it works

- **Cognitive load distribution**: Specs externalize decision-making. You hold orchestration; the spec holds architecture, edge cases, data models, testing strategy.
- **Session continuity**: Complex projects exceed single conversation capacity. The spec is the artifact you reference when asking for specific component implementation across sessions.
- **Verification built in**: Specs define behavior and tests — generated code can be validated against intent automatically.

## The radical move: spec as source of truth

When bugs appear or features change, update the spec first. The LLM regenerates implementation from the updated spec. Code becomes ephemeral, regeneratable. This enables changing implementation language without changing intent.

## Practical structure

- Use hierarchical file organization (Backlog.md for chunked work breakdown, linked spec documents for different system layers)
- Git version specs as code
- Incremental prompting: each generation step references current project state and asks for extension/modification, not rewriting

## Connection to existing frameworks

Maps directly to [[Reverse Engineering]] as method — start with complete system vision, define ideal process, then adapt actions. Spec-driven development starts with complete system vision before touching implementation.

Also connects to [[Finite vs Infinite Games]]: vibe coding optimizes for completion (finite game). Spec-driven optimizes for continuation — specs as living documents enabling ongoing system evolution.

*Domain: [[00_Sigils Hub]]*
