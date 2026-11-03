# Polly Framework — Meta Assessment v2 (Development Branch)
**Date:** 2026-05-21
**Assessor:** Polly (self-assessment)
**Scope:** `development` branch at github.com/btrailor/polly vs. OpenClaw Implementation Reality
**Critical Finding:** The `development` branch is a COMPLETELY DIFFERENT spec from `master`. This assessment focuses on the current active spec.

---

## Executive Summary

The `development` branch represents a **hard pivot** from the Python/Electron architecture (`master`) to an **iOS-native React Native + Expo app** that connects to a self-hosted OpenClaw gateway. The spec is sophisticated, well-documented, and ambitious — but **almost entirely unimplemented in OpenClaw**. 

What we have built in OpenClaw is the **backend/agent infrastructure** that the iOS app would connect to. We do NOT have the iOS app. We do NOT have the Knowledge Skill. We do NOT have most of the Phase 2+ features. But we DO have a working agent ecosystem, model routing, and vault integration — all of which are prerequisites for the iOS app.

**Overall verdict:** The spec is ~90% unimplemented as an iOS app, but ~60% of the backend prerequisites are operational in OpenClaw. The gap is the mobile surface and the Knowledge Skill.

---

## 1. What the Development Spec Is

### Core Identity
**Polly is a native iPhone app** (React Native + Expo, TypeScript) that connects to your self-hosted OpenClaw gateway, giving you a team of intelligent agents that know your work, your Obsidian vault, and your mental models.

### Stack
| Layer | Tech |
|-------|------|
| iOS app | React Native + Expo |
| Navigation | expo-router (file-based) |
| Design tokens | `src/theme/colors.ts` |
| Markdown | `react-native-markdown-display` |
| Local storage | MMKV + expo-sqlite |
| Secrets | expo-secure-store |
| Gateway | OpenClaw (self-hosted, macOS) |
| Transport | WebSocket (`ws://` / `wss://`) |

### Architecture
```
iPhone (Polly iOS App)
    ↓ WebSocket
OpenClaw Gateway (Mac Studio)
    ↓ RPC
Agent Sessions / Skills / Tools / Model Providers
    ↓
Knowledge Skill (gateway-side, FAISS HNSW)
    ↓
Obsidian Vault (filesystem) + BookLore Library (EPUBs)
```

**Key principle:** The iOS client speaks ONLY to OpenClaw via WebSocket. It never talks to Polly Router, QMD, or any backend directly. All intelligence is gateway-side. The iOS app is a thin, beautiful client.

---

## 2. The Development Spec vs. What We Actually Have

### Phase 1 — Core iOS App

| Spec Component | What It Means | OpenClaw Reality | Status |
|----------------|---------------|------------------|--------|
| **Gateway connection** | WebSocket auth, reconnect, session management | ✅ OpenClaw Gateway running on Mac Studio, WebSocket on port 18789 | Backend ready |
| **Onboarding** | Gateway setup, team selection (8 templates), conversational UI | ❌ No iOS app | Not started |
| **Teams + Agents** | Drawer navigation, agent list, team-scoped sessions | ❌ No iOS drawer; but 105 agent workspaces exist in OpenClaw | Backend ready |
| **Chat** | Streaming messages, markdown rendering, group chats | ⚠️ Webchat UI exists; no native iOS chat | Partial |
| **Vault** | Quick capture → `_inbox/`, security-scoped Obsidian bookmark | ⚠️ Vault on NAS, obsidian-cli works; no iOS security-scoped bookmark | Partial |
| **Mental models** | 12 built-in models, tap-to-apply lens system | ❌ No iOS lens UI; SOUL.md has principles but no 12-model system | Not started |
| **Settings** | Security, appearance, model selection | ⚠️ Gateway config only; no iOS settings UI | Partial |
| **Voice interaction** | Mic button, waveform, idle timer suppression, interruption recovery | ⚠️ OpenClaw TTS works; no iOS voice UI | Partial |
| **Design system** | `src/theme/colors.ts` tokens | ❌ No iOS design system | Not started |

