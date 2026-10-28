# MEMORY.md — Durable Facts and Decisions

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->

## Durable Project Facts

### Syntaxis Conductor (2026-09-14)
- **What**: Domain-agnostic orchestration wrapper for small local models. The model picks from a constrained action menu; the conductor executes, validates via deterministic decision gates, maintains a machine-generated state map, and re-presents the next action menu.
- **Where**: `~/.openclaw/workspace/projects/syntaxis/conductor/` — core `conductor.py` (~700 lines Python), domain packs under `domains/`.
- **SPEC**: Syntaxis SPEC bumped to 3.0.0-draft; Conductor is §9 with 13 subsections. Tool suite now 7 tools (was 6).
- **Loom domain pack**: 5 actions (review_state, generate_scene, validate_arc, search_corpus, list_projects), state-map generator, 3 gates (scene_file_exists, frontmatter_valid, word_count_gt_500).
- **Live-tested**: qwen2.5-coder:32b via Ollama successfully orchestrated scene generation → arc validation → done in 3 steps. Scene written to vault (741 words, all gates passed).
- **Key design decisions**: (1) Constrained action space — model can only pick from declared actions, no free-form tool calls. (2) Machine-generated state — state map produced by scanning project directory, not from model memory. (3) Token-free scaffolding — gates are shell scripts, not LLM calls. (4) Gate context passed via temp files (not env vars) due to macOS subprocess env corruption with large JSON values.
- **Loom config fix**: `generation_url` repointed from Polly-Router (was routing to Gemini Flash, truncating output) to Ollama direct (`localhost:11434/v1/chat/completions`) with model `qwen2.5-coder:32b`.
- **Next steps**: Build Norns domain pack to prove extensibility. Add `revise_scene` action to Loom manifest. Test multi-step goals.

## Promotion Candidates

From 2026-09-01 nightly learning sweep (window: 2026-08-29T03:00 → 2026-09-01T11:02):

- [ERROR] `exec` generic command failure (`Command exited with code 1`) — recurring 11× across 3 sessions.
  - Review for promotion to AGENTS.md / TOOLS.md as a preflight rule: verify path/tool existence before executing external commands.
- [ERROR] `process` poll returned `(no output recorded)` — recurring 4× across 3 sessions.
  - Review for promotion to TOOLS.md process discipline: confirm background process produced output before polling; handle silent sessions explicitly.
- [ERROR] SQLite `database is locked` (5× in one session against `~/.hermes/kanban.db`).
  - Review for promotion to relevant agent PROCEDURES.md: serialize DB access, use read-only connections for reads, queue writes, or add retry/backoff.

## Decisions

<!-- observed: 2026-10-27 | status: active -->
- **AI Factory runs as a separate OpenClaw profile**, not as sibling agents in the main profile. `~/.openclaw-factory/` (supervised LaunchAgent `ai.openclaw.factory`, port 18899). Reason: Brett's hard constraint is that the business venture must not impact the existing Polly setup. Verified: the factory profile's `tools.fs.workspaceOnly` blocks all reads/writes outside its own workspace. Full reasoning in `workspace/projects/factory/DECISION.md`; spec, audit, and Phase 0 results in `workspace/projects/factory/specs/`.

<!-- observed: 2026-10-27 | status: active -->
- **Factory's v1 department: Fiverr** (3–5 gigs, AI-assisted + human-reviewed, output customized per order). Etsy deferred — its Oct 22 2026 rules ban bot-generated listings, so Etsy is only viable human-in-the-loop. Game dev confirmed weak (median Q1-2026 Steam release earned ~$250, n=7,478). Still awaiting Brett's confirmation.

<!-- observed: 2026-10-27 | status: active -->
- **Keep `exec` off for the factory in v1.** `tools.fs.workspaceOnly` bounds the file tools but NOT `exec` — the gateway spawns absolute `/bin/sh -c` on macOS, so a shell can write anywhere on the host. The factory is safe today only because its exec allowlist is empty. The v1 Fiverr loop (agent drafts → Brett posts → agent handles replies) needs no shell. Validated macOS seatbelt profile + 19-case harness live at `~/.openclaw-factory/etc/` for when exec is eventually needed.

## Facts

