# Architecture Spec — AI Factory in OpenClaw

## 1. Problem Framing
The core architectural question is: **What resources are shared between the AI factory (5 revenue departments) and Brett's existing personal/creative OpenClaw system ("Polly"), and which must be strictly isolated to avoid negative impact?** The six shared resources to consider are:
(a) filesystem/workspaces, (b) local model compute (Ollama RAM), (c) cloud provider rate-limit budgets (via Polly-Router), (d) credentials/secrets, (e) cron/automation slots, (f) operator attention & routing (via Mission Control and agent bindings).

The factory must not degrade Polly’s reliability, increase latency, or risk data leakage. Isolation must be evaluated against these dimensions.

## 2. Isolation Options — Honest Comparison

### A. Same Gateway, new sibling agents (`workspace-factory-*`)
- **Isolates**: Separate workspace dir (`~/.openclaw/workspace-factory-<id>`), separate agentDir, separate cron ownership, separate tools policy (can restrict dangerous tools), separate model (can assign different model), separate session store.
- **Does NOT isolate**: 
  - Filesystem: absolute paths can reach other host locations unless sandboxing is enabled (doc: `docs/concepts/multi-agent.md` warns workspace is default cwd, not hard sandbox). 
  - Local model compute: shares the same Ollama instance; RAM contention is real (see §4). 
  - Cloud budgets: draws from same Polly-Router dailyRequestLimit pool (shared across all agents using `polly-router/auto`). 
  - Credentials: no automatic isolation; secrets stored in agentDir but file/system tools could read other agents’ files if workspaceAccess not enforced. 
  - Cron slots: adds to system-wide cron load; no quota per agent. 
  - Operator attention: appears in Mission Control alongside existing agents; increases UI clutter and potential notification noise.
- **Operational cost**: Lowest—just `openclaw agents add` with new workspace. No extra processes.
- **Blast radius if misbehaving**: High. A rogue agent could: 
  - Exhaust Ollama RAM, evicting the 32B model used by Polly. 
  - Burn cloud budgets, triggering rate limits for Polly. 
  - Fill disks or runaway cron jobs. 
  - Read/write arbitrary files via shell/tools if not restricted (depends on tools.deny and sandbox).
- **User view in Mission Control**: Appears as another agent card in AgentStatusGrid; can be themed via distinct identity.emoji/theme.

### B. Same Gateway, sandboxed agents (workspaceAccess none, Docker/podman — NOTE docker NOT installed, evaluate SSH-to-NAS backend)
- **Assumes**: Using OpenClaw’s sandbox with `backend: ssh` pointing to Brett’s NAS at 192.168.1.199 (verified reachable). 
- **Isolates**: 
  - Filesystem: sandbox workspaceAccess: none gives an isolated workspace under `~/.openclaw/sandboxes/<agentId>/`; the agent sees `/workspace` as that isolated dir (no access to host filesystem unless explicitly mounted). 
  - Local model compute: still uses host Ollama (unless we also sandbox the model caller—unlikely). So **RAM contention remains** because the agent process still runs on host and calls Ollama locally. 
  - Cloud budgets: still shared (agent uses same Polly-Router). 
  - Credentials: secrets remain in host agentDir; sandbox does not protect them from the agent process itself. 
  - Cron slots: still host-based. 
  - Operator attention: still appears in Mission Control.
- **Does NOT isolate**: 
  - Local Ollama RAM (same host). 
  - Cloud budgets. 
  - Credentials (agent can still read its own agentDir). 
  - Host CPU/IO (sandbox limits filesystem but not host resources). 
  - If backend is SSH, adds network latency and dependency on NAS availability.
- **Operational cost**: Medium—requires configuring sandbox per agent, maintaining SSH key/trust to NAS, and verifying NAS has needed tooling (Ollama client? Actually the agent still needs to call Ollama; if we want model isolation too, we’d need to run Ollama inside sandbox, which is complex). 
- **Blast radius if misbehaving**: 
  - Reduced for filesystem damage (sandbox prevents host writes unless rw mount). 
  - Still high for RAM/cloud-budget exhaustion and credential leakage (agent can still exfiltrate secrets via network if compromised). 
  - SSH backend adds risk of NAS being overwhelmed or becoming a bottleneck.
