# Polly OpenClaw Setup — Comprehensive Audit & Intentionality Document
**Prepared for:** Claude Fable optimization prompt
**Date:** 2026-06-11
**Audited by:** Polly (the Ward)

---

## Executive Summary

This document inventories every working component of Brett Gershon's Polly OpenClaw setup and attempts to articulate the underlying intentionality — what he actually wants this system to become. It is written for an external optimizer (Claude Fable) to understand both the current state and the desired future state, bridging the gap between "what exists" and "what is meant."

Brett has built something unusual: not merely a multi-agent chat system, but a **personal infrastructure layer** that sits between his mind and the digital world. The agents are real. The cron jobs fire. The knowledge system indexes. But the full vision — what this is *for* — exists mostly in implication, scattered across memory files, spec documents, and the architecture of the system itself. This document attempts to surface that vision explicitly.

---

## Part I: Working Components (The Actual System)

### 1. Core Infrastructure

| Component | Status | Details |
|-----------|--------|---------|
| **OpenClaw Gateway** | ✅ Running | Mac Studio (Darwin 25.5.0, arm64), Homebrew Node v25.9.0, port 18789, WebSocket enabled |
| **Polly Router** | ✅ Running (port 4200) | Custom Node.js intelligent routing proxy. Replaced deprecated `iblai-router`. Three phases complete (skeleton, provider adapters, routing intelligence). Phase 4 (observability dashboard) pending. |
| **Knowledge Skill** | ✅ Running (port 4201) | FAISS + SQLite indexer. 7,378 notes indexed, 19,690 chunks. Replaced QMD for vault queries. |
| **NAS (UGREEN)** | ✅ Online | IP 192.168.1.199. Vault at `/volume1/polly-workspace/vault/`. iCloud restore/archive, media libraries, document storage. |
| **Mac Studio Node** | ✅ Primary | 64GB RAM. Pandoc, pdftotext, obsidian-cli, markitdown v0.1.5. Vault mounted at `/Volumes/polly-workspace/vault`. |
| **Polly Mission Control Dashboard** | ✅ Live | Next.js static export on GitHub Pages at `digitalartifacts.studio/polly-mission-control/` |
| **API Worker** | ✅ Live | Cloudflare Worker at `openclaw-api.digitalartifacts.studio`. Endpoints: agents, costs, crons, system, messages, projects, vault, attention, routines, calendar |

### 2. The Agent Network

**61 configured agents** across 12 teams. Each has a workspace directory with SOUL.md and (where applicable) IDENTITY.md, auth-profiles, models.json.

| Team | Agents | Lead |
|------|--------|------|
| Dev Squad | code-architect, frontend-dev, backend-arch, qa-engineer, code-reviewer, devops-engineer, infra-eng, api-tester, performance-tester | code-architect |
| Security & Ops | security-audit, devops-engineer, infra-eng, release-captain | security-audit |
| Think Tank | the-strategist, the-researcher, the-contrarian, systems-thinker, the-philosopher, ai-expert, data-scientist | the-strategist |
| Content Studio | the-writer, the-editor, narrative-arch, copywriter, brand-strategist | the-writer |
| Creative Lab | image-creator, video-creator, audio-producer, music-producer, podcast-producer, design-engineer | image-creator |
| Product & Growth | product-thinker, ux-designer, ux-researcher, growth-hacker, social-media-manager, data-analyst | product-thinker |
| Leadership | ceo, engineering-manager, team-lead, retro-facilitator | ceo |
| Life Team | the-scheduler, ops-coordinator, fitness-coach, wellness-guide, chef, money-coach, finance-guide, accountability-coach, career-coach, travel-planner, personal-shopper, parenting-coach | the-scheduler |
| Knowledge & Archive | the-archivist, the-cartographer, the-editor, the-researcher | the-archivist |
| Wildcards | the-experimentalist, the-contrarian, the-mirror, the-generalist | the-experimentalist |
| Ambient | the-ambient-agent, the-janitor | (autonomous) |
| Advisory | legal-advisor, finance-guide, data-analyst, ai-expert | (on-demand) |

