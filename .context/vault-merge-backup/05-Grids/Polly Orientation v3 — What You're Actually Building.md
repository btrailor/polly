---
title: Polly Orientation v3 — What You Are Actually Building
created: 2026-04-01
updated: 2026-05-25
domain: grids
stage: raw-ingest
tags:
  - polly
  - orientation
  - three-axes
  - mod-pack
bloomed: false
---

# Polly — What You're Actually Building (v2)

*A fuller orientation. The previous version treated Polly as a chat interface to agents that know you. That's one axis. The real picture has two more: the knowledge layer that makes Obsidian function as a second brain, and the cowork layer that integrates specialized tools for actual automation. This version addresses all three.*

*Pulled together from months of conversations. Written April 2026.*

---

## The Three Axes of Polly

Polly has been hard to hold in one hand because it isn't one thing. It's three overlapping systems that share infrastructure but serve different purposes. Each axis has its own tools, its own maturity, and its own failure mode when neglected.

**Axis 1 — Second Brain.** Obsidian as canonical knowledge store, QMD for retrieval, the knowledge bloom pipeline that turns captured material into connected graph growth. The system that *knows you and your work*.

**Axis 2 — Cowork.** Specialized agent teams that actually produce artifacts alongside you — Norns scripts, Max patches, p5.js sketches, cover letters, Ghost posts. Not chat about work; work. The system that *makes things with you*.

**Axis 3 — Operator.** Agents that automate the infrastructure — crawl and organize filesystems, monitor Docker containers on the NAS, diagnose system issues, scrape job boards, publish pipelines. The system that *runs the machinery so you don't have to*.

All three depend on the same foundation (OpenClaw gateway, agents provisioned with SOULs, USER.md written, knowledge retrieval wired). But after the foundation, they diverge. Each axis needs different tools, different agents, and different integration work. The previous orientation only described Axis 1 well. Let me do all three.

---

## Polly Is a Mod-Pack, Not a Standalone App

This is the reframe that changes the task list. Polly is not Rowboat or Onyx or Goose — it is an *integration layer* that glues together existing open-source tools into a coherent instrument. The intellectual work is in choosing the right tools, wiring them correctly, and wrapping them in SOULs and routing that make them feel like one system.

You've evaluated a lot of repos in this project. Here's what actually earned a place in the mod-pack vs. what got studied and set aside:

**Accepted — these are in Polly.**

- **OpenClaw** — the gateway, the agent runtime, the MCP integration layer. This is the spine.
- **Obsidian** — canonical knowledge store. Not negotiable.
- **QMD** — hybrid BM25 + vector search over the vault. Already installed.
- **Ollama** — local inference, grows in importance after Mac Studio.
- **iblai-router** — stopgap complexity-based routing. Replaced post-Mac Studio by the real RAG-confidence routing.
- **Kokoro-82M (via mlx-audio)** — local TTS. Replaces ElevenLabs as default.
- **Kavita** — ebook library. PageIndex layered on top for RAG.
- **slskd + beets + Plexamp** — music pipeline. Already built.
- **Ghost + Hugo + ghost-sync** — publishing pipeline. Already running.
- **Cloudflare Tunnel** — remote access. Already working.
- **Syncthing → iCloud bridge via Mac Studio** — vault sync (post-May 28).

**Studied — pick pieces, don't adopt wholesale.**

- **Rowboat** — the UX and aesthetics are what you originally wanted for Polly-Electron. Now that Polly is iOS-first, Rowboat's desktop patterns are reference not blueprint. The thing to actually steal: its "Obsidian-compatible markdown vault in `~/.rowboat/`" framing — the idea that the user can inspect and edit the system's working memory directly. Polly has been doing this but less explicitly; making it a first-class affordance would be valuable.
- **Goose** — the gRPC/ACP transport protocol and the "Custom Distros" pattern. If Polly ever moves off OpenClaw onto its own stack, Goose's architecture is the reference. The Recipe system is close to what Polly's Skills want to be.
- **OpenClaude** — the `openclaude.proto` gRPC definition is clean transport spec. The `DirectConnectSessionManager` pattern (POST session → WebSocket for streaming → permission forwarding) is a good model for iOS ↔ gateway connections.
- **Claude Code** — the four-layer context compression with circuit breakers is the architecture Polly needs for progressive autonomy routing. The shared-prefix + per-agent-SOUL cache optimization saves 90% on input tokens for agents 2+ in a group chat. These patterns validate and refine what you're building.
- **EdgeClaw (OpenBMB)** — the S1/S2/S3 privacy sensitivity classification is worth studying as a reference architecture for Polly's constitutional design, even if you don't run it.

