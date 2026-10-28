---
title: "Polly Personas Are Skill Orchestrators That Invoke SKILL Framework Files Constitutionally"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - polly
  - personas
  - skill-framework
  - architecture
  - reference
  - constitutional
aliases:
  - "Polly persona architecture"
  - "SKILL framework Polly integration"
---

# Polly Personas Are Skill Orchestrators That Invoke SKILL Framework Files Constitutionally

*Design pattern for integrating the SKILL framework (github.com/btrailor/awesome-claude-skills) with Polly's persona system. Each persona maintains awareness of which skills are relevant to its domain and invokes them appropriately, with a constitutional layer governing when consultation is mandatory vs. optional.*

## Core pattern

SKILL framework = just-in-time knowledge retrieval (read skill files before executing domain tasks).
Polly personas = **skill orchestrators** — each knows which skills are relevant and invokes them.

**Domain-to-skill mapping:**
- **Sigils** persona → `/skills/python/`, `/skills/docker/`, `/skills/lua/`, `/skills/supercollider-engine/`
- **Signals** persona → `/skills/supercollider-performance/`, `/skills/norns/`, `/skills/ableton/`
- **Scrolls** persona → `/skills/markdown/`, `/skills/academic-writing/`, `/skills/pedagogy/`
- **Glyphs** persona → `/skills/affinity/`, `/skills/svg/`, `/skills/typography/`
- **Grids** persona → `/skills/obsidian/`, `/skills/docker/`, `/skills/hazel/`

## Constitutional layer for skill invocation

Define skill consultation requirements constitutionally (not manually per task):

```
Sigils persona:
- MUST consult docker skill before container operations
- SHOULD reference bash skill for complex scripting  
- MAY explore related infrastructure skills when stuck

Signals persona:
- MUST read SuperCollider engine skill before writing engines
- SHOULD consult norns skill for script architecture
- MAY reference modular synthesis skill for patch design
```

This prevents skill consultation becoming a manual decision each time — the persona's constitution handles it.

## Strategic minimalism over comprehensive library

**Option A (comprehensive):** Build extensive skill coverage across all domains. Creates high maintenance overhead. Risks documentation theater — skills that exist but don't get invoked because persona doesn't know when they're relevant.

**Option B (strategic minimalism, recommended):** Maintain only skills that demonstrably improve outputs for tasks you actually do repeatedly. Start with 5-10 core skills, expand when you hit actual friction.

Skills should emerge from doing, not precede it. Consistent with infinite games thinking: the goal is continuation of practice, not completeness of library.

## Constrained composition model for user-created personas

Rather than personas built from scratch, compose from validated components:
- **Base templates:** Collaborator, Teacher, Executor, Critic
- **Domain modules:** Signals expertise, Scrolls knowledge
- **Interaction traits:** Socratic, Direct, Exploratory
- **Context scopes:** Project-specific, Domain-wide, Cross-domain

Users combine these like modular synthesis — bounded possibilities that maintain coherence while enabling customization. The system prevents incoherent combinations.

## Implementation options

1. **Static configuration files** — JSON/TOML defining each persona's skill access, invocation rules
2. **Dynamic prompt templates** — Jinja-style templates injecting persona characteristics and skill references into system prompts
3. **RAG persona profiles** — Each persona has its own vector store slice with relevant context
4. **Behavioral weights** — Parameters adjusting model behavior per persona (temperature, top-p)

Constitutional layer stays frozen in base system. User personas inherit those constraints and layer additional specificity on top.

## Version control and quality control

**Skills:** Treat as code — git version them. As work evolves, skills need to evolve, but keep what worked. Use versioning or forking mechanisms.

**Personas:** Define as prompt templates with documentation. Test each new persona before activating. Validate both technically (does configuration make sense?) and experientially (does this actually work for you?).

**Context explosion risk:** Each persona needs enough context to be useful, but too much overlap means maintaining redundant information. This is a RAG architecture problem — how do personas share base context while maintaining distinct specialized knowledge?

## Prototype first

Simplest version: let users write custom system prompts. See what people build, what breaks, what patterns emerge. Then formalize the interface around what actually gets used.

*Domain: [[00_Sigils Hub]]*
