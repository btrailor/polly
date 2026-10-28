---

title: "Polly-OpenClaw Integration Guide — Provider Strategy, Routing, and Knowledge Architecture"
domain: sigils
stage: agent
tags: [polly, openclaw, routing, provider-strategy, ollama, groq, qmd, vault, architecture]
agent_tasks: [provider-setup, router-configuration, vault-access, knowledge-retrieval]
aliases: ["Polly OpenClaw Guide", "Setup Routing Knowledge Architecture"]
last_verified: 2026-09-02

---

# Polly-OpenClaw Integration Guide — Provider Strategy, Routing, and Knowledge Architecture

*Consolidated reference for provider tiering, routing architecture, knowledge retrieval, and vault sync between Polly and OpenClaw.*

## When to Use

- Setting up or reconfiguring model providers in OpenClaw
- Understanding the routing architecture (complexity-based vs RAG-confidence-based)
- Configuring vault access and sync between NAS, Mac Studio, and remote devices
- Wiring knowledge retrieval (Knowledge Skill, formerly QMD) into agent tool vocabulary
- Planning PageIndex for ebook RAG alongside vault search

## Provider Strategy

### Tiered Provider Stack

The routing problem is preserving scarce frontier-model quota by absorbing most traffic through free/local tiers.

| Tier | Provider | Purpose | Notes |
|------|----------|---------|-------|
| Tier 0 | Ollama (local) | Always-on, no limits | Mac Studio M4 Max 64GB runs 32b/72b |
| Tier 1 | Groq | Primary LIGHT/MEDIUM | LPU inference, <2s for 70B, ~100 req/day free |
| Tier 2 | Google AI Studio | Long context / fallback | 1500 req/day, 1M token context on Gemini Flash |
| Tier 3 | Cerebras | Groq backup | Similar LPU hardware |
| Tier 4 | OpenRouter | Exotic models + fallback | GLM, MiniMax, Qwen3 — use `:free` suffix |
| Tier 5 | GitHub Copilot | Last resort | Reserve for complex multi-file reasoning |

### Key Provider Notes

- Groq fixes latency problems — `llama-3.3-70b-versatile` under 2s response
- OpenRouter is the only practical path to GLM/MiniMax (Chinese phone verification required for direct access)
- BYOK worth doing for Anthropic and Mistral direct keys — routes through your own quota
- Kilo Code Gateway is not worth it — another middleman over OpenRouter with no benefit

## Routing Architecture

### Complexity-Based Router (Stopgap)

The polly-router (replacing iblai-router) runs on port 4200, registered as `polly-router/auto`. It scores requests across ~14 weighted dimensions (token count, code presence, agentic markers, reasoning depth) and routes to LIGHT/MEDIUM/HEAVY tiers.

### RAG-Confidence Routing (Target Architecture)

The correct architecture routes on vault knowledge confidence, not just complexity:

| Confidence | Tier | Meaning | Action |
|------------|------|---------|--------|
| ≥ 0.75 | DIRECT | Vault has a strong answer | Local model + inject top 2-3 chunks |
| 0.45–0.74 | ADJACENT | Vault has related knowledge | Free tier + inject top chunk |
| < 0.45 | ABSENT | No vault knowledge | Route by complexity to frontier |

This requires an OpenClaw plugin or skill that intercepts at the agent dispatch layer, not an API proxy. The system gets more autonomous as the vault grows — every frontier response worth keeping gets ingested back, and the next similar query hits locally.

### Boundary Redesign (In Progress)

Phase 5 `stripForLocal()` is broken by design — it extracts SOUL/IDENTITY into dead variables and sends generic prompts to local models. The redesign moves per-agent prompt/tool/context scoping into OpenClaw `agents.list[]` config, deleting `stripForLocal()` entirely.

## Knowledge Retrieval

### Knowledge Skill (Canonical)

The Polly Knowledge Skill (`knowledge` tool) is the canonical retrieval layer, superseding QMD. It provides semantic retrieval over the vault with confidence tiers (DIRECT/ADJACENT/ABSENT).

- Primary vault: `/Volumes/polly-workspace/vault`
- Wiki bridge: `~/.openclaw/wiki/main`
- HTTP API: `http://127.0.0.1:4201/search`

