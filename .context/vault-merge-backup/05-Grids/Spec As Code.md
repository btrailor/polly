---
title: Spec As Code
created: 2025-12-01
updated: 2026-01-04
domain: grids, sigils
stage: knowledge
tags:
  - workflow
  - llm
  - code
  - systems-thinking
  - reference
aliases:
  - Spec-Driven Development
  - Specification First
---
  
 "spec as code" methodology represents a fundamental shift in LLM-assisted development—moving from reactive code generation to deliberate specification-first workflows. Here's what's emerging:

## Core Tension: Vibe Coding vs. Spec-Driven

Andrej Karpathy named "vibe coding" in early 2025—accepting everything the LLM generates, barely reading diffs, working around bugs through random changes. Fast, iterative, appropriate for throwaway prototypes. But Simon Willison's caveat matters: "Projects should be low stakes."

The spec-driven approach inverts this. Before any code generation, extended conversations develop comprehensive specifications that become the source of truth. Code becomes derivative—generated from intent, not the intent itself.

## The Specification Phase

The pattern that keeps appearing across implementations:

**Iterative Questioning**: Rather than brain-dumping requirements, LLMs ask one question at a time, building specification depth through structured exploration. Patrick Debois's approach: problem definition → user segments → use cases → features → UX flows → technical architecture → data models → edge cases → risks.

This can take 50+ questions before the specification feels complete. The goal isn't perfection—it's removing "reasonable ambiguity" so neither humans nor LLMs encounter implementation paralysis.

**Dual Specifications**: Vivek Haldar describes creating both a product spec and a software design doc before any code. The product spec captures what the system should do; the design doc captures how it's structured. Both documents get iterated in Claude Artifacts before execution begins.

**Specification Grounding**: Because LLM API calls are stateless, each interaction rebuilds context. Tools that obscure this context management fail. The spec must persist across sessions, providing continuity when conversations exceed single-session capacity or when switching between different specialized models.

## Why This Works

**Cognitive Load Distribution**: Specs externalize decision-making. Rather than holding system architecture, edge cases, data models, and testing strategy in working memory while also managing code generation, the spec handles memory while you handle orchestration.

**Session Continuity**: Complex projects exceed what fits in a single conversation. The spec becomes the artifact you reference when asking the LLM to implement specific components across multiple sessions.

**Team Alignment**: When multiple people (or multiple LLMs) work on a system, shared spec creates coordination without constant communication overhead.

**Verification Built In**: Specs define not just behavior but tests—how the system should act given various inputs and states. This enables generated code to be validated against intent automatically.

## Specification as Source of Truth

The radical move: making specs the primary artifact developers change. Not documentation that accompanies code, but the document code derives from.

When bugs appear or features change, you update the spec first. The LLM regenerates implementation from the updated spec, along with tests and documentation. Code becomes ephemeral, regeneratable.

This enables "adaptable software"—changing implementation language (Node to PHP) without changing intent. And "autonomous software"—framework updates or security patches that don't alter specification can be applied by regenerating code without human specification changes.

## Technical Implementation

**Information Architecture**: Don't pile everything into massive files. Use hierarchical structures—perhaps Backlog.md for chunked work breakdown, linked spec documents for different system layers.

**Context Management**: Tools exploring grep-based approaches over full RAG systems for structured text. LSP integration connects specs to actual code structure. Specialized agents get focused context rather than one mega-agent attempting to hold everything.

**Version Control**: Treat specs as code. Git version them. The patterns that make code reviewable make specs reviewable.

**Incremental Prompting**: Each generation step references current project state and asks for extension/modification, not rewriting. No orphaned code—every new piece connects to previously created interfaces. Final prompts focus on integration and wiring.

## The Limits

**Not Actually Stateless**: While promoted as making code regeneratable, practical reality differs. You need planning methods, not just specs. Breaking work into manageable chunks matters.

**Review Still Required**: Someone needs to know what good looks like. Tests provide safety nets but require either separate testing agents or humans who understand implementation quality and maintainability.

**Learning Curve**: This approach is "difficult and unintuitive" per Simon Willison. The patterns don't come naturally. People asking "what am I doing wrong?" when LLM coding disappoints usually lack these meta-patterns.

## Connection to Your Work

This maps to your reverse engineering methodology—start with success vision, define ideal process, then adapt actions. Spec-driven development starts with complete system vision before touching implementation.

It also connects to your finite/infinite games thinking. Vibe coding optimizes for completion (finite game). Spec-driven development optimizes for continuation—specs as living documents that enable ongoing system evolution rather than one-time delivery.

The teaching implication: these workflows embody progressive independence. Initial spec development requires heavy LLM collaboration. But over iterations, you internalize specification patterns—what questions expose hidden complexity, which architectural decisions require explicit documentation, how to structure specs for maximum LLM interpretability.

The real shift isn't about code quality or speed. It's about externalizing system thinking into artifacts that persist beyond working memory, enabling collaboration across time (future you), collaborators (other humans), and computation (multiple LLM sessions/agents).

  

[Claude is AI and can make mistakes. Please double-check cited sources.](https://support.anthropic.com/en/articles/8525154-claude-is-providing-incorrect-or-misleading-responses-what-s-going-on)

Claude
---

## Related

- [[Programming Wisdom]] — principles that underpin spec-driven work
- [[Custom LLMs]] — LLM infrastructure for spec-based workflows
- [[Against The Oracle]] — philosophical framing for LLM as collaborator not oracle
- [[Development Knowledge]] — concrete patterns that emerge from specs

*Domain: [[00_Grids Hub]]*
