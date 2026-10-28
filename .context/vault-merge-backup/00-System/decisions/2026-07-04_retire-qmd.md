---
stage: human
---
# Decision: Retire QMD in favor of the Polly Knowledge Skill

**Date:** 2026-07-04
**Status:** Decided
**Decision-makers:** Brett (directive), Polly main agent + subagent (execution)
**Related work:** Workboard card `3115e4ca-8074-4f8b-a8da-afefc4a6bd16` — Phase 0 — Knowledge Layer Ground Truth

---

## Context

QMD (`@tobilu/qmd`) was the original local hybrid search engine for the Obsidian vault. It provided BM25 + vector retrieval and was used by the `polly-router` vault probe to produce DIRECT/ADJACENT/ABSENT routing signals. As the Polly Knowledge Skill matured, it became clear that a dedicated, OpenClaw-native retrieval layer would be more maintainable and better aligned with the agent architecture.

## Decision

1. **QMD is retired.** The Polly Knowledge Skill (`knowledge` tool) is the canonical retrieval layer.
2. **Default collection is `vault`**, backed by `/Volumes/polly-workspace/vault`.
3. **Bridge collection `wiki`** is available for explicit queries against the compiled wiki at `~/.openclaw/wiki/main`.
4. **Agents and router code must call the Knowledge Skill API** at `http://127.0.0.1:4201/search` instead of the QMD MCP/HTTP daemon (port 8181).

## Consequences

- **Positive:** Single retrieval surface, per-request collection selection, fresh FAISS indexes rebuilt for vault and wiki, chat-history vectors purged, no Ollama dependency for reranking.
- **Risk:** Legacy references to QMD may remain in older specs (e.g., [[polly-router-build-log-2026-05-07]], [[polly-route-intelligent-routing-proxy-spec.md]]). These should be updated only when those documents are next revised, to avoid rewriting history.
- **Operational:** The QMD MCP daemon process is intentionally left running until the next host restart; no process was killed during this migration.

## Archive

- QMD index: `vault/10-Archive/qmd-retirement_2026-07-04/index.sqlite.gz`
- QMD config: `vault/10-Archive/qmd-retirement_2026-07-04/index.yml`

## Updated references

- `~/.openclaw/workspace/USER.md` — Knowledge Base section now points to Knowledge Skill.
- `vault/polly-openclaw-guide.md` — QMD Knowledge Search section now marked retired and points to Knowledge Skill.

## Acceptance

Acceptance tests on 2026-07-04 confirmed:

- 5 vault queries returned top results from `/Volumes/polly-workspace/vault`.
- 1 wiki query returned results from the `wiki` collection.
- API health endpoint reports both `vault` and `wiki` collections ready.
