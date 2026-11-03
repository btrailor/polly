# Polly / OpenClaw — Runtime State

Project: polly  
Updated: 2026-07-14 19:00 EDT  
Source of truth for the Workboard card `Polly / OpenClaw` (`ea34d598-3018-4f6e-959f-e6fb3fe2a86a`).  
Parent research card `Recursive Research Portfolio — Polly Architecture & Progressive Autonomy` is done.

---

## Active Implementation

### 2026-07-14 — Mode resolver wired into polly-router pipeline

**Status:** Implemented, tested, and verified end-to-end with live server.
**Changes:**
- `polly-router/src/router.ts`: `buildChain` accepts `forcedTarget?: RoutingTarget`; when forced to LOCAL/LOCAL+CTX, skips all cloud fallback entries, copilot, and openrouter last-resort.
- `polly-router/src/server.ts`: imports mode resolver, loads `modesConfig` at startup, parses `/mode` commands in `handleCompletions`, handles `/mode list` and `/mode reset`, resolves and applies mode before routing, passes `forcedTarget` to `buildChain`.
- `polly-router/tests/modes/integration.test.ts`: 20 new integration tests.
**Test result:** `npm test` → 19 suites passed, 185 tests passed.
**Live verification:** `/mode list` returns JSON mode list; `/mode lockdown` forces LOCAL with system suffix and no cloud fallback; `/mode ops` forces LOCAL; default mode leaves routing to normal matrix.

