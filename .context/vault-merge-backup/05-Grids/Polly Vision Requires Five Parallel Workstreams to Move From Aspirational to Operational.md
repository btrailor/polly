---
title: "Polly Vision Requires Five Parallel Workstreams to Move From Aspirational to Operational"
created: 2026-05-21
updated: 2026-05-21
domain: grids
stage: evaluation
tags:
  - polly
  - roadmap
  - analysis
  - openclaw
  - infrastructure
  - systems-thinking
aliases:
  - "Polly implementation roadmap"
  - "Getting Polly operational"
---

# Polly Vision Requires Five Parallel Workstreams to Move From Aspirational to Operational

*Analysis of the Polly Vision document (2026-05-21) against current OpenClaw infrastructure reality*

---

## The Core Tension

The Polly Vision describes an **administrative-creative hybrid assistant** — infrastructure-aware, life-orchestrating, creative-accelerating. The current OpenClaw implementation delivers the **primitives** (agents, cron, memory, tools) but lacks the **orchestration layer** that ties those primitives to Brett's specific life domains.

The gap is not "more agents" or "more tools." The gap is **connective tissue**: the cron jobs, heartbeat tasks, data sources, and decision logic that make Polly *notice* things and *take action* without Brett asking.

This analysis identifies five parallel workstreams. Each can proceed independently. Each is required for the vision to be real.

---

## Workstream 1: Foundation Hardening (Weeks 1–2)

**Goal:** Make the substrate reliable before building on it.

### Why This First

Polly-Router is the dispatch brain. If it fails, nothing else works. The Homebrew Node migration fixes a recurring source of bifurcation incidents. Without this, every other workstream is built on sand.

### Tasks

| Task | Effort | Owner |
|------|--------|-------|
| **Migrate OpenClaw to Homebrew Node** | 2–4 hrs | Brett + Polly |
| **Create LaunchAgent plist for Polly-Router** | 1–2 hrs | Polly |
| **Flip `agents.defaults.model.primary` to `polly-router/auto`** | 15 min | Brett |
| **Verify Polly-Router Phase 4 observability** (`/status` dashboard) | 2–3 hrs | Polly |
| **Document the new node setup in vault** | 30 min | Polly |

### Success Criteria
- `openclaw status` shows Homebrew Node path
- Polly-Router auto-starts on boot
- `/status` endpoint returns provider health, request latency, routing decisions
- No more NVM path drift incidents

### Risk
- Other services may depend on NVM Node. Need audit before migration.
- Brett has blocked this before: "need dedicated maintenance window"

---

## Workstream 2: Infrastructure Guardian (Weeks 2–4, Ongoing)

**Goal:** Automate the tedium Brett currently does manually.

### What "Guardian" Means

Not a one-time cleanup. A **continuous detection and remediation system**:
- File drift detection (compare vault/NAS state against conventions)
- Stale project surfacing (git log activity, last-modified timestamps)
- Orphaned file alerts (files not linked from any project note)
- Bloom Pipeline health checks (raw-ingest notes sitting too long)
- QMD index freshness verification

### OpenClaw Primitives Available

| Primitive | How to Use It |
|-----------|---------------|
| **Cron** | Daily/weekly scans: vault health, NAS structure, git activity |
| **Exec** | Run scripts against filesystem, git logs, QMD endpoints |
| **Memory** | Track last-check timestamps, project health scores |
| **Wiki** | Write drift reports as mutable `map` notes |

### Tasks

| Task | Effort | Frequency |
|------|--------|-----------|
| **Vault Health Cron** | 4–6 hrs build | Daily — checks frontmatter compliance, orphaned notes, broken wikilinks |
| **NAS Structure Scanner** | 4–6 hrs build | Weekly — compares `/volume1/documents/` against expected structure, flags drift |
| **Project Staleness Detector** | 3–4 hrs build | Weekly — reads git log activity per project, surfaces dormant work |
| **Bloom Pipeline Monitor** | 2–3 hrs build | Daily — alerts on raw-ingest notes older than 7 days |
| **QMD Freshness Check** | 1–2 hrs build | Daily — verifies QMD service responds, index is current |

### Architecture Decision Needed

**Formal routines/tasks system in vault, or ad-hoc cron jobs?**

- *Option A: Vault-based* — Create a `System Health` project note in `20-Active/`, with sub-notes for each check. Polly updates the notes with findings. Brett reviews the project.
- *Option B: Cron-only* — Polly runs checks and surfaces findings via messages/heartbeat. No persistent project structure.

**Recommendation:** Start with Option B (lower friction), evolve to Option A as patterns stabilize.

### Success Criteria
- Brett receives a weekly "System Health" digest with findings and suggested actions
- No more "I organized files and they unraveled" — drift is caught within days, not months
- Bloom Pipeline raw-ingest queue stays below 10 items

---

## Workstream 3: Admin Assistant / Life Orchestrator (Weeks 3–6, Ongoing)

**Goal:** Surface what Brett would forget, take action when authorized.

### The Six Responsibilities