- **User view in Mission Control**: Same as A, but could add a visual indicator (e.g., badge) for sandboxed agents (would require Mission Control extension).

### C. Separate OpenClaw profile / state dir (`~/.openclaw-factory/`, own gateway, own port, own config)
- **Isolates**: 
  - Fully separate state: workspace, agentDir, configs, cron jobs, session stores, model cache ( lớllama models pulled are cached under `$HOME/.ollama` though—see note). 
  - Filesystem: root workspace is separate; no cross-access unless deliberate symlinks. 
  - Local model compute: **still shares the host Ollama daemon** because Ollama runs system-wide on port 11434; however, we can mitigate by using different model aliases or relying on cloud models to avoid loading large local models concurrently. 
  - Cloud budgets: **separate Polly-Router instance** (since config is isolated) → independent dailyRequestLimit budgets. 
  - Credentials: isolated agentDirs and secrets. 
  - Cron slots: isolated to factory profile’s crontab. 
  - Operator attention: factory runs on its own gateway port (e.g., 18790); Mission Control would need to be duplicated or federated to view both; alternatively, factory could expose its own minimal status endpoint.
- **Does NOT isolate**: 
  - Underlying hardware: CPU, RAM, disk I/O on host. 
  - Ollama daemon: still a single system service; concurrent large model loads will contend for RAM (see §4). 
  - If factory pulls the same large models, they will compete in the same Ollama LRU cache.
- **Operational cost**: Higher—requires maintaining a second OpenClaw instance (separate `openclaw.json`, systemd/service or launchagent, gateway port). Updates must be applied to both profiles. 
- **Blast radius if misbehaving**: 
  - Limited to factory profile: cannot corrupt Polly’s config, workspace, or cron jobs. 
  - Still can exhaust host RAM/Ollama resources if it loads large models concurrently with Polly. 
  - Cloud budget isolation protects Polly’s limits.
- **User view in Mission Control**: Factory would need its own Mission Control instance (or a federated view). Simplest: factory runs its own Mission Control on its gateway port, accessed separately.

### D. Hybrid: separate profile for the business, but a read-only view into the existing system
- **Approach**: Use option C (separate profile) for factory’s primary state, but mount the existing Polly workspace as read-only inside the factory sandbox (or via symlinks under policy) to allow factory agents to read Polly’s data (e.g., templates, knowledge base) without risk of mutation.
- **Isolates**: 
  - Writes: factory cannot alter Polly workspace (enforced by ro mount or workspacePolicy). 
  - Separate cron, agentDir, config, clouds budgets (if separate profile). 
  - Can still share read-only knowledge (e.g., symlink to `~/.openclaw/workspace/vault` mounted ro).
- **Does NOT isolate**: 
  - Local Ollama RAM (same host). 
  - If factory uses cloud models exclusively, avoids local RAM contention for those calls; but if any agent needs a large local model, contention remains. 
  - Credentials: factory secrets remain isolated; read-only mount does not expose Polly’s secrets if they are not in the mounted tree.
- **Operational cost**: Similar to C, plus setup of read-only mounts/symlinks and vigilance to avoid accidental writes.
- **Blast radius if misbehaving**: 
  - Factory cannot damage Polly workspace (guard by ro mount). 
  - Still risks RAM/cloud-budget exhaustion if factory misbehaves. 
  - Read-only mount mitigates one vector of corruption.
- **User view in Mission Control**: Factory could have a widget that displays Polly’s read-only status (or vice versa) via the exposed APIs; otherwise two separate UIs.

## 3. Recommended Architecture
**Choose Option C: Separate OpenClaw profile / state dir (`~/.openclaw-factory/`).**  
Reasoning: This provides the strongest isolation for the six shared resources except local Ollama RAM, which we manage via strict concurrency caps and cloud-model preference (§4). It guarantees that factory misbehavior cannot corrupt Polly’s config, workspace, or cron jobs—critical for Brett’s hard requirement of zero negative impact. The separation of cloud budgets protects Polly’s rate limits. Operational overhead is acceptable given the stakes.