**Model Routing:**
- Main agent (Polly/the Ward): `ollamapro/kimi-k2.6` (orchestrator)
- Reasoning-heavy agents (code-architect, design-engineer, backend-arch, security-audit, infra-eng): pinned to `ollamapro/kimi-k2.6`
- All others: `polly-router/auto` (intelligent tiered routing)

**Fallback Chain (global):**
1. `polly-router/auto` (intelligent local/cloud routing)
2. `ollama-7b/qwen2.5:7b` (local)
3. `ollama-32b/qwen2.5-coder:32b` (local)
4. `ollama/llama3.1:8b` (local)
5. `openrouter/qwen/qwen3-235b-a22b` (free)
6. `openrouter/deepseek/deepseek-chat-v3-0324` (free/cheap)
7. `openrouter/z-ai/glm-4.5-air:free` (free)
8. `openrouter/google/gemini-2.5-flash:free` (free)
9. `openrouter/deepseek/deepseek-r1` (paid)
10. `openrouter/qwen/qwen3-30b-a3b` (paid)
11. `openrouter/meta-llama/llama-4-maverick` (free)
12. `openrouter/minimax/minimax-m1` (cheap)
13. `openrouter/z-ai/glm-4.7-flash` (cheap)
14. `google/gemini-2.5-flash` (native, cheap)
15. `google/gemini-3.1-pro-preview` (mid frontier)
16. `ollamapro/gemma4:31b` (local Pro)
17. `ollamapro/kimi-k2.6` (local Pro)

**Tool Profiles:**
- Most agents: `coding` profile (deny: web, sessions, UI, media generation, cron, nodes, gateway, message)
- Main agent: `full` profile (no denials)
- Subagent delegation via `sessions_spawn` / `sessions_send`

### 3. Active Cron Jobs (19 total)

| Job | Schedule | Target | Purpose |
|-----|----------|--------|---------|
| Polly Router Health Check | Every 5 min | main | Run `polly-router-health.js` |
| Polly Router Health Monitor | Every 30 min | main | `curl` health check + log tail |
| GBrain Nightly Maintenance | Daily 2am | isolated | Lint, backlinks, extract, embed, orphans |
| Memory Dreaming Promotion | Daily 3am | isolated | Promote short-term recalls into MEMORY.md |
| Daily Memory Log | Daily 6am | isolated | Create `memory/YYYY-MM-DD.md` |
| Daily Wiki Lint | Tue–Sat 6am | isolated | Quick wiki lint + auto-fix |
| Ecosystem Scout | Fri 7am | isolated → Discord | GitHub discovery digest |
| Update Active Projects | Daily 7:45am | main | Refresh auto-generated project dashboard |
| Morning Brief | Mon–Fri 8am | isolated → Discord | Surface 3 most important things |
| AllDebrid Key Health | Daily 8am | isolated → Discord | Check AllDebrid API key |
| Daily Job Scan (U-M + EMU) | Daily 8am | isolated → Discord | Job board scanner digest |
| Aleph Emulator Daily Test | Daily 9am | isolated → Discord | Firmware test suite |
| Weekly Wiki Deep Audit | Sunday 7am | isolated | Full structural check + synthesis |
| Weekly Synthesis | Sunday 8pm | isolated → Discord | Past week memory synthesis |
| Weekly Subagent Failure Audit | Monday 9am | main | Audit subagent failure logs |
| Project Staleness Report | Monday 9am | isolated → Discord | Flag stale projects (30+/90+ days) |
| Weekly Router Audit | Monday 9am | isolated → Discord | Router log analysis |
| Media Stack Weekly Health | Monday 9am | isolated → Discord | NAS container health check |
| Tension Audit | Monday 10am | isolated → Discord | Semantic contradiction scan, orphan check, spec drift |

**Note:** Several Discord deliveries are erroring ("Unsupported channel: discord" / missing recipient). These need attention.

### 4. Communication Channels