**Phase 1 Verdict:** ~10% implemented. The backend (OpenClaw gateway + agents) is ready. The iOS surface is entirely missing.

### Phase 2 — Skills + Polish

| Spec Component | OpenClaw Reality | Status |
|----------------|------------------|--------|
| **Figma integration** | ❌ Not started | Not started |
| **Knowledge Skill** (unified semantic search over vault + BookLore) | ⚠️ QMD exists on NAS but is NOT the spec'd Knowledge Skill; no FAISS HNSW, no BookLore, no adapters | Partial — different architecture |
| **Skills Marketplace** (ClawHub browser, install flow) | ❌ Not started | Not started |
| **Push notifications** (APNs relay, `sendKey` hardening) | ⚠️ OpenClaw has push infrastructure; not configured for Polly | Partial |
| **Image attachments** | ⚠️ OpenClaw image tool exists; no iOS attachment flow | Partial |
| **Chat history search** | ❌ Not started | Not started |
| **Accessibility** (VoiceOver audit) | ❌ Not started | Not started |
| **Group chat turn management** (gateway two-step dispatch) | ⚠️ sessions_spawn works; no formal group chat protocol | Partial |

**Phase 2 Verdict:** ~5% implemented. Knowledge Skill is the critical missing piece.

### Phase 3 — Intelligence Layer

| Spec Component | OpenClaw Reality | Status |
|----------------|------------------|--------|
| **Cross-team bridges** (Liaison agent) | ❌ Not started | Not started |
| **Context management in swarms** (`::CONTEXT_FLUSH::`) | ⚠️ Memory promotion exists; no formal swarm protocol | Partial |
| **Usage warnings** (`usage.warning` event handling) | ❌ Not started | Not started |

**Phase 3 Verdict:** ~5% implemented.

### Phase 4+ — Aspirational

| Spec Component | Status |
|----------------|--------|
| **Model routing tiers** (4-tier system §21) | ❌ Polly Router exists but not integrated with iOS; no 4-tier |
| **Cross-team async mailbox** | ❌ Not started |
| **Plans layer** | ❌ Not started |
| **Real-time cross-team sessions** | ❌ Blocked on OpenClaw upstream |
| **Moltbook** | ❌ Not started |
| **Chorus Mode** (polyphonic multi-agent grid) | ❌ Not started |

---

## 3. The Knowledge Skill — Critical Gap Analysis

### What the Spec Promises
A single installable OpenClaw skill with pluggable adapters:
- **Obsidian Vault adapter** — structure-aware chunking, wikilink graph, frontmatter extraction
- **BookLore Library adapter** — EPUB parsing, chapter-based chunking
- **Conversation History adapter** (Phase 3) — indexes agent memory files + session exports
- **Unified FAISS HNSW index** — dense + sparse + RRF fusion
- **4 tools:** `knowledge_search`, `knowledge_graph`, `knowledge_analogy`, `knowledge_dream`
- **Local embeddings** via sentence-transformers (`BAAI/bge-large-en` or `Qwen/Qwen3-Embedding-0.6B`)
- **No cloud, no Python server** — runs on gateway machine

### What We Actually Have
- **QMD** on NAS (port 8181) — HTTP service that queries the Obsidian vault
- Polly Router probes QMD per request for vault confidence scoring
- **No FAISS index, no embeddings, no adapters, no tools**
- QMD is a query service, not a retrieval skill
- No BookLore integration
- No conversation history indexing

### The Gap
The Knowledge Skill is the **heart of Polly's value proposition**: "AI that knows your work." Without it, agents are generic chatbots. The current QMD probe in Polly Router is a shallow substitute — it tells us IF the vault has relevant content, but doesn't inject that content into responses.

**This is the #1 missing piece.**

---

## 4. Agent Ecosystem — Spec vs. Reality