### Agent Roster (factory profile)
All agents reside under `~/.openclaw-factory/agents/<id>/` and `~/.openclaw-factory/workspace-<id>/`.

| Agent ID | Name | Workspace Path | One-line Role |
|----------|------|----------------|---------------|
| `factory-orchestrator` | Factory Orchestrator | `~/.openclaw-factory/workspace-factory-orchestrator` | High-level planning, task decomposition, department coordination; delegates to department agents. |
| `dept-etsy-pod` | Etsy POD Agent | `~/.openclaw-factory/workspace-dept-etsy-pod` | Generates product designs, mockups, listings; interfaces with Etsy API via tools. |
| `dept-custom-crm` | Custom CRM Software Agent | `~/.openclaw-factory/workspace-dept-custom-crm` | Builds tailored CRM/dashboards for SMBs; code generation, deployment assistance. |
| `dept-gamedev` | Game Development Agent | `~/.openclaw-factory/workspace-dept-gamedev` | Creates game concepts, assets, prototypes; interfaces with asset marketplace tools. |
| `dept-fiverr-auto` | Fiverr Automation Agent | `~/.openclaw-factory/workspace-dept-fiverr-auto` | Automates service fulfillment on Fiverr; gig creation, order handling, upsells. |
| `dept-online-courses` | Online Courses Agent | `~/.openclaw-factory/workspace-dept-online-courses` | researches topics, outlines courses, generates slides/video scripts; uploads to platforms. |
| `svc-factory-knowledge` | Factory Knowledge Service | `~/.openclaw-factory/workspace-svc-factory-knowledge` | Encapsulates access to shared knowledge base (read-only sync from Polly vault); provides RAG. |
| `svc-factory-conductor` | Factory Conductor Service | `~/.openclaw-factory/workspace-svc-factory-conductor` | Runs Syntaxis Conductor domains for factory-specific orchestration (e.g., product launch workflow). |

### Delegation Graph (text)
```
factory-orchestrator
├── dept-etsy-pod
│   └── svc-factory-knowledge (for design inspiration, market trends)
├── dept-custom-crm
│   ├── svc-factory-knowledge (for industry templates)
│   └── svc-factory-conductor (for CRM dev workflow)
├── dept-gamedev
│   ├── svc-factory-knowledge (for game lore, art references)
│   └── svc-factory-conductor (for asset pipeline)
├── dept-fiverr-auto
│   ├── svc-factory-knowledge (for service templates)
│   └── svc-factory-conductor (for gig automation)
└── dept-online-courses
    ├── svc-factory-knowledge (for course research)
    └── svc-factory-conductor (for course production pipeline)
```
*Orchestrator may also delegate to knowledge/conductor directly for cross-cutting tasks.*

### Workboard Structure
- Use the Workboard plugin (already present) within the factory profile.
- **One board per department** (`etsy-pod`, `custom-crm`, `gamedev`, `fiverr-auto`, `online-courses`), each of kind `tasks` (standard cards with status, parents, claims, etc.).
- Additionally, a `factory-orchestrator` board of kind `sessions` to track high-level initiatives and their decomposition into department tasks.
- Boards are isolated to the factory profile; no cross-talk with Polly’s boards.