**Rejected — not a fit.**

- **ClawRouter** — USDC micropayment routing is antithetical to your infrastructure values.
- **Onyx** — team-oriented enterprise search platform. Too heavy, pulls against Polly's intentionality.
- **Kilo Code Gateway** — another middleman over OpenRouter. No benefit.

The Polly mod-pack thesis: **you don't build RAG, routing, or agent orchestration from scratch. You integrate them, wrap them in SOULs and constitutional epistemology, and route them through the domain taxonomy.** The intellectual work is the integration, the naming, and the curation — not the infrastructure.

---

## Axis 1: The Second Brain (Obsidian + Knowledge Bloom)

The Obsidian vault is the primary representation of you. Every axis depends on this working. But a vault is not automatically a second brain — it's a folder of markdown files. The thing that makes it a brain is the *graph*: the wikilinks, the tags, the backlinks, the ability to traverse from one concept to related ones. And graphs don't grow automatically from captures. This is the piece the previous orientation missed.

### The Knowledge Bloom Insight

You specced this explicitly in `KNOWLEDGE_GRAPH_BLOOM.md`. The core diagnosis: the current knowledge write path stops at Stage 1 (content discovered, triaged, saved as an import/inbox note). It doesn't execute Stage 2 (content normalized into durable KB notes, cross-linked into the existing graph, import promoted or archived).

The effect of running Stage 1 many times without Stage 2 is exactly what you're probably experiencing: **more files, not more connected memory**. The vault has a larger `_inbox/` or `Imported Docs/` folder and the wikilink graph is thin and under-connected. Agents can search, but the search returns isolated imports rather than the dense network of linked concepts that makes retrieval powerful.

**Bloom** is the name for what happens when Stage 2 runs correctly. A single imported document should produce multiple connected vault notes:

- **SOP note** — reusable procedure extracted from the doc
- **Topic note** — canonical concept the doc discusses
- **Project note** — planning or context for a named project
- **Organization note** — named entity (person, institution, company)
- **Decision record** — a choice documented in the source
- **Updated import** — the original, now with outbound wikilinks to all the above

The import becomes a hub note. The extracted notes become its neighbors. The graph gets new nodes *and* new edges. That's bloom.

### Where Knowledge Is Surfaced

This is the other thing the previous orientation missed. Knowledge retrieval isn't one thing — it's a layered system:

**L1 — Auto-loaded every session (~10-20 files).** The five-domain definitions, constitutional epistemology commitments, current active projects, mental models, routing preferences, `POLLY_WIKI_SCHEMA.md`. Lives in `USER.md` + a shared `POLLY_L1.md` in the main workspace. Every agent loads this at session start. This is what makes agents *know who you are* before the first message.

**L2 — On-demand via QMD search (~thousands of notes).** Full vault contents. Retrieved when an agent decides a query warrants knowledge lookup. Uses the DIRECT/ADJACENT/ABSENT confidence framework from the Agent Behavior Contract.

**L3 — Reference corpus (ebooks via PageIndex, post-Mac Studio).** External sources. Lower confidence threshold than vault because these are curated-by-others, not curated-by-you.

**The routing rule:** would an LLM making a mistake without this knowledge be dangerous or embarrassing? L1. Merely inconvenient? L2. Useful but not required? L3.

### What's Missing Right Now

The vault has 87 files and QMD indexes them. But:

1. **No `POLLY_WIKI_SCHEMA.md` in the vault root.** This is the schema document that prevents LLM drift. Without it, every ingest session reinvents conventions. With it, agents operate from the same page-type definitions, frontmatter fields, cross-reference conventions, and L1/L2 routing rules. This is a one-time writing job. You've specced what goes in it — just need to write the file.

2. **No `POLLY_L1.md` in the main workspace.** The shared L1 layer that every agent loads. Currently each agent has its own SOUL and USER.md but there's no cross-agent shared knowledge baseline. This file is small (10-20 lines of references) but load-bearing.