<!-- observed: 2026-10-27 | status: active -->
- `web_search` was broken system-wide (HTTP 404 on every query) until fixed 2026-10-27. Root cause: the Google plugin's `webSearch` block had no `model` key, so it defaulted to `gemini-3.6-flash` — a model that does not exist in the Google API — then fell back to the OpenAI-compat baseUrl, which does not implement the `:generateContent` + `google_search` grounding endpoint. Fix: set `model: gemini-2.5-flash`, `baseUrl: https://generativelanguage.googleapis.com/v1beta`, and `tools.web.search.provider: gemini`. **Do not use the `openclaw` tool's `config_set` for this** — it replaces the whole object and drops the `apiKey` secretRef. Saved as skill `web-search-provider-404-fix`.

<!-- observed: 2026-10-27 | status: active -->
- A new OpenClaw profile starts **bare**: no `models.providers`, no `secrets.providers`, no provider plugin entries, no `env`. It fails `Unknown model:` / `Secret provider "google" is not configured` and never binds its port. It also **auto-registers cron jobs** (`heartbeat:main`, memory-core dreaming) that run against the *same* API keys as the main profile — a silent quota leak. Fix both: copy providers/secrets/plugin-entries/env from the main profile, then set `heartbeat.every: "0m"` and `plugins.entries.memory-core.config.dreaming.enabled: false`. Saved as skill `openclaw-new-profile-setup`.

<!-- observed: 2026-10-27 | status: active -->
- macOS gateway spawns the shell as absolute `/bin/sh -c` (`dist/bash-tools-*.mjs`), not a login shell — so PATH wrappers and shell rc files cannot intercept exec. `gateway install` sizes the V8 heap at 50% of physical RAM (64 GB → 16 GiB) with no `--heap` flag; lower it by editing the generated LaunchAgent argv.

<!-- observed: 2026-10-27 | status: active -->
- **Plugin tools run in the gateway that serves the current session.** The `workboard_*` tools in a `main` session act on the **main** profile's store even when the work is for another profile — the factory boards were created in `~/.openclaw/plugins/workboard/workboard.sqlite` and had to be moved to `~/.openclaw-factory/plugins/workboard/workboard.sqlite`. To drive another profile's plugin state, set `OPENCLAW_GATEWAY_PORT` and `OPENCLAW_GATEWAY_TOKEN` to that profile's gateway and use `openclaw --profile <name> <cmd>`; otherwise the CLI hits the main gateway (failing with "gateway token mismatch", or worse, succeeding against the wrong store). Per-profile plugin stores (workboard, memory-core, memory-wiki) are keyed off `resolveStateDir()`, so they ARE isolated — the problem is only which gateway handled the call.

<!-- observed: 2026-10-27 | status: active -->
- **The `factory` profile's `web_search` uses hosted Ollama Web Search** (`tools.web.search.provider: "ollama"`, `plugins.entries.ollama.config.webSearch.baseUrl: "https://ollama.com"`) so business research never touches Polly's shared Google key. Two non-obvious requirements: the plugin reads **`models.providers.ollama.apiKey`** (the `ollamapro` provider id is not enough), and the key must use **`${OLLAMA_PRO_API_KEY}` interpolation** — a SecretRef object does not resolve for this provider. Local Ollama web search is unavailable on this host (server 0.20.5 has no `/api/web_search`; client is 0.40.8). Key-free fallback: `@openclaw/duckduckgo-plugin`.