### Cron Schedule & Ownership
To avoid colliding with Polly’s ~20 cron jobs, we spread factory cron jobs across off-peak hours and assign each to a dedicated agent (preferably the orchestrator or a department agent with `heartbeat: 0m` but we can use explicit cron via the agent’s `cron` tool if permitted; note many agents have cron denied—we’ll use agents where cron is allowed or create lightweight wrapper agents).  
Proposed schedules (cron expressions, assuming UTC; adjust to Brett’s timezone as needed):
- `factory-orchestrator`: `0 */3 * * *` (every 3 hours) – heartbeat-style check for new tasks.
- `dept-etsy-pod`: `30 2 * * *` (02:30 AM) – batch process new design requests.
- `dept-custom-crm`: `0 4 * * *` (04:00 AM) – overnight CRM build jobs.
- `dept-gamedev`: `0 1 * * *` (01:00 AM) – asset generation batch.
- `dept-fiverr-auto`: `30 3 * * *` (03:30 AM) – Fiverr order processing.
- `dept-online-courses`: `0 5 * * *` (05:00 AM) – course material generation.
- `svc-factory-knowledge`: `0 0 * * *` (daily at midnight) – incremental sync from Polly vault (read-only).
- `svc-factory-conductor`: `0 */6 * * *` (every 6 hours) – run maintenance workflows.

All cron jobs are owned by the respective agent (via that agent’s `heartbeat` configured to the cron expression, or via a dedicated cron agent if needed). This spreads load and avoids peak times.

### Factory State Isolation
- State lives under `~/.openclaw-factory/` (separate profile). 
- Each agent’s persistent state (e.g., `.context/STATE.md`) resides in its own workspace under `~/.openclaw-factory/workspace-<id>/`. 
- Workboard data is SQLite files in `~/.openclaw-factory/workspace-<id>/.openclaw/plugins/workboard/` (plugin-scoped). 
- No sharing of `.context/STATE.md` with Polly; factory agents cannot accidentally write to Polly’s workspace because the factory profile’s root is different and workspacePolicy would block `../` escapes if attempted (but we rely on profile separation as primary guard).

## 4. Contention Budget
Given 64 GB RAM and the 32B model (`qwen2.5-coder:32b`) already resident (~26.5 GB), we must prevent the factory from evicting it or causing memory pressure.

### Model Assignments
We prioritize cloud models for factory work to conserve local RAM. Use these aliases from `openclaw.json`:
- **Orchestrator & Knowledge/Conductor services**: `ollamapro/nemotron-3-super` (31B, but loaded via Ollama Pro; we’ll cap concurrent loads). 
- **Dept agents**: primarily use cloud models to avoid local RAM usage:
  - `dept-etsy-pod`: `ollamapro/kimi-k2.7-code` (strong for code/markdown) *or* `openrouter/deepseek/deepseek-chat-v3-0324` (cloud) for API-heavy tasks.
  - `dept-custom-crm`: `ollamapro/glm-5.2` (large context for code) *or* `google/gemini-2.5-flash` (free tier).
  - `dept-gamedev`: `ollapro/minimax-m3.1-flash` (fast, multimodal for assets) *or* `openrouter/deepseek/deepseek-chat-v3-0324`.
  - `dept-fiverr-auto`: `ollamapro/nemotron-3-super` (balanced) *or* `openrouter/deepseek/deepseek-chat-v3-0324`.
  - `dept-online-courses`: `ollamapro/gemma4:31b` (good for long-form) *or* `google/gemini-2.5-flash`.
- **Fallback local**: If cloud quotas exhausted, agents may fall back to `ollama-7b/qwen2.5:7b` (4.7GB) for light tasks, **never** the 32B or 72B locally.

### Hard Concurrency Cap
- **Maximum concurrent local model loads**: **1** (only the orchestrator/knowledge/conductor may load a 31B model locally, and only if cloud fails). 
- **Enforcement**: Via `agents.defaults.modelPolicy.allow` we already restrict; we will add a factory-specific rule in the profile’s `openclaw.json` to **deny** loading `ollama-32b/qwen2.5-coder:32b` and `ollama-72b/qwen2.5:72b` entirely (force cloud or 7B). 
- **Result**: At any time, at most one 31B model (≈20-25GB resident) plus possibly a 7B model (≈4.7GB) could be loaded, staying well under 64GB (leaving >30GB free for system/Ollama overhead). 
- **Note**: The existing Polly 32B model remains loaded; if factory needs to load a 31B model, Ollama will swap parts, but we cap frequency to avoid thrashing.