3. **No `/wiki ingest` skill.** The command that runs the full bloom pipeline: read schema → scan index → extract and classify → update/create pages → update index → log → git commit → QMD re-index. Without this, Stage 2 doesn't happen. You've specced this — just need to build it.

4. **Claim-shaped titles not enforced.** The spec amendment you drafted: note titles should be assertions ("granular synthesis collapses under high polyphony in norns") not categories ("norns-synthesis-notes"). This provides retrieval signal at the cheapest possible point — the title is read before content. Agents need this in their SOUL as a vault write-back rule.

5. **`brain-ingest` command pattern.** Your spec addition for on-demand media ingestion — voice memos, YouTube talks, conference recordings become structured vault notes with frontmatter and wikilinks. This isn't blocking daily use but it's the move that makes *non-session* media enter the corpus without manual rewriting.

### Axis 1 Foundation Checklist

To make the vault actually function as a second brain (not just a searchable folder), you need:

- `POLLY_WIKI_SCHEMA.md` written and placed in vault root
- `POLLY_L1.md` written and placed in `~/.openclaw/workspace/`
- Agents' SOULs include: vault write-back rules, claim-shaped title convention, DIRECT/ADJACENT/ABSENT framework, standard frontmatter schema
- QMD collection properly named (`vault`) and embeddings regenerated
- Scribe and Librarian agents provisioned with the bloom pipeline awareness
- Git initialized in the vault so ingest commits create version history
- **Bulk backlog seeded** via schema-guided frontier model pass (see next section)
- `/wiki ingest` skill built (Phase 2-ish — can defer if manual ingestion works for now)

---

## The Bulk Seeding Strategy

The vault has 87 files. Your actual knowledge footprint is vastly larger — Claude conversation exports, bookmarks, Apple Notes, old docs, ebook highlights, maybe email archives. If you build the bloom pipeline and only ingest from the current moment forward, the graph compounds slowly from a thin base. A one-time heavy-lift seeding with a frontier model can take the vault from 87 → 400-600 connected notes in a few days. The pipeline then maintains and grows a dense graph rather than bootstrapping one.

This has to be done carefully. Bulk LLM ingest of heterogeneous material has a specific failure mode: it produces a lot of plausibly-structured notes that don't actually reflect how *you* think. The model imposes its own ontology — generic framings, over-generalization, titles that sound like a textbook rather than a claim. A vault bloated with 500 shallow generic notes is worse than 87 deep personal ones, because retrieval returns the shallow ones more often. Schema drift compounds (the ETH Zurich finding).

The protection against this failure mode is to **write the schema first, pilot small, then bulk with few-shot examples from the pilot.** Four stages:

### Stage 1 — Schema First (half a day, manual)

Write `POLLY_WIKI_SCHEMA.md` entirely by hand. This is irreducibly your work — no model should write it for you. It defines:

- The five domains (Sigils, Signals, Scrolls, Glyphs, Grids) with scope and file pattern examples
- Page types: `domain-note`, `practice`, `project`, `concept`, `reference`, `raw-ingest`, `sop`, `organization`, `decision`
- Required YAML frontmatter fields per page type
- L1 vs L2 routing rules for new knowledge
- Cross-reference conventions (how Signals pages link to Sigils pages)
- Claim-shaped title examples drawn from your own work
- Lint rules: orphan detection, stale content threshold, cross-reference minimum
- The constitutional epistemology layer that applies to all pages

This document constrains every subsequent step. Without it, the bulk pass invents its own schema and you're either stuck with it or doing a huge retroactive reformat.

### Stage 2 — Pilot (one day, heavy review)

Pick one corpus item you remember producing real thinking in — a Claude conversation export probably, or a dense bookmark folder. Ingest *just that one* through Claude Sonnet or Opus with the schema as context. Review every note it produces. Correct titles, merge duplicates, redirect wikilinks, fix framings that sound like the model rather than you.

This teaches you what the model gets right and wrong. Critically, it gives you **a corrected pilot the model can learn from** on subsequent runs. Don't skip this.

### Stage 3 — Bulk Seed with Few-Shot Examples (2-3 days, batched review)

