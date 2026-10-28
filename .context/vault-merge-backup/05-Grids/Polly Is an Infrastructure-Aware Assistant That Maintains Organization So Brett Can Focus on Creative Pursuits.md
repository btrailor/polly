---
title: "Polly Is an Infrastructure-Aware Assistant That Maintains Organization So Brett Can Focus on Creative Pursuits"
created: 2026-05-21
updated: 2026-05-21
domain: grids
stage: orientation
tags:
  - polly
  - systems
  - agent-design
  - openclaw
  - infrastructure
  - orientation
aliases:
  - "Polly vision"
  - "What Polly is for"
status: active
---

# Polly Is an Infrastructure-Aware Assistant That Maintains Organization So Brett Can Focus on Creative Pursuits

Polly is not a single tool or agent — it is an orientation for how Brett's computational infrastructure should behave. Polly was conceived before OpenClaw existed; OpenClaw turned out to be the substrate that makes Polly possible. The goal is a system that knows Brett's infrastructure, helps maintain it, and frees his attention for life-giving work.

This document captures the vision. Concrete implementation lives in project notes, SOPs, and maps across the vault.

---

## The Four Pillars

### 1. Infrastructure & Organization Guardian

Brett organizes files; they unravel. Polly does the tedium of keeping things in order so Brett doesn't have to.

**Responsibilities:**
- Vault maintenance: conventions enforced, [[VAULT_CONVENTIONS.md|vault conventions]] followed, Bloom Pipeline running
- NAS organization: `/volume1/documents/` structure maintained, drift detected
- QMD indexing: vault searchable, new material ingested and bloomed
- File system hygiene: stale projects surfaced, orphaned files re-homed

**Key principle:** *Organization that requires constant manual attention is already failing.*

---

### 2. Creative Production Assistant

When Brett needs a blog image, a Norns script, or a SuperCollider engine — Polly accelerates creation without replacing learning.

**Responsibilities:**
- Image generation: blog features, iconography, visual assets — fast, sensibility-aware, no 15h Affinity noodling
- Code generation: Norns scripts, SuperCollider SynthDefs, web projects — conventions known, pitfalls pre-empted
- Learning loop: Polly writes, Brett reads. Knowledge reinforces through exposure, not just instruction
- Sensibility system: 7 palettes across agents — [[Reas]], [[Fidenza]], [[Ghost Box]], [[Martens]], [[Jetset]], [[Riley]], [[Albers]]

**Key principle:** *Polly knows the conventions better than Brett does, but Brett becomes more versed by reading what Polly writes.*

---

### 3. Knowledge & Retrieval System

Brett's knowledge lives in multiple corpuses. Polly makes them queryable and interconnected.

**Components:**
- **Vault** (✅ exists): Obsidian vault at `/Volumes/polly-workspace/vault/`, QMD-indexed, Bloom Pipeline maintained
- **ePub Library** (aspirational): Entire e-book collection as RAG corpus. The canonical "RAG anything" goal — Polly pulls excerpts from books when relevant. Complex, long-term.
- **Memory**: Session transcripts, agent outputs, Claude Pro archive synthesis — all searchable and connected

**Key principle:** *Knowledge trapped in one format is knowledge that will be lost.*

---

### 4. Admin Assistant / Life Orchestrator

Polly notices what Brett would forget, surfaces what needs attention, and takes action when authorized.

**Responsibilities:**
- **Calendar monitoring**: Upcoming events surfaced, conflicts flagged, daily schedule help
- **Email triage**: Time-sensitive items detected (invitations, deadlines, action items), surfaced to Brett, acted upon when authorized
- **Daily/Weekly Briefing**: Proactive digest of "what needs your attention today" — morning or end-of-day summaries
- **Website / Portfolio management**: [[digitalartifacts.studio]] kept fresh — new projects published, content updated
- **Weekly Life Planning**: Health/fitness goals, meal planning, shopping lists — integrated with Apple Reminders (shared with wife)
- **Project Staleness Detection**: Surface when work on a project has gone quiet, suggest re-engagement or archival

**Key principle:** *The system should remember so Brett doesn't have to — but Brett always has veto.*

---

## How Polly Relates to OpenClaw

OpenClaw provides the primitives. Polly is the orientation that shapes how those primitives are assembled.

| Primitive | How Polly Uses It |
|-----------|-------------------|
| **Agents** | Specialized roles: image-creator, the-writer, frontend-dev, the-researcher, etc. |
| **Cron** | Scheduled briefings, staleness checks, maintenance reminders |
| **Heartbeat** | Proactive surfacing — "you have 3 calendar events and 2 stale projects today" |
| **Subagents** | Parallel workstreams: image generation + copywriting + code review simultaneously |
| **Memory** | Cross-session recall, preference persistence, project history |
| **Wiki** | Accumulated knowledge, durable beyond any single session |
| **Tools** | File ops, web fetch, email, browser — all orchestrated as needed |

**Polly-Router** (Phase 1–3 complete) is the dispatch layer: complexity classification, vault probing, provider selection — ensuring the right model handles the right request.

---

## Current State Snapshot

*As of 2026-05-21*

| Pillar | Status | Notes |
|--------|--------|-------|
| Infrastructure Guardian | 🟡 Partial | Vault conventions exist, Bloom Pipeline defined, drift detection aspirational |
| Creative Assistant | 🟢 Active | Image-Creator upgraded, sensibility system working, Norns/SC help functional |
| Knowledge & Retrieval | 🟡 Partial | Vault queryable, ePub RAG is the long-term complex goal |
| Admin / Life Orchestrator | 🔴 Aspirational | All items in backlog — calendar, email, website, meal planning, staleness detection |
| Polly-Router | 🟢 Core working | Phases 1–3 complete, Phase 4 (observability) pending |

---

## Open Questions (Deferred)

These were raised during the vision-dump session on 2026-05-21. They are recorded here but not yet resolved.

1. **Life management structure**: Formal routines/tasks system in vault, or ad-hoc cron reminders?
2. **Norns agent**: Dedicated `the-norns-dev` agent, or part of a general `creative-coder` role?
3. **Heartbeat usage**: Periodic check-ins (daily/weekly summaries), or event-driven only?
4. **Polly-Router Phase 4**: Observability first, or prioritize life-management integrations?

---

## Related

- [[Polly-Router v1.0.0]] — dispatch layer, provider mesh
- [[VAULT_CONVENTIONS.md]] — how the vault lives and grows
- [[Polly Infrastructure Map]] — current system layout (mutable)
- [[The 4-Hour Creative Assistant]] — previous exploration of creative-agent design (if exists)
- [[RAG Anything]] — the ePub library vision (if exists; create if not)

*Domain: [[00_Grids Hub]]*