### Cloud Provider Budgets & Ceilings
Factory uses the same Polly-Router mechanism but in its isolated profile, thus **independent budgets**. We allocate conservative daily ceilings that leave ample headroom for Polly (which currently has limits: groq 100, cerebras 500, etc.—these are per‑profile). 
- **Allowed providers**: `openrouter` (primary), `google` (free tier), `groq` (low cost), `cerebras` (if enabled). 
- **Daily ceiling per provider** (chosen to be << Polly’s typical limits): 
  - `openrouter`: 50 requests/day (vs Polly’s 200) 
  - `google`: 200 requests/day (vs Polly’s 1500) 
  - `groq`: 20 requests/day (vs Polly’s 100) 
  - `cerebras`: 50 requests/day (vs Polly’s 500) 
  - `mistral`: 20 requests/day (vs Polly’s 500) 
- **Total estimated factory cloud load**: <350 requests/day, well within caps and leaving Polly’s budgets largely untouched.

### Yield Policy
Factory agents **must yield** local model slots when:
- A user initiates a direct session with Polly’s main agent (detected via increased main-agent heartbeat or orchestrator noticing Polly’s agent status change via Mission Control API). 
- Ollama reports high memory pressure (we can monitor via shell script polling `/proc/meminfo` if needed, but simpler: rely on the concurrency cap and cloud preference to avoid local loads unless absolutely necessary). 
In practice, by preferring cloud models and capping concurrent local loads to 1 (with fallback to 7B), we ensure factory never attempts to load a 32B/72B model locally, thus protecting Polly’s resident model.

## 5. Reuse Map
| Existing Asset | Reuse Approach | Integration Point / File/Touchpoint |
|----------------|----------------|-------------------------------------|
| **Polly Mission Control** | Factory runs its own Mission Control instance on its gateway port (e.g., 18790). No modification to existing Mission Control. Factory MC reads from factory’s own Cloudflare Worker (see below). | Factory profile: deploy Next.js app under `~/.openclaw-factory/workspace-factory-mc/` (or reuse existing polly-mission-control code via symlink, but safer to copy). |
| **Syntaxis Conductor** | Reused wholesale; factory agents invoke the same conductor binary (`~/.openclay/workspace/projects/syntaxis/conductor/conductor.py`) but with factory-specific domain manifests stored under `~/.openclaw-factory/workspace-svc-factory-conductor/domains/`. | Agents call `python3 /Users/brettgershon/.openclaw/workspace/projects/syntaxis/conductor/conductor.py --domain <name> --workspace /Users/brettgershon/.openclaw-factory/workspace-svc-factory-conductor` (absolute path to avoid cross-profile confusion). |
| **Workboard** | Reused via plugin; factory profile maintains its own Workboard SQLite databases (isolated). No code changes. | Agents use standard workboard plugin commands (e.g., `/workboard create`, `/workboard move`) targeting factory boards. |
| **Polly-Router** | **Not reused**; factory gets its own isolated Polly-Router instance (separate config, independent budgets). This is a feature of option C. | Factory profile’s `openclaw.json` defines its own `providers.polly-router` with independent `dailyRequestLimit` values (see §4). |
| **The-knowledge-skill** | Reused indirectly: factory’s `svc-factory-knowledge` agent mirrors the knowledge skill but points to a factory-specific vector store (or simply replays the skill against a factory workspace copy of knowledge). To avoid building a new RAG pipeline, we can **mount Polly’s vault as read-only** and use the existing knowledge skill against it (read-only). | Knowledge skill config: set `workspace` to read-only symlink or mount of `~/.openclaw/workspace/vault` (or copy). The skill itself is unchanged; we just point it at a ro source. |

### Mission Control View Assessment
Adding a “Factory” view to the existing Mission Control would require:
- A new worker handler in `polly-api-worker` (e.g., `/api/factory/agents`). 
- A new widget in Mission Control frontend. 
Because we are avoiding modifications to the existing setup, we **do not pursue this**. Instead, factory operators use the factory’s own Mission Control on its gateway port. This is low-risk and maintains zero impact.