| Responsibility | Data Source | OpenClaw Primitive | Complexity |
|---------------|-------------|-------------------|------------|
| Calendar monitoring | macOS Calendar (iCloud/CalDAV) | Cron + AppleScript/exec | Medium |
| Email triage | Gmail/IMAP | Email tool (if configured) | Medium |
| Daily/Weekly Briefing | Aggregated from all above | Cron + message send | Low |
| Website/Portfolio management | digitalartifacts.studio | Browser + web fetch + deploy | Medium |
| Weekly Life Planning | Apple Reminders (shared) | Cron + AppleScript/exec | High |
| Project staleness detection | Git + vault timestamps | Cron + exec | Low (see Workstream 2) |

### Immediate Implementation Path

#### 3A: Daily Briefing Cron (Days 1–3)

The fastest win. A single cron job that aggregates everything.

```
Schedule: Every weekday at 7:00 AM America/Indianapolis
Behavior:
  1. Read calendar for today (AppleScript → macOS Calendar)
  2. Check email for time-sensitive items (if email configured)
  3. List projects that became stale this week (from Workstream 2 data)
  4. Check Apple Reminders for overdue items (if accessible)
  5. Compile and send message to Brett
```

**Blocker:** Apple Reminders access. Options:
- AppleScript bridge to Reminders app (works on Mac Studio)
- CalDAV server sync (if self-hosted)
- Manual sync via Shortcuts app

#### 3B: Email Triage (Week 1–2)

**Current state:** 612 emails remaining in Gmail INBOX after two cleanup rounds (2026-05-14). Email tool exists in OpenClaw but needs configuration.

**Needs:**
- Email account configured in OpenClaw (iCloud app-specific password)
- Classification logic: promotional vs. time-sensitive vs. action-required
- Action authorization protocol: "shall I reply/decline/archive this?"

**Blocker:** Email account not yet configured. Need iCloud app-specific password.

#### 3C: Website Management (Weeks 3–4)

**Current state:** digitalartifacts.studio exists but update mechanism unclear.

**Needs:**
- Repository access (GitHub?)
- Build/deploy pipeline understanding
- Content update protocol (new projects, blog posts)

**Blocker:** Need Brett to clarify current site stack and update process.

#### 3D: Weekly Life Planning (Weeks 4–6)

**Current state:** Apple Reminders shared with wife, but no programmatic access.

**Needs:**
- Reminders integration path chosen (see 3A blockers)
- Meal planning template/knowledge base
- Shopping list generation logic
- Health/fitness goal tracking (what system? Apple Health? Manual?)

**Blocker:** Multiple unknowns about current tools and workflows.

### Architecture Decision Needed

**Heartbeat usage: periodic check-ins or event-driven only?**

- *Option A: Periodic* — Daily briefing cron, weekly planning cron. Proactive by default.
- *Option B: Event-driven* — Only surface things when Brett asks. Reactive.
- *Option C: Hybrid* — Daily briefing is cron, everything else is reactive.

**Recommendation:** Option C. Daily briefing provides ambient awareness without nagging. Everything else is on-demand.

---

## Workstream 4: Knowledge & Retrieval Expansion (Weeks 4–12, Ongoing)

**Goal:** Make Brett's entire knowledge corpus queryable.

### Current State

| Corpus | Status | Query Method |
|--------|--------|--------------|
| Obsidian Vault | ✅ Working | QMD (port 8181) — HTTP service, structured queries |
| Session Transcripts | ✅ Working | memory_search — indexed, searchable |
| Claude Pro Archive | ✅ Working | memory-palace/claude-synthesis.md — distilled |
| ePub Library | ❌ Not started | None — the "RAG anything" goal |

### The ePub RAG Problem

**Complexity:** High. ePub parsing, chunking strategy, embedding storage, retrieval quality — all non-trivial.

**Options:**

| Approach | Pros | Cons | Timeline |
|----------|------|------|----------|
| **A: QMD-style external service** | Decoupled from OpenClaw, can iterate independently | Another service to maintain, NAS may not handle compute | 4–6 weeks |
| **B: OpenClaw Knowledge Skill** | Integrated, native tool access | Spec'd but not implemented; requires skill development | 6–8 weeks |
| **C: Incremental — start with metadata** | Low effort, immediate utility | Not full-text search, just catalog | 1–2 weeks |

**Recommendation:** Start with **C** (metadata catalog), then **A** (external service on Mac Studio, not NAS — NAS lacks pandoc and compute), then evaluate **B** when OpenClaw skill framework matures.

### Tasks

| Task | Effort | Priority |
|------|--------|----------|
| **Catalog ePub library** (title, author, tags, location) | 2–3 hrs | P1 — enables "what do I have?" queries |
| **Build ePub text extraction pipeline** (Mac Studio, not NAS) | 6–8 hrs | P2 — enables full-text indexing |
| **Create embedding + retrieval service** (separate from QMD) | 2–3 weeks | P2 — the actual RAG |
| **Integrate into Polly-Router** (probe ePub corpus per request) | 4–6 hrs | P3 — make it transparent to agents |

### Success Criteria
- Brett can ask "what have I read about X?" and get relevant book excerpts
- ePub catalog is browseable in vault (auto-generated index note)
- Retrieval quality is good enough to be useful, not perfect