| Channel | Status | Usage |
|---------|--------|-------|
| **Webchat** | ✅ Primary | Direct conversation with Polly |
| **Discord** | ⚠️ Partial | Cron delivery target for digests. Some jobs erroring. |
| **BlueBubbles** | ✅ Enabled | iMessage bridge via Cloudflare tunnel. Pairing policy. |
| **iMessage (native)** | ❌ Disabled | Replaced by BlueBubbles bridge |
| **Email** | ⚠️ Partial | Email tools available. `himalaya` CLI on Mac but not configured. No active email triage automation. |

### 5. Knowledge & Memory Systems

| System | Status | Details |
|--------|--------|---------|
| **Obsidian Vault** | ✅ Active | `/Volumes/polly-workspace/vault`. 5,500+ notes. Domain structure: 01-Sigils, 02-Signals, 03-Scrolls, 04-Glyphs, 05-Grids, 10-Archive, 20-Active, 30-Ideas, 40-Learning |
| **Knowledge Skill API** | ✅ Running | Port 4201. FAISS + SQLite. Replaced QMD. |
| **MEMORY.md** | ✅ Active | Durable preferences, decisions, backlog. Auto-promoted by nightly cron. |
| **Daily Memory Logs** | ✅ Active | `memory/YYYY-MM-DD.md`. Created by 6am cron. Carry over open items. |
| **Weekly Synthesis** | ✅ Active | `memory/weekly-YYYY-WW.md`. Pattern detection from daily logs. |
| **Dream Reports** | ✅ Active | Memory core dreaming promotions. Stored in `memory/.dreams/`. |
| **Wiki (Compiled)** | ✅ Active | Bridge mode between memory and vault. Auto-compile. Backlinks. |
| **GBrain** | ✅ Running | Nightly maintenance cron. Separate from Knowledge Skill (legacy). |
| **Project States** | ✅ Active | `projects/<name>/.context/STATE.md`. Auto-updated by cron. Legacy `PROJECT_STATE.md` redirects preserved. |
| **Workboard** | ✅ Active | Default board with 14 cards. 2 todo, 2 review, 10 done. |

### 6. Active Projects (from `.context/STATE.md`)

| Project | Status | Last Worked | Blocker |
|---------|--------|-------------|---------|
| Mission Control | 🔥 active | Jun 9 (1 day ago) | — |
| Wisey Extraction | 🔥 active | Jun 8 (2 days ago) | — |
| JoF Website | 🔥 active | Jun 7 (3 days ago) | Sass deprecation warnings |
| Aleph Bees | 🔥 active | Jun 1 (9 days ago) | Need to flash + test CDC grid on hardware |
| EdgeLLM | 🔥 active | May 31 (10 days ago) | Brett to confirm target hardware profile |
| Polly / OpenClaw | 🔥 active | May 30 (11 days ago) | `propose_takes` hangs, kimi-k2.6 empty response |

### 7. Custom Scripts & Tools

| Script | Purpose |
|--------|---------|
| `polly-router-health.js` | HTTP health check against localhost:4200 |
| `update-active-projects.js` | Read `.context/STATE.md` files (with legacy `PROJECT_STATE.md` fallback), generate dashboard |
| `update-polly-manifest.js` | Update agent manifest |
| `audit-subagent-failures.js` | Weekly subagent failure audit |
| `switch-sensibility.js` | Propagate sensibility changes across 10 design-aware agents |
| `ecosystem-scout.js` | GitHub repo discovery for adjacent projects |
| `job-scanner.js` | U-M + EMU job board scanner |
| `project-staleness-scanner.js` | Flag stale vault/workspace files |

### 8. Sensibility System

7 aesthetic palettes defined in `SENSIBILITY_REGISTRY.yaml`:
- **Reas** (default): Balanced / Technical / 0.6
- **Fidenza**: Dense / Mixed / 0.7
- **Ghost Box**: Sparse / Allusive / 0.8
- **Martens**: Balanced / Plain / 0.5
- **Jetset**: Sparse / Plain / 0.9
- **Riley**: Dense / Technical / 0.4
- **Albers**: Balanced / Mixed / 0.6