### Spec: 43 Templates Across 6 Categories + 2 System Agents

| Category | Agents | Status in OpenClaw |
|----------|--------|-------------------|
| **Builders** | Code Architect, Frontend Dev, Backend Architect, QA Engineer, Security Auditor, Infra Engineer | ✅ All present (6/6) |
| **Thinkers** | The Strategist, The Researcher, The Contrarian, AI Expert, Systems Thinker, Design Engineer | ✅ All present (6/6) |
| **Creators** | The Writer, Audio Producer, The Cartographer, Product Thinker, Narrative Architect, Project Manager, The Editor | ✅ All present (7/7) |
| **Operators** | The Scheduler, The Analyst, Ops Coordinator, Legal Thinker | ✅ All present (4/4) |
| **Specialists** | The Philosopher, Music Producer, Data Scientist, The Educator, The Futurist, Devil's Advocate | ✅ All present (6/6) |
| **Wildcards** | The Generalist, The Mentor, The Liaison | ✅ All present (3/3) |
| **System** | The Archivist, The Mirror, The Interlocutor, The Experimentalist, The Translator, The Librarian, The Scaffolder, The Estimator, The Janitor, The Ambient Agent | ✅ All present (10/10) |

**Total: 43 agents in spec. We have 105 workspaces.** Some are duplicates from naming iterations, but all 43 spec'd agents are accounted for.

### What Matches the Spec
- ✅ Agent workspaces exist with IDENTITY.md
- ✅ SOUL.md baseline blocks (Session Startup, Context Management, Blockers & Honesty, Memory Writes, Epistemological Commitments, Tool Use)
- ✅ `autonomy_level` field (`reactive`/`proactive`/`autonomous`)
- ✅ `allowed_modes` field (governs Knowledge Skill access)

### What Doesn't Match
- ❌ **No `suggested_models` field** (mental model pairings per agent)
- ❌ **No `suggested_prompts` field** (Phase 1C content task — still pending per spec)
- ❌ **No `bootstrap_addendum`** (first-run behavior) — most agents just use default
- ❌ **No `heartbeat_addendum`** for proactive agents (Ops Coordinator, The Scheduler) — they don't actually scan on heartbeat
- ❌ **No team-scoped sessions** — agents are global, not team-scoped
- ❌ **No `one_question_frame`** field

### The Constitutional Layer
The spec defines 5 epistemological commitments that are "non-negotiable defaults for every Polly agent":
1. **Cui bono** — before accepting a framing, ask who benefits
2. **Material-first analysis** — ground claims in concrete conditions
3. **Scapegoat suspicion** — examine complexity before endorsing simplification
4. **Defamiliarization** — press on abstract commitments until they dissolve into specifics
5. **Second-order honesty** — name the gap between what is known and inferred

**Reality:** These are in the SOUL.md Standard Baseline for OpenClaw agents. ✅ Present.

---

## 5. Behavioral Contracts — Spec vs. Reality

### What the Spec Requires

#### Retrieval Decision Tree
```
User sends message
→ [1] References user's personal work? → YES: call knowledge_search
→ [2] Requires current/external info? → YES: call web_search
→ [3] Can answer from own knowledge? → YES: respond directly
→ [4] Structural/relational question? → YES: call knowledge_graph
```

**Reality:** OpenClaw agents do NOT have `knowledge_search` or `knowledge_graph` tools. They use `web_search`, `memory_search`, and `memory_get`. The retrieval decision tree is broken because the Knowledge Skill tools don't exist.

#### Confidence Communication Contract
| Retrieval Tier | What Agent Says |
|---------------|----------------|
| DIRECT (≥0.75) | "In your note on X, you described..." |
| ADJACENT (0.45–0.75) | "I found something related in your notes on Y..." |
| ABSENT (<0.45) | "I don't see anything about this in your vault..." |

**Reality:** Polly Router classifies vault confidence (DIRECT/ADJACENT/ABSENT) but does NOT communicate this to agents. Agents have no awareness of retrieval confidence tiers.

