---
title: "Polly Memory Architecture — Hierarchical Retrieval Beyond Simple Vector Search"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - polly
  - memory
  - rag
  - architecture
  - local-llm
  - reference
  - vector-search
  - knowledge-graph
aliases:
  - "Polly memory architecture"
  - "hierarchical LLM memory"
  - "HyDE retrieval"
---

# Polly Memory Architecture — Hierarchical Retrieval Beyond Simple Vector Search

*Advanced memory patterns for Polly's edge-native architecture. Current RAG approach treats everything as semantic lookup — production systems use tiered memory with different retrieval strategies for different memory types.*

## Architectural patterns to implement

### Hierarchical memory tiers

Production systems use: working memory (current context), episodic memory (conversation sessions), semantic memory (factual knowledge), procedural memory (how-to patterns). **Key insight:** different retrieval strategies for different memory types.

Your current RAG likely treats everything as semantic lookup. Procedural knowledge ("how Brett solves X type of problem") needs different indexing than factual knowledge ("Brett uses SuperCollider").

### Memory consolidation via summarization

Rather than storing raw conversation history: periodically compress sessions into hierarchical summaries → immediate facts → session themes → long-term patterns. Retrieval searches both raw data AND compressed representations at different abstraction levels.

### Graph-based memory networks

Vector embeddings capture similarity but lose relationships. Maintain knowledge graphs alongside embeddings: nodes are concepts, edges are relationships (temporal, causal, categorical). When retrieving, traverse the graph to pull in related context that pure semantic search would miss.

For five domains: explicitly model how insights in Signals inform work in Sigils. Connections you've previously made should be surfaced, not just embedding similarity.

## Retrieval innovations

### Hypothetical Document Embeddings (HyDE)

Instead of embedding your query directly: generate a hypothetical ideal answer first, embed *that*, then search. Bridges the semantic gap between questions and stored knowledge.

"How should I approach X?" becomes → "Brett would approach X by considering..." → search for *that*

### Contextual retrieval with chunk enrichment

Before embedding chunks, prepend context: "This is Brett's note about SuperCollider pattern sequencing in the context of his norns development work." The chunk itself might just say "Use Pbindef for temporal patterns," but enrichment makes it findable when asking about norns workflow.

### Adaptive retrieval strategies

Query classification determines retrieval approach:
- Factual questions → dense retrieval
- Exploratory questions → reranking with multiple passes  
- Procedural questions → search for similar problem-solving patterns

"What's my NAS IP?" (single fact) vs. "How should I structure Polly's persona system?" (architectural reasoning requiring multiple memory types) need completely different retrieval strategies.

## Memory updating and conflict resolution

### Temporal decay and relevance weighting

Facts stay relevant; opinions and approaches evolve. Track when information was created, last accessed, and confidence level. Weight recent information for mutable beliefs; preserve older for factual history.

### Contradiction detection

When new information conflicts with existing memory, flag it explicitly rather than overwriting. Surface: "Earlier notes indicated X, but recent work suggests Y — resolve?" Prevents silent degradation from context drift.

### Memory validation loops

Periodically surface stored memories: "I have this recorded about your Docker setup — still accurate?" Combats internally consistent but externally wrong models.

## What's missing from current Polly approach

**Persona-specific memory partitioning:** Each persona has access to shared factual memory but maintains separate working memory and contextual interpretation. Sigils persona doesn't need full Scrolls pedagogical reflections, but should know they exist.

**Cross-domain link discovery:** When working in Signals, system should proactively suggest relevant Glyphs systems thinking or Sigils code patterns — not because semantically similar to query, but because you've previously linked them. Track *your* connection-making, not just embedding similarity.

**Procedural memory for practice patterns:** Your 10 core practices aren't just concepts — they're repeatable workflows. Store as structured procedures with decision trees. When stuck, Polly retrieves relevant *process patterns* you've successfully applied before.

**Anti-patterns in current approach:** Over-indexing on completeness (store everything) versus utility (store what enables continuation). Memory systems fail when retrieval returns too much context. Start narrow, widen strategically.

## Key architectural challenge

Most memory systems optimize for factual QA ("What did I say about X?"). Your use case is more complex — supporting polymathic practice across domains with different epistemological needs. Code wants precision, audio programming wants exploratory breadth, pedagogy wants dialectical synthesis. Single retrieval strategy won't serve all three.

*Domain: [[00_Sigils Hub]]*