## 6. Risk Register
| Risk | Likelihood | Impact | Mitigation | Detection Signal |
|------|------------|--------|------------|------------------|
| Local RAM eviction of existing 32B model (Ollama LRU swap thrashing) | Medium | High (Polly becomes unresponsive/slow) | - Hard concurrency cap: max 1 local 31B load.<br>- Prefer cloud models; deny 32B/72B locally in factory profile.<br>- Monitor Ollama RAM via simple script; alert if resident set >40GB. | Increased response latency in Polly agents; orchestrator noticing slow delegations. |
| Cloud rate-limit exhaustion starving existing agents | Low | Medium (Polly hits limits, fails openrouter/groq calls) | - Factory uses separate Polly-Router profile with independent budgets.<br>- Set factory daily ceilings << Polly’s limits (see §4). | Polly-Router logs show 429 errors; orchestrator sees increased fallback failures. |
| Credential leakage between business venture and personal systems | Low | High (exposure of NAS password, CF tokens, etc.) | - Factory profile has its own agentDir/secrets.<br>- No shared filesystem mounts; if read-only vault mount used, ensure it does not contain secret files.<br>- Tools policy denies `group:nodes` and `email__*` to reduce exfiltration risk. | Secrets appear in factory logs or workspace (audit via `find` for known secret patterns). |
| Cron overload (too many jobs causing delays or missed runs) | Low | Medium (important maintenance jobs delayed) | - Spread factory cron jobs across off-peak hours (see §3).<br>- Total factory cron count: ~8 (vs Polly’s ~20).<br>- Monitor via `cron` agent heartbeat or orchestrator checking cron queue size. | Logs show cron jobs backing up; ops-coordinator alerts. |
| Business agent making destructive changes to existing workspaces | Low | High (corruption of Polly data, config, or mission control) | - Primary guard: **profile separation** (factory writes only to `~/.openclaw-factory/`).<br>- Secondary: workspacePolicy in factory profile disallows writes outside its root (if attempted via absolute path).<br>- Tertiary: deny `cron`, `group:nodes`, `message` tools in factory agent tools to limit harmful sidechannels. | Audit logs show writes to `~/.openclaw/...` paths outside factory profile; integrity check scripts fail. |

## 7. Build Sequence
### Phase 0 — Zero‑Risk Spike (Isolation Proof)
- **Artifacts created**: 
  - `~/.openclaw-factory/` directory skeleton (empty). 
  - `~/.openclaw-factory/openclaw.json` (minimal config deriving from defaults but with overridden workspace, agentDir, and modelPolicy denying large local models). 
  - `~/.openclaw-factory/workspace-factory-orchestrator/` (dummy workspace). 
  - Run `openclaw agents list --profile factory` to confirm new agent can be added. 
  - Execute a trivial orchestrator agent query (e.g., `/agents`) and verify it cannot read/write outside factory workspace (test by attempting to read `~/.openclaw/workspace/STATE.md` — should fail or return not found). 
- **Exit criteria**: 
  - Factory agent starts successfully. 
  - No ability to access Polly’s workspace (isolation confirmed). 
  - No impact on Polly’s ongoing operation (heartbeats continue, MC updates). 
- **Effort**: 2 hours (mostly reading docs and running commands).

### Phase 1 — Core Orchestrator + Knowledge Service
- **Artifacts**: 
  - Add `factory-orchestrator` agent (tools: full, but deny risky groups). 
  - Add `svc-factory-knowledge` agent (configure knowledge skill to point at read-only symlink of `~/.openclaw/workspace/vault`). 
  - Deploy factory Mission Control (copy of polly-mission-control, pointed to factory’s Cloudflare Worker stub). 
  - Implement simple Cloudflare Worker under `~/.openclaw-factory/workspace-factory-api-worker/` with handlers returning mock data (later to be replaced by real integrations). 
- **Exit criteria**: 
  - Orchestrator can delegate to knowledge agent and receive responses. 
  - Factory Mission Control loads and shows orchestrator status. 
  - No cross‑writes to Polly workspace detected. 