#### Group Chat Coordination
- `::CLAIM::` / `::DONE::` / `::BLOCKED::` / `::RELEASE::` / `::CONTEXT_FLUSH::` / `::PHASE_TRANSITION::`

**Reality:** No group chat coordination signals exist in OpenClaw. sessions_spawn creates isolated contexts with no shared protocol.

#### Ambient Agent Behavior
- Monitor vault structural changes, note dormancy, cross-conversation themes
- Surface as "Polly noticed..." cards in Today view
- Read-only, never modifies user data
- Deep-link to relevant agent sessions

**Reality:** No Ambient Agent cron jobs are running. HEARTBEAT.md is empty. No "Polly noticed..." cards exist (no iOS Today view).

---

## 6. Sensibility System — Spec vs. Reality

### Spec Schema
```json
{
  "sensibility": {
    "aesthetic": {
      "register": "sparse | dense | balanced",
      "vocabulary": "technical | plain | mixed",
      "compression": "float (0.0–1.0)"
    },
    "structural": {
      "structural_rules": {
        "mode": "string | null",
        "rules": "string[]",
        "activation": "explicit | suggested | automatic"
      }
    }
  }
}
```

### Reality
- ✅ **Aesthetic layer** exists: 7 palettes (Reas, Fidenza, Ghost Box, Martens, Jetset, Riley, Albers)
- ✅ `SENSIBILITY_REGISTRY.yaml` defines palettes with register/vocabulary/compression
- ✅ `switch-sensibility.js` propagates changes across agents
- ❌ **Structural layer** does NOT exist — no `structural_rules.mode`, no phase 3 activation
- ❌ Sensibility is workspace-wide, not per-agent or per-conversation

**Verdict:** Aesthetic layer matches spec. Structural layer is missing (Phase 3 aspirational).

---

## 7. Features Unique to the Development Spec (Not in Master)

These are NEW concepts that didn't exist in the Python/Electron era:

### "Polly Noticed…" Cards
- Today view cards for Ambient Agent observations
- Non-blocking, non-urgent, dismissible
- No push notifications, no badges, no sounds
- Deep-link to vault notes or agent sessions
- **Status:** ❌ Not implemented (no iOS app)

### Chorus Mode
- Polyphonic multi-agent response (Phase 4+)
- Agents fire simultaneously, no shared context
- Grid UI: rows = agents, columns = response chunks
- Divergence detection between agents
- **Status:** ❌ Not implemented

### Conversation Architecture
- Structured conversation topologies: diverge → explore → converge → decide
- Liaison agent manages phase transitions
- Phase-gated participation (agents silent until their phase)
- **Status:** ❌ Not implemented

### Dream Logic
- `knowledge_dream` tool retrieves FAISS distance band 0.5–0.7
- "Structured misretrieval" — finds non-obvious connections
- Agent must NOT explain why results are relevant
- **Status:** ❌ Not implemented (no Knowledge Skill)

### Epistemic Immune System
- Detects rhetorical overreach in agent responses
- Flags when claims exceed evidence
- Constitutional layer enforcement
- **Status:** ⚠️ Partial — epistemological commitments are in SOUL baseline, but no automated detection

### Copy Voice
- Agents learn and replicate Brett's writing voice
- Voice fingerprinting from vault notes
- Per-agent voice calibration
- **Status:** ❌ Not implemented

### Anti-Productivity
- System designed NOT to maximize engagement
- No gamification, no streaks, no nagging
- "Round machine" philosophy: play without compulsion
- **Status:** ⚠️ Partial — OpenClaw doesn't nag, but no intentional anti-productivity design

---

## 8. Infrastructure Prerequisites — Where We Stand