Run the frontier model over your backlog (all Claude exports, bookmarks, old docs) with three things as context: the schema, your corrected pilot notes as few-shot examples, and the existing 87 vault files as the graph to link into. The model has seen what "Brett's vault actually looks like" and can match that register.

Review in batches, not per-note. Accept the 80% that reads right; pull the 20% that feels off and either correct or discard. Expected output: 300-500 new notes added to the vault.

**Model choice:** Claude Sonnet or Opus for the reasoning depth — deciding "is this an SOP note or a topic note, what entities to extract, what to link to" benefits from a frontier model. Not Haiku. Budget: probably $20-50 of Anthropic API for the full bulk seed. One-time cost, permanent uplift to the vault.

**What to seed and what to skip:**
- Seed: Claude conversation exports where you did real thinking, bookmarks you actually curated, old project docs, ebook highlights you saved
- Skip: ephemera (receipts, calendar invites, routine emails), duplicates, anything you wouldn't miss if it vanished
- Triage before ingestion, not after

### Stage 4 — Switch to Incremental Bloom (ongoing)

At this point the vault is dense enough that the bloom pipeline has rich context to cross-link against. Stage 2 of the bloom pipeline (normalization into durable notes, wikilinks to existing graph) actually works well because there's a real graph to link to. Every new capture bloomes into a handful of connected notes rather than sitting isolated.

### Why This Order Matters

You can't seed well without a schema because the model invents one. You can't trust bulk output without a pilot because you don't yet know what the model gets wrong with your material. You can't run incremental ingest well without a dense graph because new captures have nothing to link to. Each stage unblocks the next.

The sequence also protects against the trap of **seeding in place of thinking.** The schema-writing step forces you to decide what your vault ontology actually is before the model gets a vote. The pilot review step forces you to engage with how the model sees your material before committing 500 notes. By the time bulk runs, you've done the load-bearing intellectual work and the model is executing against your decisions.

**Honesty check on review bandwidth.** Stage 2 pilot is unavoidable — that's a full day of close reading and correction. Stage 3 bulk review is batched but still substantial (probably 3-4 hours total across a few sessions). If that bandwidth isn't available, scale the pilot smaller (one short conversation instead of a full export) and the bulk more cautiously (one corpus at a time — Claude exports first, bookmarks later).

---

## Axis 2: Cowork (Agent Teams That Produce Artifacts)

This is the axis the previous orientation entirely missed. You didn't build Polly to chat with agents that know you — you built it to have agents that *make things* with you. Norns scripts. Max patches. Cover letters. SuperCollider engines. p5.js sketches. Ghost posts. The agents are your collaborators, not your audience.

### The Cowork Teams (From Your 43 Templates)

Your team taxonomy is already specced. The ones actually needed for the cowork axis:

**Dev Team (Sigils work):**
- `@code_architect` — plans before building, asks clarifying questions, thinks about structure
- `@backend` — writes server-side code, APIs, data pipelines
- `@frontend` — writes UI code, React/RN/Expo, component design
- `@design_eng` — prototypes with code, p5.js, visual programming
- `@qa_guy` — tests, edge cases, regression, pedagogical skepticism
- `@security_audit` — reviews for security issues, capability leaks, attack surface

**Signals Studio** (not yet in 43 templates but specced) — Norns/Monome, SuperCollider, Max/MSP, synthesis. This is a team that understands an instrument is never done, that constraints create meaning in sound design, and that the patch is the artifact.

**Content Studio / Scrolls work:**
- `@scribe` — captures, enriches, edits prose into wiki-linked notes
- `@professor` — explains, teaches, generates curriculum
- `@writer` / `@editor` — long-form writing, voice matching, structural edits

**Glyphs:**
- `@designer` — visual work, p5.js, generative art, design systems, typography

### The Cowork Tool Integrations You Need

This is where the mod-pack thesis matters most. For cowork to actually work, agents need specialized tools wired up:

**For coding work (Norns/Max/SuperCollider/iOS/web):**
- **OpenCode or OpenClaude** as the coding agent substrate. The `@code_architect` and `@backend` agents should be able to delegate file-heavy coding tasks to a Claude Code-style agent running on the gateway. The gRPC transport from OpenClaude is the right model: `@backend` in OpenClaw hands off a coding task to an OpenCode/OpenClaude session, which does the actual file manipulation, then returns artifacts. Your agents stay in charge of *what* to build; the coding agent handles *how*. This is the "integrated Claude Code-like functionality" you mentioned.
- **Weft (`weft-codegen`)** — identified in your memory as a legitimate skill for Polly to write and execute Weft programs as output format for workflow-shaped requests. Relevant to cowork for programmatic output.
- **Context7** — library documentation fetching. When `@code_architect` needs current API docs, this is the tool.
- **GitHub MCP** — repo operations, issues, PRs. Already compatible with OpenClaw.
- **File system tools** — MCP filesystem server, or a wrapped version that respects the workspace boundary.

**For creative coding (audio/visual):**
- A dedicated **Norns skill** that knows the norns script structure (the template you've documented), SuperCollider engine patterns, grid integration, parameter systems. `@design_eng` or a Signals Studio agent invokes it.
- A **Max patch skill** — harder because Max is a visual language, but Max 9 supports scripting and node.script objects. Possibly a text-format patch generation skill that outputs `.maxpat` JSON.
- A **p5.js skill** — simpler, text-based, well-documented. Should be easy to wire up for `@design_eng`.
- A **SuperCollider skill** that handles `.scd` files and engine patterns.

**For writing work:**
- `@scribe` needs vault write-back fully wired (Axis 1 dependency).
- `@writer` needs access to your existing writing (vault) for voice matching.
- Publishing pipeline — Ghost API + Hugo build triggers — wired as a skill the writer team can invoke.

**For job search cowork:**
- A **job board scraper skill** (HigherEdJobs, Chronicle, institution sites, LinkedIn).
- A **cover letter skill** that reads your CV, past cover letters, teaching philosophy from the vault and drafts tailored material.
- A **CV tailoring skill** that adjusts resume sections per posting.
- An **application tracker** (vault note with consistent schema, or a skill that maintains it).

### How Rowboat Potentially Fits Cowork

You asked specifically about Rowboat. Here's the honest answer:

Rowboat Desktop isn't going to slot into Polly as a backend — the architectures are too different and you'd be adopting duplicate infrastructure. But Rowboat Desktop's *UX patterns* are where it earns its place in your thinking:

1. **Inspectable working memory.** Rowboat makes `~/.rowboat/` visible and editable as an Obsidian-compatible vault. Polly should do this explicitly: the agent workspaces at `~/.openclaw/agents/{id}/` should be treated as user-inspectable, not hidden infrastructure. The iOS app's eventual "Moltbook" spec is essentially this idea — an agent file browser.

2. **Workflow editor as a first-class UI.** Rowboat Studio's visual workflow editor is the pattern for Polly's "Agent Swarms" spec. Not immediately — your current swarm coordination is handled by the Liaison/Ward — but when you're ready to build team orchestration UI, Rowboat's approach is the reference.

3. **Copilot-assisted agent configuration.** The idea that configuring an agent is itself an AI-assisted task. Relevant for Polly's Scout and the "Re-introduce yourself" flow.

Rowboat doesn't replace anything in Polly. It refines how you think about a few UX surfaces. Study it; don't integrate it.

### Axis 2 Foundation Checklist

- Dev team agents provisioned with SOULs that include **tool vocabulary** for their domain (coding agents need file tools, Signals agents need audio skills, writing agents need vault write-back)
- **OpenCode or OpenClaude integration** as the heavy-coding-task substrate for `@backend` and `@code_architect`
- **Specialized skills** built for Norns, SuperCollider, p5.js, Max (progressively — Norns first since it's your most active creative domain)
- **Agent handoff protocol** — how one agent delegates to another (or to a coding substrate) and receives results back
- **Artifact storage** — where do generated artifacts live? Proposal: in a `_workbench/` folder inside the vault so they participate in the knowledge graph

---

## Axis 3: Operator (Agents That Run the Machinery)

The third axis is about agents that handle infrastructure and automation so you don't have to. This is the "file system crawling, diagnosing system operations, scraping job boards" vision. It's also the axis most likely to actually save your time day-to-day.

### The Operator Capabilities You've Specced

From your `polly-openclaw-wishlist-v2.md`:

**Infrastructure monitoring:**
- Docker container health on the NAS (Plex, Immich, Ghost, AnythingLLM)
- SSH-based diagnostics when containers are unhealthy
- Push alert routing based on severity schema
- OpenClaw gateway health and LaunchAgent status

**File system automation:**
- Crawl and organize Downloads, Desktop, Documents
- Route screenshots by project context
- Archive completed project folders
- Route Supernote exports to Obsidian inbox

**Daily briefing:**
- Morning briefing card assembled from multiple sources
- Calendar events, reminders, pending items, unfinished threads
- Practice Layer signal (which domain has gone quiet)
- Job listing digest

**Publishing automation:**
- Ghost post drafting and publish flow
- Hugo build triggers
- Cross-platform publishing (syndication)

**Job search automation:**
- Scheduled scraping of job boards
- Dedup against already-seen jobs
- Scoring against stored criteria profile
- Digest delivery

### Agents for the Operator Axis

Your existing templates cover most of this if the right ones get provisioned:

- **`@janitor`** (part of Maintenance Crew) — system hygiene, file organization, archive management. This is the agent that actually crawls filesystems and organizes things.
- **Ambient Agent** — surfaces proactive notifications. Daily briefing assembly lives here.
- **`@administrator`** (your admin persona) — email triage, calendar, reminders, scheduling. Handles the "clerical" autonomy.
- A new agent or skill for **infrastructure monitoring** — not yet specced but plausibly an extension of `@backend` or a dedicated `@ops` agent.
- A new agent or skill for **job search operator mode** — you've specced the capabilities but not the agent that runs them.

### Operator Tool Integrations

**For file system work:**
- MCP filesystem server with the right permissions. Scoped to workspace + specific folders.
- Hazel and Alfred exist as macOS automation — question is whether Polly triggers them or replaces them. Probably triggers initially, replaces gradually.

**For NAS infrastructure monitoring:**
- You flagged this as an open question: Docker socket mount vs. SSH commands. The Docker socket gives richer monitoring but larger attack surface. SSH is simpler but needs stored credentials. For your security posture, SSH with a dedicated key rotated quarterly is probably right.

**For scheduled tasks:**
- OpenClaw heartbeat cron runs scheduled agent tasks. `HEARTBEAT.md` is where these get declared. Daily briefing at 7am, job scrape at 6am, infrastructure check every hour.

**For push notifications:**
- The Phase 1B/2 iOS spec covers this — push registration, severity routing, rate limiting. Since iOS is deferred, operator pushes currently go to macOS notification center via the gateway.

### Axis 3 Foundation Checklist

- **`@janitor` and Ambient Agent provisioned** with the right tool vocabulary
- **Cron skills declared in HEARTBEAT.md** for scheduled operator tasks
- **Filesystem MCP** wired with appropriate scopes
- **NAS SSH access** set up with dedicated key
- **Job board scrapers** built as skills (one per board, factored common)
- **Daily briefing assembly skill** that composes the morning card from multiple sources
- **Push routing severity schema** defined (what pushes immediately vs. what batches)

---

## The Unified Foundation Revisited

The previous orientation's four-part foundation (A. infrastructure stable, B. agents provisioned, C. Scout runs, D. knowledge retrieval wired) is still correct. But it's the foundation for *all three axes*, not just Axis 1. Let me expand each part with the full picture:

### Part A — Infrastructure Stable (PDF task list)

Unchanged from the previous version. Groq config, `qmd embed -f`, LaunchAgents, renewed Google API key, vault info in USER.md, MCP config key. 1-2 hours of work.

### Part B — Agents Provisioned with Proper SOULs

Expanded from "six dev team agents" to include the full cowork and operator roster. Prioritized order:

1. **Dev team (6 agents)** — code_architect, backend, frontend, design_eng, qa_guy, security_audit. These are your most frequent collaborators.
2. **Scribe and Librarian** — the knowledge management agents. Without these, the vault doesn't bloom.
3. **Ward/Liaison** — the routing agent (single agent, dual mode per your spec). Provisioned in solo mode first.
4. **Scout** — runs once during onboarding, writes USER.md, goes dormant.
5. **Janitor and Ambient Agent** — operator axis foundation.
6. **Administrator, Professor, Writer, Designer** — as you need them for specific work.
7. **Signals Studio agents** — when you're ready to do Norns/SC cowork.

For each agent: create via `agents.create`, paste full SOUL from `POLLY_AGENT_TEMPLATES.md`, set model via routing policy, verify it can read USER.md, have one real conversation to shake out SOUL issues.

### Part C — Scout Runs Once

Unchanged. Write USER.md via Scout conversation, distribute to every agent via `agents.files.set`. Without this, every agent starts cold.

### Part D — Knowledge Retrieval Fully Wired

Expanded to include the knowledge bloom pipeline:

- QMD tool vocabulary in every agent SOUL
- `POLLY_WIKI_SCHEMA.md` in vault root (**hand-written, not model-generated**)
- `POLLY_L1.md` in main workspace
- Standard frontmatter schema embedded in Scribe's SOUL
- DIRECT/ADJACENT/ABSENT framework in every agent SOUL
- **Bulk backlog seeded** via four-stage frontier pass (schema → pilot → bulk with few-shot → incremental)
- `/wiki ingest` skill built (deferrable; manual ingest works for a while)
- Claim-shaped title convention in Scribe and Librarian SOULs
- Git initialized in vault (required before bulk seed — version history for rollback)

### Part E (New) — Cowork Tool Substrate

This is what the previous version missed entirely. For agents to actually produce artifacts:

- **OpenCode or OpenClaude** running on the gateway as a delegation target for heavy coding work
- **Context7** wired as a skill for library docs
- **GitHub MCP** connected
- **Domain-specific skills** for at least Norns (your most active creative domain) and p5.js
- **File system MCP** scoped to workspace + vault
- **Publishing pipeline** (Ghost + Hugo) wired as a skill

Not all of these need to be ready at once. Minimum for useful cowork: OpenCode/OpenClaude + file system MCP + GitHub MCP. Everything else progresses.

### Part F (New) — Operator Tool Substrate

Minimum for useful operator axis:

- **Heartbeat cron** declared for at least daily briefing and one scheduled check
- **NAS SSH** with dedicated key
- **Filesystem MCP** with scoped permissions
- **Push or notification routing** to your preferred surface (macOS notification center while iOS is deferred)

---

## The Revised Plan — Three Weeks to Minimum Viable Polly

The previous five-day plan was too narrow (built Axis 1 and stopped). The two-week plan was closer but skipped the bulk seed that makes the vault actually dense. Here's the three-week plan that builds all three axes on a properly seeded knowledge base.

**Week 1 — Axis 1 foundation + schema:**

- Day 1: Run the PDF task list (infrastructure stable)
- Day 2: Run Scout manually, write and distribute USER.md. Initialize git in the vault.
- Day 3: Write `POLLY_WIKI_SCHEMA.md` by hand. This is the day nothing gets automated. You're defining the ontology.
- Day 4: Write `POLLY_L1.md`. Provision Scribe and Librarian with full SOULs + bloom awareness. Wire QMD tool vocabulary.
- Day 5: **Pilot ingest.** Pick one Claude conversation export. Run it through Sonnet/Opus with the schema as context. Review every note. Correct titles, merge duplicates, fix framings. This is heavy-read-and-correct work.

**Week 2 — Bulk seed + Axes 2/3 bootstrap:**

- Day 1: **Bulk seed session 1.** Run frontier model over a batch of Claude exports with the schema + corrected pilot as few-shot examples. Batched review — accept the 80% that reads right, correct or discard the 20%.
- Day 2: **Bulk seed session 2.** Second batch — bookmarks, old docs, ebook highlights (selectively). Continue batched review.
- Day 3: Provision dev team (6 agents) + Janitor + Ambient Agent. The vault is now dense enough that these agents have real knowledge to work against.
- Day 4: Wire OpenCode or OpenClaude on the gateway as coding substrate. Test with one real coding task that would have been harder without your now-dense vault context.
- Day 5: Wire filesystem MCP and GitHub MCP. Test with `@janitor` organizing Downloads.

**Week 3 — Operator axis + stabilization:**

- Day 1: Declare first heartbeat cron job (daily briefing at 7am). Write the briefing assembly skill.
- Day 2: Build one operator skill end-to-end (probably a job board scraper).
- Day 3: Run through a real cowork task — ask `@design_eng` for a p5.js sketch, see how well it draws on vault context. Note what's missing.
- Day 4: Run through a real operator task — morning briefing, filesystem organization, infra check. Note what's missing.
- Day 5: Hold. Don't build anything. Look at what's broken from Days 3-4 and fix only what blocks daily use.

**After three weeks:** you have minimum viable Polly across all three axes on a dense, well-linked vault. Agents know you because USER.md + L1 layer is written *and* because the vault they query has real texture. Knowledge blooms from new captures into a graph that already has nodes to link to. Coding agents delegate to OpenCode with vault context. Janitor organizes files. Ambient agent delivers a morning briefing. Scout is dormant.

**After that, you use Polly for a month** before building anything else. Use tells you what's missing better than any spec can.

---

## The Deferred Vault (Unchanged Essentially)

Same as before but with the three axes acknowledged:

**Axis 1 deferred:** Practice Layer, Dream Logic, Structural Analogy, Metacognitive Dashboard, Temporal Intelligence, Oral History, Cognitive Artifact export, Epistemic Immune System, the Archivist agent.

**Axis 2 deferred:** Max patch skill, full SuperCollider skill, advanced Norns skill (beyond basic script scaffolding), Designer persona with p5.js pipeline and theme system, Agent Swarms template UI, Chorus mode.

**Axis 3 deferred:** Full household nodes (multi-person), Journey of Faith project support, advanced infra monitoring dashboards, the Programmer persona's workflow-first implementation, complex operator workflows.

**Cross-cutting deferred:** iOS app Phase 1A and 1B completion, Anti-Productivity mode, policy engine, theme system (Bridget Riley/Karel Martens aesthetic frameworks), voice mode and Ward mic button.

All of these are real. All matter. None are blocking you right now.

---

## The Single-Sentence Version (Revised)

Previous v1: run through the PDF task list, run Scout once, provision your six dev team agents with proper SOULs, wire QMD into their tool vocabulary — and then use Polly for a week before building anything else.

Previous v2: run through the PDF task list, run Scout once, provision Scribe + Librarian + the six dev team agents + Janitor + Ambient Agent with proper SOULs, write the schema docs, wire QMD into agent tool vocabulary, wire OpenCode/OpenClaude as coding substrate, wire filesystem + GitHub MCP, declare one heartbeat cron for daily briefing — and then use Polly for a month before building anything else.

Current: **Run through the PDF task list, run Scout once, hand-write `POLLY_WIKI_SCHEMA.md` and `POLLY_L1.md`, provision Scribe + Librarian + the six dev team agents + Janitor + Ambient Agent with proper SOULs, wire QMD into their tool vocabulary, pilot-ingest one Claude export and review every note, bulk-seed your backlog through a frontier model using schema + pilot as few-shot examples, wire OpenCode/OpenClaude as coding substrate, wire filesystem + GitHub MCP, declare one heartbeat cron for daily briefing — and then use Polly for a month before building anything else.**

That's the real foundation. Infrastructure, agents, schema, dense knowledge, cowork substrate, operator substrate — all at the minimum level that lets the instrument start playing across all three axes on a vault that has real texture. Everything in the deferred vault follows from use of this foundation, not from more speccing.

---

## What to Actually Stop Doing

Unchanged. Stop writing new specs for unimplemented features. Stop planning iOS app features. Stop reorganizing openspec. Stop designing the "perfect" routing architecture.

**New addition:** Stop evaluating new tools and repos. You have enough. The mod-pack thesis means choosing and integrating, not continuing to evaluate. If a tool didn't make it into the "Accepted" list above, let it go. Come back to evaluation only if the current stack has a specific, identified gap.

---

## The Real Thread You've Lost

The thread is this: **Polly is a mod-pack of open-source tools, unified by constitutional epistemology, the five-domain taxonomy, and the agent SOUL system, that functions as a second brain (Axis 1), a cowork collaborator (Axis 2), and an operator (Axis 3) for your specific practice.**

Every spec, every repo evaluation, every feature on the wishlist serves one of these three axes. When you're in the weeds, ask: which axis does this serve? If the answer is fuzzy, the feature probably isn't ready to build yet. If the answer is clear, the feature has a home.

The previous orientation described an instrument that knows you. That's the second brain axis alone. The real Polly is an instrument that knows you, works with you, and runs the machinery for you. Three axes, one foundation, one instrument.

---
*Ingested: 2026-05-25 | See also: [[Polly Framework]] (active project note)*