---

## Workstream 5: Creative Assistant Deepening (Weeks 2–6, Ongoing)

**Goal:** Make creative acceleration smoother and more integrated.

### Current State

| Capability | Status | Notes |
|-----------|--------|-------|
| Image generation | 🟢 Working | Algorithmic iconography, 3 modes, 7 sensibilities |
| Norns script help | 🟡 Partial | No dedicated agent; general code agents handle it |
| SuperCollider help | 🟡 Partial | Same as above |
| Web project scaffolding | 🟢 Working | Frontend-dev, design-engineer agents |
| Learning loop (Polly writes, Brett reads) | 🟢 Working | Implicit in all agent interactions |

### Gaps

1. **No dedicated Norns/SuperCollider agent** — currently handled by generalist code agents who may not know Monome conventions, softcut voice allocation, Lua-specific patterns
2. **No creative project tracking** — when Brett starts a Norns script, Polly doesn't know to check on it later, surface stale work, or connect it to blog posts/images
3. **No asset→project linking** — generated images aren't automatically linked to the project that requested them

### Tasks

| Task | Effort | Priority |
|------|--------|----------|
| **Create `the-norns-dev` agent** (or `creative-coder`) | 2–3 hrs | P2 — specialized conventions knowledge |
| **Asset provenance tracking** (link generated assets to projects) | 4–6 hrs | P2 — prevents orphaned creative work |
| **Creative project lifecycle** (active → stale → archived) | 3–4 hrs | P3 — connects to Workstream 2 staleness detection |
| **Sensibility-aware code generation** (Norns scripts in Ghost Box mode, etc.) | 2–3 hrs | P3 — aesthetic consistency across code and visuals |

### Architecture Decision Needed

**Dedicated Norns agent or general creative-coder?**

- *Option A: `the-norns-dev`* — Specialized, deep conventions knowledge, but narrow
- *Option B: `creative-coder`* — Broader (Norns + SuperCollider + Max/MSP + shaders), but less deep
- *Option C: Sensibility-aware generalist* — Keep current agents, add Norns/SuperCollider to their knowledge base

**Recommendation:** Option A for depth, but start by adding Norns/SuperCollider knowledge to existing `frontend-dev` or `design-engineer` agents (Option C). Spin out dedicated agent only if usage justifies it.

---

## Cross-Workstream Dependencies

```
Workstream 1 (Foundation)
    │
    ├── REQUIRED BY ──→ Workstream 2 (Infrastructure Guardian)
    │                      └── REQUIRES ──→ Workstream 3 (Admin Assistant)
    │
    ├── REQUIRED BY ──→ Workstream 3 (Admin Assistant)
    │                      └── REQUIRES ──→ Workstream 1 (email config, calendar access)
    │
    ├── REQUIRED BY ──→ Workstream 4 (Knowledge)
    │                      └── INDEPENDENT after Foundation
    │
    └── REQUIRED BY ──→ Workstream 5 (Creative)
                           └── INDEPENDENT after Foundation
```

**Key insight:** Workstream 1 is the only true blocker. Everything else can proceed in parallel once the substrate is reliable.

---

## Suggested Week-by-Week Execution

| Week | Focus | Deliverables |
|------|-------|-------------|
| **Week 1** | Foundation + Daily Briefing | Homebrew migration, LaunchAgent, daily cron scaffolding, first briefing |
| **Week 2** | Guardian scaffolding | Vault health cron, project staleness detector, first weekly health digest |
| **Week 3** | Email + Calendar integration | Email configured, calendar accessible, briefing includes both |
| **Week 4** | ePub catalog + Norns knowledge | ePub metadata catalog, Norns conventions added to agent knowledge |
| **Week 5** | Website + Life planning | digitalartifacts.studio update protocol, Reminders integration explored |
| **Week 6** | Integration polish | Cross-workstream connections, asset provenance, first "full" daily briefing |

**Reality check:** This assumes ~10–15 hrs/week of focused work. If Brett has less time, stretch to 2–3 weeks per phase.

---

## What Brett Needs to Decide

These block execution or shape architecture:

1. **Homebrew Node migration timing** — When can we schedule the maintenance window?
2. **Apple Reminders access method** — AppleScript bridge, CalDAV, or manual Shortcuts?
3. **Email account configuration** — iCloud app-specific password for OpenClaw?
4. **digitalartifacts.studio stack** — How is it built and deployed currently?
5. **Health/fitness tracking** — What system? Apple Health? Manual? Other?
6. **Life management structure** — Formal vault project or cron-only surfacing?

---

## Related

- [[Polly Is an Infrastructure-Aware Assistant That Maintains Organization So Brett Can Focus on Creative Pursuits]] — the vision this analyzes
- [[Polly Infrastructure Map]] — current system layout (mutable, update as workstreams complete)
- [[VAULT_CONVENTIONS.md]] — conventions the Guardian will enforce
- [[Polly-Router v1.0.0]] — the dispatch layer that all workstreams depend on
- [[RAG Anything]] — the ePub library vision (create if not exists)

*Domain: [[00_Grids Hub]]*