| Prerequisite | Spec Requirement | OpenClaw Reality | Status |
|-------------|------------------|------------------|--------|
| **OpenClaw Gateway** | Self-hosted on macOS, WebSocket port 18789 | ✅ Running on Mac Studio | Ready |
| **Agent Workspaces** | 43 agents with SOUL.md, IDENTITY.md | ✅ 105 workspaces, all spec'd agents present | Ready |
| **Model Routing** | Polly Router (4-tier: local → free cloud → paid → Copilot) | ✅ Polly Router v1.0.0 running on port 4200 | Ready |
| **Vault Access** | Obsidian vault via security-scoped bookmark | ⚠️ Vault on NAS SMB mount; no iOS bookmark | Partial |
| **Knowledge Skill** | FAISS HNSW index, adapters, 4 tools | ❌ QMD only; no Knowledge Skill | Missing |
| **Push Notifications** | APNs relay, `sendKey` hardening | ⚠️ Gateway has push infra; not configured | Partial |
| **Voice System** | Mic button, waveform, idle timer suppression | ⚠️ OpenClaw TTS; no iOS voice UI | Partial |
| **Skills Marketplace** | ClawHub browser, install flow | ❌ Not started | Missing |
| **Moltbook** | Long-term memory system | ❌ Not started | Missing |

---

## 9. What Needs to Be Done (Prioritized for Development Branch)

### P0 — Critical (Blocks Any iOS App)

1. **Build the Knowledge Skill**
   - FAISS HNSW index with `BAAI/bge-large-en` embeddings
   - Obsidian Vault adapter (structure-aware chunking, wikilink graph)
   - `knowledge_search` and `knowledge_graph` tools
   - Install as OpenClaw skill
   - **Timeline:** 2–3 weeks
   - **Blockers:** None — can run on gateway machine alongside OpenClaw

2. **Start iOS App Development**
   - React Native + Expo project scaffold
   - WebSocket client connecting to OpenClaw gateway
   - Basic chat UI with streaming messages
   - **Timeline:** 4–6 weeks for Phase 1 MVP
   - **Blockers:** Knowledge Skill (for vault-aware chat), push notifications

### P1 — Important (Required for Polly Identity)

3. **Mental Models System**
   - 12 built-in thinking frameworks
   - Tap-to-apply lens system in iOS
   - `suggested_models` per agent
   - **Timeline:** 1–2 weeks

4. **Team-Scoped Sessions**
   - Drawer navigation with teams
   - Agent sessions scoped to team context
   - Team templates (8 pre-built)
   - **Timeline:** 2–3 weeks

5. **Vault Quick Capture**
   - iOS security-scoped bookmark to Obsidian vault
   - `_inbox/` quick capture
   - **Timeline:** 1 week

6. **"Polly Noticed…" Cards**
   - Ambient Agent cron jobs
   - Today view card component
   - Deep-linking to vault/agent sessions
   - **Timeline:** 2–3 weeks

### P2 — Polish (Differentiators)

7. **Voice Interaction**
   - Prominent mic button, idle timer suppression
   - Interruption recovery, draft preservation
   - **Timeline:** 1–2 weeks

8. **Push Notifications**
   - APNs relay, `sendKey` hardening
   - Cron completion notifications
   - **Timeline:** 1 week

9. **Skills Marketplace**
   - ClawHub browser in iOS
   - Install flow with permission screen
   - **Timeline:** 2–3 weeks

### P3 — Aspirational (Phase 3+)

10. **Chorus Mode** — polyphonic multi-agent grid
11. **Conversation Architecture** — structured topologies, Liaison agent
12. **Dream Logic** — `knowledge_dream`, `knowledge_analogy`
13. **Cross-team bridges** — async mailbox, real-time sessions
14. **Moltbook** — long-term memory, session extraction
15. **Copy Voice** — voice fingerprinting, per-agent calibration

---

## 10. Competitive Positioning

### Spec Positioning
"AI that knows your work" — differentiated from generic AI by:
- Vault-connected retrieval (Knowledge Skill)
- Mental models as thinking lenses
- Team-based agent organization
- Anti-productivity design (no engagement optimization)
- Full data ownership (self-hosted)