- **Effort**: 6 hours.

### Phase 2 — Department Agents + Conductor + Workboard
- **Artifacts**: 
  - Add five department agents (each with tool profile tuned to their需求; e.g., etsy-pod allows `browser` for market research? Actually we may deny browser and rely on knowledge/conductor; decide per dept). 
  - Add `svc-factory-conductor` agent (loads factory-specific domains). 
  - Initialize Workboard for each department and orchestrator. 
  - Define Syntaxis domain manifests for common workflows (e.g., “product launch”, “CRM sprint”). 
- **Exit criteria**: 
  - Each department agent can accept a task, delegate to orchestrator/knowledge/conductor, and produce artifacts in its workspace. 
  - Workboard cards move naturally. 
  - Factory MC displays department status. 
- **Effort**: 12 hours.

### Phase 3 — Integrations & Polish
- **Artifacts**: 
  - Replace mock Cloudflare Worker handlers with real API integrations (Etsy, Fiverr, CRM SaaS APIs, course platforms). 
  - Set up production cron schedules (see §3). 
  - Tune model aliases and concurrency caps based on observed load. 
  - Document runbooks for factory ops (in `~/.openclaw-factory/system/`). 
- **Exit criteria**: 
  - Factory handles end‑to‑end revenue tasks (e.g., generate Etsy listing → post to Etsy API). 
  - System remains stable under load (Ollama RAM stable, Polly unaffected). 
  - Brett validates zero impact on his existing OpenClaw usage. 
- **Effort**: 16 hours (variable based on integration complexity).

## 8. Open Decisions
These are Brett’s to make; we recommend defaults but leave the choice to him.

| Decision | Recommendation | Default |
|----------|----------------|---------|
| **Which cloud providers should the factory prioritize?** (cost, speed, reliability) | Prefer `openrouter` (model variety) and `google` (free tier) for most tasks; reserve `groq`/`cerebras` for low‑latency needs. | `openrouter` as primary, `google` as secondary. |
| **Should department agents be allowed to use the `browser` tool for market research?** | No—introduces variability and security risk; use the knowledge agent and curated feeds instead. | Deny `browser` in all factory agent tools profiles. |
| **What is the desired update cadence for the factory OpenClaw profile?** | Mirror Polly’s update schedule (track `openclaw update` releases) but test in factory first. | Manual monthly update; automate via cron after confidence. |
| **Should the factory Mission Control be publicly accessible (beyond localhost)?** | No—keep it loopback or tailnet only; expose via tailnet if remote access needed. | Bind to loopback only (`gateway.bind: loopback`). |
| **How should secrets (API keys for Etsy, Fiverr, etc.) be stored?** | Use OpenClaw’s secret references (`${SECRET_NAME}`) pointing to entries in the factory profile’s secret store; never commit raw keys. | Use SecretRefs with descriptions; rotate quarterly. |

## 9. Assumptions
- [ASSUMPTION] The NAS at 192.168.1.199 is reachable and可信 for potential SSH sandbox use (though we did not select that option). 
- [ASSUMPTION] Ollama’s LRU cache behavior is predictable enough that a hard concurrency cap of 1 large model prevents thrashing; we rely on empirical observation. 
- [ASSUMPTION] The factory’s revenue departments will not require sustained heavy local 32B/72B model use; cloud models suffice for their tasks (text/code generation, light reasoning). 
- [ASSUMPTION] Brett will enforce the workspacePolicy in the factory profile to prevent accidental writes outside its root (though profile separation is the primary guard). 
- [ASSUMPTION] The existing Polly-Router’s dailyRequestLimit budgets are per‑profile; isolating the profile gives the factory independent limits (verified via config inspection). 
- [ASSUMPTION] Syntaxis Conductor and Workboard plugins function identically when pointed at a factory workspace (no hidden dependencies on Polly state). 
- [ASSUMPTION] The factory’s operator attention overhead is acceptable given the separation of UIs (two Mission Control instances). 