Propagated to 10 design-aware agents via `switch-sensibility.js`.

### 9. Provider Mesh (Polly Router)

**Tier 0 — Local (Ollama):**
- `qwen2.5-coder:32b` (32B, MEDIUM code + reasoning)
- `qwen2.5:7b` (7B, LIGHT general)
- `llama3.1:8b` (8B, LIGHT fallback)
- `mistral:7b` (7B, fast)

**Tier 1 — Free/Generous Cloud:**
- Groq: `llama-3.3-70b-versatile` (~100 req/day free)
- Google AI Studio: `gemini-2.5-flash` (1500 req/day, 1M context)
- OpenRouter free tier: Qwen, DeepSeek, GLM, Llama-4, Minimax, Gemini

**Tier 2 — Paid Cloud:**
- OpenRouter paid: `qwen3-235b`, `deepseek-r1`, `glm-4.7`
- Google native: `gemini-3.1-pro-preview`

**Tier 3 — Local Pro (Ollama Pro):**
- `gemma4:31b`
- `kimi-k2.6` (current orchestrator)

**Note:** Direct Chinese APIs (Moonshot/Kimi, Zhipu/GLM, Alibaba/Qwen) listed in spec but keys not yet obtained. Currently using OpenRouter as proxy.

---

## Part II: Intentionality — What Brett Wants This To Be

### The Core Thesis

Brett is building a **second brain that operates on his behalf**. Not a chatbot. Not a search engine. Not an assistant that waits to be asked. He wants a system that:

1. **Knows his work** — has read his vault, understands his projects, remembers his decisions
2. **Acts autonomously** — runs cron jobs, detects staleness, surfaces tensions without being prompted
3. **Routes intelligently** — never wastes frontier-model tokens on trivial tasks, never sends hard problems to weak models
4. **Preserves his voice** — learns how he writes, thinks, decides; replicates that voice in outputs
5. **Respects his attention** — anti-productivity by design: no gamification, no nagging, no engagement optimization
6. **Serves his life** — not just work projects but health, family, career, creative practice, karate

He has described this as "a mod-pack of open-source tools, unified by constitutional epistemology" and "a personal infrastructure layer that sits between my mind and the digital world."

### What the Architecture Reveals About Intent

**1. The Router is the Brainstem**

Polly Router is not a convenience — it is a **philosophical commitment**. The 4-tier routing system (local → free cloud → paid → local Pro) encodes Brett's values:
- **Privacy first**: Local models handle anything vault-related
- **Frugality**: Free tiers exhaust before paid tiers touch
- **Agency**: The system decides where to route; Brett doesn't micromanage
- **Resilience**: If the cloud disappears, local still works

The router's complexity classifier + vault probe means the system *understands the task* before choosing the tool. This is not "use the cheapest model." It is "use the model that matches the cognitive load of the task, weighted by what I know and what the vault knows."

**2. The Agent Network is a Cognitive Labor Market**

61 agents is not vanity. It is **division of cognitive labor**. Brett has mapped out the full range of thinking he needs done:
- Technical (code, architecture, QA, security)
- Strategic (research, contrarian analysis, systems thinking)
- Creative (writing, design, media, narrative)
- Operational (scheduling, accountability, career, finance)
- Reflective (philosophy, mirror, archivist, cartographer)
- Autonomous (ambient monitoring, janitorial cleanup)

Each agent has a SOUL.md — not just instructions, but **epistemological commitments**. The constitutional layer (cui bono, material-first analysis, scapegoat suspicion, defamiliarization, second-order honesty) is non-negotiable. Brett wants agents that think *like him*, not agents that think *for him*.

**3. The Cron Jobs Are a Life Support System**

19 scheduled jobs is not over-engineering. It is **externalized executive function**:
- Morning Brief = daily orientation
- Wiki Lint = knowledge base hygiene
- Job Scan = career opportunity monitoring
- Project Staleness = anti-drift detection
- Tension Audit = self-contradiction detection
- Router Health = infrastructure vigilance
- Memory Dreaming = pattern extraction from noise