### OpenClaw Reality
We have the backend for all of this but none of the surface. The iOS app is what delivers the spec's vision. Without it, Polly is just an OpenClaw configuration with fancy agent names.

**The question is:** Do we build the iOS app, or do we deepen what we have in OpenClaw?

---

## 11. Conclusion

The `development` branch spec is a **complete, well-architected iOS app specification** that would deliver on Polly's vision. It is NOT a Python/Electron app, NOT a web dashboard, and NOT a CLI tool. It is a native mobile experience.

**What we've built in OpenClaw is the prerequisite infrastructure** — agents, routing, vault access — but NOT the product. The product is the iOS app.

**Two paths forward:**
1. **Build the iOS app** — requires React Native + Expo development, Knowledge Skill implementation, and significant iOS UI work
2. **Deepen OpenClaw** — make the existing webchat experience vault-aware, implement Knowledge Skill tools for agents, and accept that Polly is a web-first/backend-heavy system

The spec clearly wants Path 1. Our reality is closer to Path 2. The gap is the mobile surface.

---

## Appendix: File Inventory on Development Branch

Key spec documents (for reference):
- `POLLY_IOS_SPEC.md` — Master iOS product spec (authoritative)
- `POLLY_AGENT_TEMPLATES.md` — 43 agent SOUL templates + team definitions
- `AGENT_BEHAVIOR_CONTRACT.md` — Runtime behavioral rules, retrieval decisions, group chat protocols
- `MASTER_ROADMAP.md` — Phased delivery plan
- `KNOWLEDGE_SKILL.md` — Knowledge Skill architecture (FAISS, adapters, tools)
- `KNOWLEDGE_WRITE_PATH.md` — Vault write-back behavior, deduplication, confidence thresholds
- `KNOWLEDGE_SERVICE_CONTRACTS.md` — Service boundaries between Knowledge Skill and agents
- `DREAM_LOGIC.md` — Structured misretrieval, distance-band retrieval
- `STRUCTURAL_ANALOGY.md` — Cross-domain pattern matching
- `SWARM_COORDINATION_SPEC.md` — Group chat protocols, Liaison topology
- `CONVERSATION_ARCHITECTURE.md` — Structured conversation topologies
- `CHORUS_MODE.md` — Polyphonic multi-agent grid
- `VOICE_INTERACTION.md` — Voice UI, idle timer, interruption recovery
- `COPY_VOICE.md` — Voice fingerprinting, per-agent calibration
- `AMBIENT_AGENT_SPEC.md` — Ambient Agent behavior, "Polly noticed…" triggers
- `AIGHT_POLLY_CARD.md` — Today view card UI spec
- `ANTI_PRODUCTIVITY.md` — Design philosophy, round-machine aesthetic
- `EPISTEMIC_IMMUNE_SYSTEM.md` — Rhetorical overreach detection
- `CREATIVE_CONSTRAINT_ENGINE.md` — Structural sensibility rules
- `SENSIBILITY_REGISTRY.yaml` — Aesthetic palette definitions
- `COGNITIVE_ARTIFACT.md` — Memory formats, reasoning extraction
- `DISTRIBUTED_NODES.md` — Multi-device gateway topology
- `FEDERATED_COLLABORATION.md` — Cross-user collaboration (future)
- `FIGMA_INTEGRATION.md` — Figma link surfacing in chat
- `CL4R1T4S_RESEARCH.md` — Research on anti-productivity design patterns
- `INFLUENCE_GUIDE.md` — Design influence and aesthetic references
- `ASSET_STATE_MACHINE.md` — Asset lifecycle management
- `AGENT_BOOTSTRAP_DEV.md` — Developer bootstrap guide
- `SPEC_INDEX.md` — Index of all specs with status

*All specs are at `github.com/btrailor/polly/tree/development`*

---

*Assessment by Polly, the Ward. Corrected after realizing the development branch is a different spec entirely.*