### QMD (Retired 2026-07-04)

QMD was a local hybrid search engine (BM25 + vector + LLM reranking) running on Ollama. It served as the original vault probe for routing but has been superseded by the Knowledge Skill indexer. The retired QMD MCP process is documented for reference only.

### PageIndex for Ebooks

PageIndex uses vectorless, reasoning-based RAG — it builds a hierarchical tree index from long documents and uses LLM reasoning to navigate that tree rather than cosine similarity on embeddings. This is better than chunk-based approaches for long structured documents (books, papers, manuals).

| Tool | Use for | Why |
|------|---------|-----|
| Knowledge Skill | Obsidian vault (short markdown files) | Fast, hybrid search, built for interconnected notes |
| PageIndex | Ebook library (Kavita EPUBs) | Tree structure better for long books, no chunking artifacts |

## Vault Access and Sync

### Current Configuration

- Vault lives on UGREEN NAS at `/Volumes/polly-workspace/vault` (SMB mount)
- Accessible on home network only
- Mac Studio is permanently co-located with NAS — direct SMB, zero latency

### Syncthing → iCloud Bridge

The self-hosted sync path keeps NAS as canonical while using Apple infrastructure for replication:

1. NAS vault stays canonical
2. Mac Studio runs Syncthing in Docker, mirrors NAS → iCloud Drive folder
3. iCloud replicates to MacBook and iPhone automatically
4. iOS Obsidian opens the iCloud vault natively
5. Syncthing folder type "Send Only" on NAS side reduces conflict risk

### Cloudflare Tunnel

Exposes OpenClaw gateway and knowledge retrieval service for remote access. Already working for the gateway via `claw.clarencebojangles.dev`.

## Mac Studio Transition Economics

The Mac Studio M4 Max 64GB changes routing economics fundamentally:

| Workload | M1 (old) | Mac Studio (current) |
|----------|----------|---------------------|
| LIGHT | Groq (cloud) | Ollama llama3.2:3b (local, instant) |
| MEDIUM | Groq (cloud) | Ollama qwen2.5-coder:32b (local, fast) |
| HEAVY | Copilot (scarce) | Ollama qwen2.5-coder:72b via MLX (local) |
| Overflow | — | Groq → Gemini → OpenRouter → Copilot |

At 64GB RAM, the 72B model runs comfortably. For code tasks, Qwen2.5-Coder 72B rivals Claude Sonnet. Copilot usage drops to edge cases.

## Constraints

- QMD/vault search only works when NAS is mounted (home network) — portable index snapshot needed for travel
- `stripForLocal()` boundary redesign is incomplete — per-agent prompt scoping still broken for local models
- RAG-confidence routing requires a pre-dispatch hook in OpenClaw that may not exist yet
- PageIndex reasoning requires LLM calls per retrieval — impractical on M1, practical on Mac Studio with local 32B
- OpenRouter free models require `:free` suffix — omitting it routes to paid variants silently
- Groq free tier has ~100 req/day limit — Cerebras backup needed when exhausted

## Known Failure Modes

**"Assistant turn failed before producing content"** → Router sent Anthropic-formatted payloads to an OpenAI-compatible endpoint (Ollama). The protocol mismatch is silent at the router level. Fix: use provider-specific transport functions or route local models directly in OpenClaw config.

**Orchestrator detection false positives** → Router's >20 tools heuristic incorrectly blocks some agents from local routing, forcing them to cloud. Fix: redesign moves tool scoping into agent config, not router-level stripping.

**Context shim deleting agent identity** → `stripForLocal()` extracts SOUL/IDENTITY into dead variables, sends generic prompt to local models. Fix: delete `stripForLocal()`, move per-agent context scoping into `agents.list[]` config.

**QMD cold-start timeout** → Worker not warmed on startup, 15s race on first request. Fix: worker warms on startup (already addressed).

**NVM path drift** → Different services picking up different Node versions. Fix: Homebrew Node migration, plist pinning to `/opt/homebrew/bin/node`.

## Related

- [[polly-memory-architecture]]
- [[polly-router-protocol-bridge]]
- [[polly-router-coach-failure-fix]]
- [[openclaw-routing-source-of-truth]]
- [[mission-control-dashboard]]