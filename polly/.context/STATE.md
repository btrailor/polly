# Polly / OpenClaw — Runtime State

Project: polly  
Updated: 2026-12-12 15:30 EDT  
Source of truth for the Workboard card `Polly / OpenClaw` (`ea34d598-3018-4f6e-959f-e6fb3fe2a86a`).  
Parent research card `Recursive Research Portfolio — Polly Architecture & Progressive Autonomy` is done.

---

## Active Implementation

### 2026-12-12 — I8 Surface coverage + colibri 400 fix (DONE, COMMITTED, LIVE)

**Status:** Committed on `fix/local-tool-surface-pass-through` and LIVE (router restarted 23:14 EST).

**Commits:**
- `fd5bf66` Add agentic tool-use detection to routing (pre-existing work, committed first so the split is clean)
- `dc45f8f` Fix LOCAL tool stripping and colibri system-message 400 (this work)

**Live verification after restart (router PID 11967):**
- `contract-translation` now logs `removedTools: 0` (was `removedTools: 4` before the fix)
- `local-dispatch-body` shows `"toolNames":["progress_card","update_plan"]` — the exact set that was
  being stripped. Before the fix, `progress_card` survived 0 of 17,767 local dispatches.
- colibri (port 8000) now completes requests successfully: `complete {"provider":"llamacpp/qwen3.6-colibri",...,"ms":222474}`
  with confidence 1.0. Zero 400s post-restart (was 400 "System message must be at the beginning" on every
  vault-carrying request).
- `surface-coverage-violation`: 0 occurrences. `tool-call-unknown`: 0 occurrences.

**Root cause 1 — LOCAL tool stripping:** `DEFAULT_LOCAL_SURFACE` was a static 9-tool allowlist applied on
the LOCAL dispatch path. OpenClaw already computes the correct per-agent tool set and sends it in the
request body; the router applied a second, divergent allowlist and silently deleted tools. Measured over
~17.7k local dispatches: `progress_card` offered 2,380 times, survived 0; `workboard_create` offered 1,986,
survived 0. The model was never at fault.

**Root cause 2 — colibri 400:** the router appended a SECOND system message carrying vault context.
Colibri accepts exactly one system message and requires it first: one-and-first -> 200; two -> 400;
not-first -> 400. Invisible while the model download was broken, since the endpoint was down.

**Changes:**
- `src/router.ts` — `translateForLocal()` passes the caller's tool list through unchanged; `enforceI8()` called from it.
- `src/surfaceCoverage.ts` (new) — invariant I8: every non-denied caller tool must survive to the dispatched body.
  Enforced in `translateForLocal()`; violations log `surface-coverage-violation`.
- `src/toolCallValidation.ts` (new) — compares returned `tool_calls` against the DISPATCHED surface
  (`entry.requestBody.tools`); strips unexecutable calls, logs `tool-call-unknown`.
- `src/injector.ts` — `injectVaultContextMerged()` merges vault context into the request's FIRST system
  message instead of adding a second. Separate function because the router-honesty invariant says the router
  must not modify existing messages; `injectVaultContext` keeps its append-only behavior for existing callers.
- `src/server.ts` — local path validates/strips unexecutable tool calls; escalates when nothing executable remains.

**Test result:** `npm test` -> 46 suites passed, 481 tests passed (baseline 43/444).
New: `tests/surfaceCoverage.test.ts`, `tests/toolCallValidation.test.ts`, `tests/injectVaultContextMerged.test.ts`.
Updated (legitimate expectation change, not weakened): `tests/contractTranslationReachesModel.test.ts` and
`tests/protocolToolPreservation.test.ts` now assert pass-through instead of the old stripping contract.

**Also:** `~/.openclaw/workspace/skills/polly-router-codemap/SKILL.md` updated — the repo's pre-commit hook
enforces codemap freshness (file list + ±20% line counts) and blocked the commit until it was synced.