<!-- observed: 2026-10-27 | status: active -->
- Personal skills at `~/.agents/skills` are visible only to agents using the **default** state dir (`docs/tools/skills.md:43,130` — "Personal-agent | `~/.agents/skills` | Agents using the default state"). A non-default profile sees only bundled skills plus `<state-dir>/skills`. The `factory` profile therefore cannot see the `knowledge` or `qmd` skills. **Do not fix this with `skills.load.extraDirs`**: the `knowledge` skill is only a thin client for `com.polly.knowledge-skill`, a launchd-managed local HTTP server on `127.0.0.1:4201` that indexes `/Volumes/polly-workspace/vault` (Brett's personal vault) with **no per-caller scoping** — a `vault` search returns personal notes by path. If a non-default profile needs retrieval, run a **separate instance** of the knowledge service on its own port over business content. Workshop skills (`<state-dir>/agents/<agentId>/agent/workshop-skills`) are per-agent and never shared across profiles.

<!-- observed: 2026-10-26 | status: active -->
- cloudflared security upgrade: Brett-Mac-Studio upgraded from 2026.5.2 to 2026.10.3 via Homebrew; tunnels `obsidian-livesync` and `polly-openclaw-gateway` restarted and healthy (QUIC, 4 connections each).

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->

- Indexed 72 technical + music-tech Loom ebooks as a Knowledge Skill collection. Collection name is `library_technical` (underscore required by API validation). Artifacts: `~/.openclaw/skills/knowledge/library_technical.db` (69 notes, 10,631 chunks) and `library_technical.faiss` (10,631 1024-dim `bge-large-en` vectors). Bridge script: `~/.openclaw/skills/knowledge/src/loom_bridge.py`. Report: `~/.openclaw/workspace/main/.context/phase2-3-progress.md`.

## Promoted From Short-Term Memory (2026-09-04)

<!-- openclaw-memory-promotion:memory:memory/2026-09-03.md:1:30 -->
- --- date: 2026-09-03 day_of_week: Thursday source: daily-log --- # 2026-09-03 — Daily Log ## Carried from 2026-09-02 - iOS app QR pairing via Cloudflare tunnel still blocked by TLS/cert trust error; two fixes pending (CF Access bypass for `/j/*` and `/__openclaw__/worker`, or service token in iOS app). - Vault architecture: 5 pending decisions (one/two vaults, session nodes for Pocket, `Work`/`Projects` fold, `Projects`/`20-Active` merge, Sigils/Grids boundary). - 5 Daily Five decisions still awaiting Brett: 0f8e, 8107, 85d3, 94e7, ac6c.... [score=0.839 signals=7 recalls=7 avg=0.677 source=memory/2026-09-03.md:1-30] <!-- trigger: day-of-week, daily-log, tls/cert --> <!-- importance: 8 -->

## Promoted From Short-Term Memory (2026-09-05)

<!-- openclaw-memory-promotion:memory:claim:08afd3551bc3 -->
- Open Items: [ ] iOS Cloudflare pairing TLS trust fix [score=0.852 signals=6 recalls=0 avg=0.620 source=memory/2026-09-02.md:21-21] <!-- trigger: open, items, ios --> <!-- importance: 9 -->
<!-- openclaw-memory-promotion:memory:claim:86e1ffc7f5ad -->
- Open Items: [ ] Vault architecture Phase 2 decisions [score=0.820 signals=6 recalls=0 avg=0.620 source=memory/2026-09-02.md:22-22] <!-- trigger: open, items, vault --> <!-- importance: 8 -->
<!-- openclaw-memory-promotion:memory:claim:a3201add2188 -->
- Open Items: [ ] Retire or repoint overnight-polly-architecture check-in cron [score=0.820 signals=6 recalls=0 avg=0.620 source=memory/2026-09-02.md:25-25] <!-- trigger: overnight-polly-architecture, check-in, open --> <!-- importance: 8 -->

## Promoted From Short-Term Memory (2026-09-06)

<!-- openclaw-memory-promotion:memory:claim:453835a454a0 -->
- Open Items: [x] Sefirot pilot decision — RESOLVED 2026-09-11: superseded by Loom Tarot Daily Draw (Scoping Decision #7). Workboard card f65c closed. [score=0.837 signals=9 recalls=0 avg=0.620 source=memory/2026-09-02.md:24-24] <!-- trigger: open, items, sefirot --> <!-- importance: 8 -->
<!-- openclaw-memory-promotion:memory:claim:c21dd98e4e7f -->
- Open Items: [ ] Daily Five responses [score=0.827 signals=9 recalls=0 avg=0.620 source=memory/2026-09-02.md:23-23] <!-- trigger: open, items, five --> <!-- importance: 8 -->

## Promoted From Short-Term Memory (2026-09-08)

<!-- openclaw-memory-promotion:memory:claim:da12427c8d1e -->
- Open Items: [ ] Confirm Telegram topic for Daily Wiki Lint delivery [score=0.948 signals=12 recalls=0 avg=0.620 source=memory/2026-09-03.md:26-26] <!-- trigger: open, items, confirm --> <!-- importance: 9 -->
<!-- openclaw-memory-promotion:memory:claim:bf182753e318 -->
- This Morning: [08:00 EDT] Morning Dispatcher: pending. [score=0.896 signals=12 recalls=0 avg=0.620 source=memory/2026-09-03.md:18-18] <!-- trigger: morning, edt, dispatcher --> <!-- importance: 9 -->
<!-- openclaw-memory-promotion:memory:claim:b19abd64c5ac -->
- Today’s Template: [ ] [score=0.882 signals=14 recalls=0 avg=0.620 source=memory/2026-09-02.md:28-28] <!-- trigger: today’s, template --> <!-- importance: 9 -->

## Promoted From Short-Term Memory (2026-09-09)

<!-- openclaw-memory-promotion:memory:claim:105c247c501d -->
- Open Items: [ ] Set static IP on UGREEN NAS [score=0.920 signals=7 recalls=0 avg=0.620 source=memory/2026-09-07.md:31-31] <!-- trigger: open, items, set --> <!-- importance: 9 -->
<!-- openclaw-memory-promotion:memory:claim:613aae6640de -->
- Open Items: [ ] NAS Docker restoration guide completion [score=0.920 signals=7 recalls=0 avg=0.620 source=memory/2026-09-07.md:30-30] <!-- trigger: open, items, nas --> <!-- importance: 9 -->
<!-- openclaw-memory-promotion:memory:claim:189f66e9f035 -->
- This Morning: [06:00 EDT] Daily memory log creation. [score=0.896 signals=10 recalls=0 avg=0.620 source=memory/2026-09-04.md:18-18] <!-- trigger: morning, edt, log --> <!-- importance: 9 -->

## Promoted From Short-Term Memory (2026-09-10)

<!-- openclaw-memory-promotion:memory:claim:3d9e4fb11282 -->
- This Morning: [06:00 EDT] Daily Wiki Lint: pending. [score=0.935 signals=9 recalls=0 avg=0.620 source=memory/2026-09-04.md:19-19] <!-- trigger: morning, edt, wiki --> <!-- importance: 9 -->

## Promoted From Short-Term Memory (2026-09-12)

<!-- openclaw-memory-promotion:memory:memory/2026-09-11.md:16:36 -->
- NAS Docker restoration: UGREEN NASync DXP4800 back online at `smb://169.254.13.117`; Docker wiped but `/docker` config survived. Restoration guide in progress. ## This Morning - [06:00 EDT] Daily memory log creation. - [06:00 EDT] Daily Wiki Lint: 1,513 warnings, 0 errors, 0 contradictions, 0 provenance gaps, 1 open question. Vault structurally healthy. Report delivered to Telegram DM (msg 2722) because topic remains unconfirmed. - [07:02 EDT] Brett + Polly design session: Tarot Daily Draw mechanism for the Loom.... [score=0.756 signals=5 recalls=5 avg=0.669 source=memory/2026-09-11.md:16-36] <!-- trigger: router, 78-card, polly-router --> <!-- importance: 8 -->
## Consolidated Memory (2026-09-14)

<!-- openclaw-memory-promotion:memory:memory/2026-09-11.md:1:20 -->
- --- date: 2026-09-11 day_of_week: Friday source: daily-log --- # 2026-09-11 — Daily Log ## Carried from 2026-09-10 - iOS app QR pairing via Cloudflare tunnel still blocked by TLS/cert trust error; two fixes pending (CF Access bypass for `/j/*` and `/__openclaw__/worker`, or service token in iOS app). - Vault architecture: 5 pending decisions (one/two vaults, session nodes for Pocket, `Work`/`Projects` fold, `Projects`/`20-Active` merge, Sigils/Grids boundary). - 5 Daily Five decisions still awaiting Brett: 0f8e, 8107, 85d3, 94e7, ac6c. - Sefirot skill pilot (f65c) — RESOLVED 2026-09-11: superseded by Loom Tarot Daily Draw (Scoping D Source: memory/2026-09-11.md#L1-L20 <!-- trigger: day-of-week, daily-log, tls/cert --> <!-- importance: 8 -->

## Local Model Workflows — Chain + Epitome proposal (2026-10-25)

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->

- **Brett's ask**: add ideas for working local models à la Syntaxis — *script chaining* (model invoked only at genuine decision points) and *isolating necessary inference work / epitomizing everything outside it*.
- **Baseline measured live** (not estimated): loom conductor prompt/step = 9,376 ch — state map 3,779 (40%), action menu 2,886 (30%). Epitomization prototype (state deep-diff + action-result epitome) → 6,285 ch (**33%**). Chain economics on a 6-step loom run: orchestrator calls **6 → 2**, orchestrator tokens **~14,226 → ~835**.
- **Model census of all 16 live actions (path-aware, two axes):** **10 steps cost no generative model, 1 costs embedding only (`loom.search_corpus` → `nomic-embed-text` at query time — cheap inference, NOT model-free), 5 cost generative inference = 16 total.** A file-level grep over-counts `worldbuild.py`: it defines `generate_content()` at `worldbuild.py:616` but `--list-domains` returns at `:816-821`, before it is reachable at `:747`. **Correction:** an earlier draft of the spec wrote "11 script / 1 embed / 5 infer" = 17 against 16 actions; it double-counted the embed step. The chain axis (`kind`) is `script` for all 16 — what differs is the *cost* axis (whether the command reaches a model). `generate_scene` currently costs **two** model calls (one in-script, one to pick the next action).
- **D16 (NEW):** the generative model is chosen *inside* the script, so a chain **cannot tier it**. `scene-dispatcher.py:55-56` and `worldbuild.py:57-58` read `loom_config`; `revision-pipeline.py:42-43` hardcodes `qwen2.5-coder:32b`; only `idea-init.py:278` accepts `--model`. A per-step `tier` on a `script` step is decorative until those scripts gain an override (~4 small edits). A tier field that controls nothing is worse than none.
- **Six defects found and confirmed (all reproduced against the live tree):**
  - **D10** `{{param}}` substitution at `conductor.py:806-809` is unescaped — **proven exploitable** (`$(touch …)` executed by the shell; marker file created). The `story-idea` `mktemp`/`--idea-file` mitigation does NOT close it (substitution happens first). 4 live free-text params exposed. **Blocking for any chain work.**
  - **D11** `StateMap.compact()` truncates JSON at a raw char offset (`conductor.py:405-407`) → **invalid JSON** to the model. Breaks at **18 scenes**; live `quarry` has 15 (3 to spare). Separately, `truncate()` caps lists at 20 items (`conductor.py:399`) → silent omission.
  - **D12** the model **never sees action output** — `_format_history` (`conductor.py:1085-1089`) reduces stdout to a char count. The epitomization channel already exists; it carries a summary instead of content.
  - **D13** `SPEC.md:990` and `SPEC.md:1111` claim the conductor uses the context budget calculator — it does **not** (no import of `contextBudget.js`; budget is a hardcoded `max_chars=4000`).
  - **D14** no per-step model tiering (one global `--model` at `conductor.py:1400`); Polly-Router registers only 2 distinct local models of 6 installed.
  - **D15** the action menu is injected **twice** on a routed request (router 4,792 ch + conductor 2,886 ch for loom).
  - **D16** the generative model is chosen inside the script, so a chain's per-step `tier` cannot control it (3 of 4 generative scripts accept no override).
- **Proposal**: `Chain` (primary, declarative JSON DAG of steps typed `script|embed|infer|gate|branch`) + `Epitome` (satellite, model-ready artifact schema). Spec: `projects/syntaxis/specs/local-model-workflows.md` (720 lines, draft, **SPEC.md deliberately not edited**).
- **Preflight verdict**: adopt **Just** (CC0 recipe DAG), **llama.cpp GBNF** (already installed on :4211 — free structured output), Outlines/Guidance *mechanisms*, smolagents, SWE-agent ACI, GPTCache. Ignore LangGraph/Prefect/Windmill/Kestra/Dify/vLLM/SGLang (heavy, not offline-clean). **Nobody provides a lossless deterministic epitomizer or a first-class "no model needed" step kind** — that is the real gap.
- **Process note**: two delegated research runs failed to deliver (one timeout, one returned a prompt echo instead of executing). The preflight was completed directly from primary sources (GitHub API + fetched READMEs) and the spec was authored by main after auditing the partial draft, which cited line numbers that do not exist in the 1,506-line `conductor.py`. **Verify subagent file-writing on disk; do not trust a returned summary.** Both later failed runs returned their own draft as a raw `write` payload aimed at the deliverable paths — the second would have clobbered the spec. A detached guard (`/tmp/guard_daemon.py`) restores the verified files if a late write lands.

## Tool Format Recoveries

<!-- observed: 2026-09-25 | status: active -->

- For `apply_patch` in this environment, use hunk headers `*** Update File: {path}` (or Add/Delete) and prefix every changed line with `+` or `-`. Unified-diff `@@ -oldStart,oldCount +newStart,newCount @@` headers and `--- a/`/`+++ b/` headers are rejected.
- For `exec` preflight, invoke scripts directly as `node <file>.js` or `python <file>.py`. Shell chains with redirections such as `cd <dir> && node <file>.js > <out>` are classified as complex interpreter invocations and refused.