Brett has ADHD. The cron system is scaffolding for a mind that doesn't naturally maintain routines. He wants the *system* to remember what he forgets, to check what he neglects, to surface what he would otherwise miss.

**4. The Vault is a Living Memory Palace**

The Obsidian vault (5,500+ notes) is not an archive. It is a **cognitive extension**. The 5-domain taxonomy (Sigils, Signals, Scrolls, Glyphs, Grids) plus the 4-stage Bloom Pipeline (raw-ingest → archived with bloomed date) reveals a philosophy:
- **Everything has a place** — but that place changes as the idea matures
- **Connections matter more than categories** — wikilinks, backlinks, graph structure
- **Knowledge should compound** — today's notes become tomorrow's context
- **The system should remember for him** — Knowledge Skill indexes, GBrain maintains, nightly promotions synthesize

**5. The Dashboard is a Command Center**

Polly Mission Control (`digitalartifacts.studio/polly-mission-control/`) is not a vanity project. It is **situational awareness** — a single pane showing:
- Which agents are active
- What projects need attention
- What crons fired/failed
- What the vault knows
- What costs are accumulating
- What needs his attention

Brett wants to *see the system* as a system, not as a collection of tools.

**6. Anti-Productivity is a Feature, Not a Bug**

The spec explicitly rejects engagement optimization. No streaks. No badges. No "you have 3 unread messages." The 4-Pillar Creative Process (curated input → reflective silence → speed OR organization → feedback loop) is a **ritual architecture**, not a productivity hack. Brett wants the system to support *depth*, not *volume*.

### What Success Looks Like (Inferred)

Based on the architecture, documentation, and gaps, Brett's desired end-state includes:

**Immediate (what he's actively building):**
- ✅ Polly Router fully operational with all provider tiers
- ✅ Knowledge Skill indexing vault + daily notes + BookLore ePub library
- ✅ Mission Control dashboard complete with real-time data
- ✅ All cron jobs firing reliably with Discord/email delivery
- ✅ Agent network fully tested and calibrated for accuracy
- ✅ Aleph Bees firmware stable and grid-tested on hardware

**Near-term (what the specs describe):**
- A **mobile surface** (iOS app per the development branch spec) that connects to OpenClaw gateway
- **Voice interaction** — prominent mic button, idle timer suppression, interruption recovery
- **Calendar integration** — unified view across UMich work + personal + family
- **Email triage** — detect time-sensitive emails, surface to Brett, take action when authorized
- **"Polly noticed…" cards** — ambient observations surfaced non-intrusively
- **Skills Marketplace** (ClawHub) — installable skills with permission screens
- **Team-scoped sessions** — agents organized into functional teams with shared context

**Aspirational (what the specs dream about):**
- **Chorus Mode** — polyphonic multi-agent response where agents fire simultaneously, divergence detected
- **Conversation Architecture** — structured topologies: diverge → explore → converge → decide
- **Dream Logic** — structured misretrieval finding non-obvious connections (`knowledge_dream`)
- **Copy Voice** — agents learn and replicate Brett's writing voice from vault analysis
- **Cross-team bridges** — Liaison agent managing async handoffs between teams
- **Moltbook** — long-term memory system extracting reasoning from sessions
- **Federated collaboration** — multi-user Polly instances collaborating

**Meta-goal (the underlying purpose):**
Brett wants a system that **thinks alongside him** — not instead of him, not faster than him, but *with* him. A system that knows what he knows, remembers what he forgets, questions what he assumes, and acts on his behalf when he delegates. He wants to be the conductor, not the orchestra. He wants to think in *abstractions* while the system handles *execution*.

---

## Part III: Current Gaps & Friction Points

### Critical (Blocking Optimal Operation)

1. **Polly Router Phase 4 incomplete** — No `/status` dashboard, no per-request logging, no cost estimates
2. **Discord delivery failures** — Several cron jobs erroring ("Unsupported channel", missing recipient). Delivery is unreliable.
3. **Knowledge Skill needs re-index** — Memory search disabled: "index metadata is missing" (embedding provider mismatch)
4. **Direct Chinese API keys missing** — Moonshot (Kimi), Zhipu (GLM), Alibaba (Qwen) not yet obtained. Relying on OpenRouter proxy.
5. **Email triage unimplemented** — Gmail connected but no automated triage/surfacing
6. **Calendar unintegrated** — No unified view, no proactive scheduling
7. **7 active projects stale** — 39+ days without work

### Important (Degrading Experience)

8. **Aleph hardware testing blocked** — Grid must be hot-plugged after boot (enumeration misses CDC at power-on)
9. **Supernote sync broken** — WebDAV integration stale, handwriting trapped
10. **iPhone dock drifted** — Distraction default, no intent. Obsidian broken (NAS remote access issue)
11. **Apple Watch passive** — Notifications only, no habit integration
12. **Notes app dumping ground** — No taxonomy or lifecycle
13. **Finder artifacts** — `* 2.*` ghost files in avr32 source tree
14. **AllDebrid cron delivery broken** — Missing Discord recipient
15. **Media Stack Health cron** — Using wrong model (`github-copilot/claude-sonnet-4.6` rejected by allowlist)

### Aspirational (Future Optimizations)

16. **ePub Library RAG** — BookLore integration into Knowledge Skill
17. **Chinese model captcha workaround** — For direct API access
18. **Website/portfolio management** — `digitalartifacts.studio` upkeep automation
19. **Weekly life planning** — Health/fitness, meal planning, Apple Reminders integration
20. **Claude Pro Archive** — 486 conversations need structured extraction

---

## Part IV: Design Principles for Claude Fable

When optimizing this setup, Claude Fable should respect:

1. **Local-first, cloud-second** — Never replace local capability with cloud convenience
2. **Frugality as value** — Free tier is not a constraint; it is a design principle
3. **Anti-productivity** — No engagement optimization. Support depth, not volume.
4. **Constitutional epistemology** — The 5 commitments (cui bono, material-first, scapegoat suspicion, defamiliarization, second-order honesty) are non-negotiable
5. **Additive and reversible** — Changes should not break working systems
6. **The system serves the life** — Not the other way around. Agents, crons, and infrastructure exist to reduce cognitive load, not create it.
7. **Brett is the conductor** — The system should make him feel *orchestral*, not *operational*
8. **Privacy is non-negotiable** — Vault content, personal data, and email should never leave local infrastructure unless explicitly routed

---

## Appendix: Key Files & References

| File | Location | Purpose |
|------|----------|---------|
| SOUL.md | `workspace/SOUL.md` | Orchestrator identity, delegation gate, blocklist |
| MEMORY.md | `workspace/MEMORY.md` | Durable preferences, backlog, decisions |
| TOOLS.md | `workspace/TOOLS.md` | Environment-specific tool notes |
| ROUTING_SCHEMA.md | `workspace/ROUTING_SCHEMA.md` | Tiered model routing design |
| POLLY_ROUTER_SPEC.md | `workspace/POLLY_ROUTER_SPEC.md` | Router architecture & provider mesh |
| POLLY_META_ASSESSMENT.md | `workspace/POLLY_META_ASSESSMENT.md` | Spec vs reality gap analysis |
| TEAM_ROSTER.md | `workspace/TEAM_ROSTER.md` | 12 teams, 61 agents |
| TOOL_ACCESS_MATRIX.md | `workspace/TOOL_ACCESS_MATRIX.md` | Per-agent tool assignments |
| Infrastructure Hub | Vault: `05-Grids/Infrastructure Hub.md` | Canonical infrastructure reference |
| VAULT_CONVENTIONS.md | Vault root | Domain definitions, frontmatter schema |
| Daily Memory Logs | `workspace/memory/YYYY-MM-DD.md` | Running scratchpad |
| Project States | `workspace/projects/*/.context/STATE.md` | Per-project state |
| openclaw.json | `~/.openclaw/openclaw.json` | Gateway configuration |

---

*Document prepared by Polly, the Ward. Source: live system inspection + memory corpus + spec documents. Intentionality inferred from architecture, decisions, and stated goals.*