**Remaining known issue (NOT fixed):** the local `reliability` accounting still records a local attempt as a
SUCCESS when the model returns HTTP 200 with a wrong or unusable tool call. `recordReliability` only runs on
HTTP error or low confidence. This is why `polly-metrics.jsonl` shows a 100% local success rate. The new
tool-call validation strips unexecutable calls but does not yet reclassify the attempt as a failure.
Worth a follow-up so the guard can see this class of defect.

---

### 2026-12-12 — Colibri 400 fixed: merge vault context instead of appending (IN PROGRESS, on branch)

**Status:** Implemented and verified end-to-end against the live colibri server. NOT committed; router service still runs pre-fix code.

**Root cause:** the router's `injectVaultContext` APPENDED a second system message carrying vault context. The colibri engine accepts exactly ONE system message and requires it to be first:
- one system message, first -> 200 OK
- two system messages -> 400 `"System message must be at the beginning."` (`param: messages.1.role`)
- system message not first -> 400, same error

So every router request carrying vault context was rejected by colibri with a 400. This was invisible while the model download was broken (the endpoint was down, so nobody saw the 400 instead of ECONNREFUSED).

**Change:** `src/injector.ts` gains `injectVaultContextMerged(body, chunks)`, which merges the vault block into the request's FIRST system message instead of adding a second one. `src/router.ts` now calls it.

**Why merge rather than append:** appending is what broke colibri. Merging produces the same prompt for every backend and satisfies every backend's constraint, rather than special-casing one provider in the injection path. The original system content is preserved verbatim as a prefix, so agent identity still leads the message.

**Why a separate function:** the router-honesty invariant says the router must not modify existing messages. `injectVaultContextMerged` DOES modify the first system message, so it is deliberately a separate function rather than a change to `injectVaultContext`, which keeps its append-only behavior for existing callers/tests.

**Test result:** `npm test` -> 46 suites passed, 481 tests passed. New suite: `tests/injectVaultContextMerged.test.ts` (12 tests: exactly one system message, message count unchanged, original content preserved as prefix, all chunks included, system message first, user/assistant messages untouched, tools untouched, no-system-message case, system-not-first case).

**Live verification against colibri (port 8000):**
- old two-system shape -> 400 (error reproduced)
- merged shape -> 200 OK, answers "Rolling updates"
- via the REAL `buildChain` path: `target: LOCAL`, chain `['llamacpp/qwen3.6-colibri', 'copilot']`, dispatched roles `system,user`, system count 1, vault context present in prompt, dispatched tools `progress_card,update_plan`, STATUS 200.

**Next concrete actions:**
1. Review the diff, then commit the branch (not done — left uncommitted for Brett).
2. Restart the router service to make both fixes live. NOT done: the running service was deliberately left untouched.
3. Confirm in the live log that `progress_card` appears in `local-dispatch-body` tool lists, and that colibri no longer 400s.

---

### 2026-12-12 — Colibri qwen36-35b endpoint repaired (DONE)

**Status:** Working. `com.brett.colibri-qwen36` serves `qwen3.6-colibri` on 127.0.0.1:8000.

**Root cause:** the model download was incomplete — 41 of 47 weight shards missing
(23.0 GB absent), so the engine exited with `missing model.embed_tokens.weight` and
the launchd job respawned in a crash loop (19,092 runs, last exit code 1). The router
logged 7,882 `ECONNREFUSED 127.0.0.1:8000` errors and paid the wasted attempt on every
agentic request.

**Fix:** resumed the download. Python's `urllib` was rejected by the egress proxy
intermittently (407 Proxy Authentication Required); `curl` succeeded at ~100 MB/s, so
the download ran through curl with size verification against `.colibri-download.json`.
All 47 shards now present (23.0 GB). Service restarted via `launchctl kickstart` and
verified: `/v1/models` lists `qwen3.6-colibri`, and a completion returns `OK`.

**Scripts added:** `projects/colibri/c/resume_qwen36_curl.sh` (curl-based, parallel=2 —
4 concurrent connections break the proxy), `resume_qwen36_download.py` (urllib variant).

**Note:** macOS ships bash 3.2, which has no `mapfile`; the script uses a while-read loop.

---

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