**Next concrete actions:**
1. Add `/mode` command handling to OpenClaw inbound surface (Telegram/webchat/cron) — gateway-level change.
2. R3-F.1 readiness checklist manual sign-off (requires Brett's judgment).
3. R5 Agentic Personas reliability/persistence research card is high-priority and ready.

---

### 2026-07-14 — R2 Dual Persona / Mode System Design closed

**Status:** Research/design card `8b23f93b-dd2c-4a03-adc6-41e567cceb98` marked `done`.
**Synthesis:** P0 implementation (`424d08cb-31a5-4a14-8ee3-811eaa4bb57b`) already realized the design. Six runtime modes defined (`default`, `fast`, `precise`, `creative`, `ops`, `lockdown`), resolver/apply modules tested (`165/165` passing).

**Remaining wiring work (now under P1 Polly-Router):**
- ~~Wire `resolveMode` + `applyModeToRequest` into `polly-router/src/server.ts` `handleCompletions`.~~ ✅ Done.
- ~~Add `/mode` list/reset command handling.~~ ✅ Done.
- ~~Pass lockdown/local-first routing hints into `buildChain` so the frontier gate respects them.~~ ✅ Done.
- ~~Add integration tests.~~ ✅ Done.

---

### 2026-07-13 — P0 Dual Persona / Mode System

**Status:** Implemented and tested.
**Artifacts:**
- `~/.openclaw/modes.json` — six defined modes: default, fast, precise, creative, ops, lockdown.
- `~/.openclaw/workspace/.openclaw/mode-resolver/` — source of truth for resolver modules.
- `polly-router/src/modes/` — resolver integrated into polly-router.
- `polly-router/tests/modes/` — 32 tests covering schema, loader, parser, classifier, resolver, apply.

**Test result:** `npm test` → 18 suites passed, 165 tests passed.

**Design notes:**
- Modes are preference-with-warning; `lockdown` is absolute.
- Resolution order: `/mode` command → metadata → `OPENCLAW_MODE` env → config default.
- Overrides: model primary/fallbacks, tool allow/deny/confirm, prompt suffix/temperature.
- Lockdown strips cloud models and web/subagent/exec tools.
- Classifier suggests modes from context; suggestion is advisory unless caller enables auto-switch.

**Next:** Wire `resolveMode` + `applyModeToRequest` into the polly-router request pipeline and add `/mode` command handling to the inbound surface.

---

## Week 1 Pipeline — What Changed vs. What Remains

### Done this session (2026-07-14)
1. Closed R2 design card with final "what changed / what remains" synthesis.
2. Updated `memory/2026-07-14.md` with closure entry.

### Done this session (2026-07-13)
1. Replaced stale `projects/polly/PROJECT_STATE.md` redirect with a clean legacy redirect.
2. Updated `.context/STATE.md` to be a real runtime state file, not a legacy redirect.
3. Verified P0 mode system artifacts are present and tests pass (165/165).

### Already completed before this session
- Parent research card closed with Week 1 synthesis.
- `web_search` operational (Gemini key fixed).
- P0 Dual Persona / Mode System implemented in `polly-router`.
- Polly-Router test suite green including frontier-gate, metrics, dashboard, skill coverage, persona reliability.
- Polly skills index and several Polly anti-sprawl / failure-prevention skills created in `projects/polly/skills/`.

### Remaining for Week 1 / next concrete actions
1. **Wire mode resolver into the live request pipeline**
   - Inbound surface must parse `/mode` commands and per-message metadata.
   - `resolveMode` + `applyModeToRequest` must mutate the request before routing.
2. **Add `/mode` command handling to OpenClaw inbound surface** (Telegram / webchat / cron).
3. **Close or update the six promoted implementation cards** in the parent portfolio:
   - `424d08cb-31a5-4a14-8ee3-811eaa4bb57b` — Implement Dual Persona / Mode System (mode module done; wiring remains).
   - `2965fa4f-7ec5-40d4-b33d-5577a3065fe5` — Revive Polly-Router (router is running; integration tuning remains).
   - `f12b9a94-f7ba-4f6a-afad-1d8a4f3a7ba5` — Design Explicit Pattern Extraction in OpenClaw.
   - `d6a81717-39bf-4ffd-9b2f-239bd6d002ed` — Deploy Prompt and KV-Cache Compression for Local Models.
   - `88267f1a-8583-4f90-abd4-7cf371150c78` — Implement Persona Substrate Health-Check Skill.
   - `3586c349-4350-4801-b49f-b677649bce8f` — Design and Validate Skill Workshop Process.
4. **Resolve 2026-07-11 Telegram reply-session conflict** — gateway restart recommended; see incident report `infra-eng/incident-reply-session-conflict_2026-07-11.md`.
5. **Decide on local-first experimental plan** — `projects/polly/research/2026-07-02-polly-experimental-plan.md` is measurement-only; needs Brett approval before execution.

---

## Runtime Incident

### 2026-07-11 — Reply Session Initialization Conflict (Telegram)

**Impact:** User reply path via Telegram broken — inbound messages fail with `reply session initialization conflicted for agent:main:telegram:direct:1774246574`. Spooled updates 767720164 and 767720165 stuck in retry loop.

**Root cause:** Race condition in `commitReplySessionInitialization` (optimistic concurrency via revision check). Concurrent session store mutations from a stale subagent announce loop (94 min old), active agent processing, and the retry loop itself prevent the reply session from committing.

**Fix:** Gateway restart clears stale in-memory state, spooled update queue, and session revision conflicts. See full incident report at `~/.openclaw/workspace/infra-eng/incident-reply-session-conflict_2026-07-11.md`.

**Status:** Diagnosed. Gateway restart recommended.

---

## Key Reference Files

- Week 1 synthesis: `projects/polly/research/2026-07-01-week1-synthesis.md`
- Promoted implementation cards: `projects/polly/research/2026-07-01-implementation-cards.md`
- Overnight architecture audit: `projects/polly/research/2026-07-02-overnight-architecture-AUDIT.md`
- Local-first experimental plan: `projects/polly/research/2026-07-02-polly-experimental-plan.md`
- Polly Router spec: `projects/polly/POLLY_ROUTER_SPEC.md`
- Polly Meta Assessment: `projects/polly/POLLY_META_ASSESSMENT.md`
