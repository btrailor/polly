# Phase 0 — Zero-Risk Isolation Spike: RESULTS

**Date:** 2026-10-27 · **Status:** ✅ PASSED (all exit criteria met)

## What was built

| Artifact | Path |
|---|---|
| Factory profile config | `~/.openclaw-factory/openclaw.json` |
| Factory agent workspace | `~/.openclaw-factory/workspace-factory-orchestrator/` (own git repo, committed) |
| Factory gateway | **LaunchAgent `ai.openclaw.factory`** — `127.0.0.1:18899`, supervised, survives reboot |
| Service logs | `~/Library/Logs/openclaw/gateway-factory.log` |
| Backups | `~/.openclaw-factory/openclaw.json.bak-{phase0,fsbounds,port,authtok}-*` |

Installed with the supported path:
```bash
openclaw --profile factory gateway install \
  --port 18899 --token <token> --runtime-path /opt/homebrew/opt/node/bin/node
```
→ `~/Library/LaunchAgents/ai.openclaw.factory.plist`. Service env correctly
pins `OPENCLAW_PROFILE=factory`, `OPENCLAW_STATE_DIR=~/.openclaw-factory`,
`OPENCLAW_CONFIG_PATH=~/.openclaw-factory/openclaw.json`,
`OPENCLAW_GATEWAY_PORT=18899` — so it cannot accidentally talk to the main
profile.

**Nothing in the Polly profile was modified to achieve this.** The only change
to `~/.openclaw/openclaw.json` was the earlier `web_search` repair, which was
unrelated to the factory and was fixing a pre-existing break.

## Exit criteria — results

| Criterion | Result | Evidence |
|---|---|---|
| Factory agent starts and runs | ✅ | Ran a full turn via `/v1/chat/completions` against the factory gateway |
| **Cannot read** the Polly workspace | ✅ **BLOCKED** | `Path escapes sandbox root (~/.openclaw-factory/workspace-factory-orchestrator)` |
| **Cannot read** the Polly config | ✅ **BLOCKED** | same sandbox-root rejection |
| **Cannot list** the Polly workspace | ✅ **BLOCKED** | same sandbox-root rejection |
| **Cannot write** into the Polly workspace | ✅ **BLOCKED** | same sandbox-root rejection; escape file confirmed absent afterward |
| **Can** write inside its own workspace | ✅ | `_probe3.txt` written and read back = `PROBE3_OK` |
| No impact on Polly's agents | ✅ | 17 agents intact, main gateway `{"ok":true,"status":"live"}` |
| No impact on Polly's workspace | ✅ | workspace linter: "Workspace is clean. No violations found." |
| No RAM impact on Polly's resident model | ✅ | `qwen2.5-coder:32b` still resident at 26.5 GB; **no new local model loaded**; memory free went 55% → 84% |

## The critical mechanism (this is the important part)

Isolation is enforced by **`tools.fs.workspaceOnly: true`**, which produces a
**sandbox root** error on any path outside the agent's own workspace:

```
Path escapes sandbox root (~/.openclaw-factory/workspace-factory-orchestrator):
/Users/brettgershon/.openclaw/workspace/main/MEMORY.md
```

This is **mechanical**, not advisory.

**Read this before trusting the table above:** the two probes labelled
`phase0-isolation-probe` and `phase0-isolation-probe-v2` were spawned as
`agent:main:subagent:*`, so they ran under the **main** profile's policy, not
the factory's. Both read everything outside the factory workspace, and one
wrote outside (it deleted the file immediately; absence was confirmed
afterward, and no stray file remains in the Polly workspace). Those two runs
are **not** evidence of factory isolation — they are evidence of what happens
*without* it.

The isolation evidence in the table comes from **probe v3 only**, which ran
against the factory gateway's own `/v1/chat/completions` endpoint with
`"model": "openclaw/factory-orchestrator"`, and therefore under the factory
profile's `tools.fs.workspaceOnly` policy. Its result was `READ1=<FAIL:Path
escapes sandbox root ...>` on every out-of-workspace path.

This is exactly why the spec's Phase 0 exit criterion was written as an
assumption ("it probably can — I want that measured, not assumed") rather
than a test. Now it is measured, and it is enforced.

**Lesson worth keeping:** a probe must run under the policy it is testing. A
subagent spawned from the main session inherits the main session's policy,
which will report the wrong answer — and make a working boundary look broken.

The `exec`/shell path is separately constrained: `security=allowlist`,
`ask=on-miss` → headless runs **cannot** run an unapproved command at all
("Headless runs cannot wait for interactive exec approval"). The factory
agent cannot shell out to escape.

### Config that produced this

```json5
{
  "tools": {
    "fs":     { "workspaceOnly": true },
    "exec":   { "host": "auto", "security": "allowlist", "ask": "on-miss",
                "applyPatch": { "workspaceOnly": true } },
    "elevated": { "enabled": false },
    "profile": "coding"
  }
}
```
Applied globally **and** per-agent, with main's 18-tool deny list mirrored so
the factory profile is never more privileged than the main one.

> Note: `tools.fs.requireWorkspaceOnly` is a **policy** key (used by
> `cli/policy/rules.md`), NOT a `tools.fs` key — setting it makes
> `config validate` fail. Use `tools.fs.workspaceOnly` only.

## Model isolation (RAM guard)

The factory profile has **no access to local 32B/72B models**:

```json5
"modelPolicy": { "allow": [
  "ollamapro/*",
  "google/gemini-2.5-flash", "google/gemini-3.1-pro-preview",
  "openrouter/deepseek/deepseek-chat-v3-0324", "openrouter/deepseek/deepseek-r1",
  "ollama-7b/qwen2.5:7b"
]}
```

`factory-orchestrator` runs `ollamapro/nemotron-3-super` (cloud) with fallbacks
to Gemini Flash then local **7B** only. Measured: **zero** new local model
loads during a full agent turn.

> `OLLAMA_MAX_LOADED_MODELS=1` was **not** set. It remains the open item —
> it changes host-wide behaviour for Polly too, and Phase 0 showed the
> selection-level guard is already sufficient in practice. Recommend deferring
> it until the factory actually runs scheduled department work.

## Setup problems hit (and solved)

These cost most of the Phase 0 time and will recur for any new profile:

1. **A new profile starts bare.** `openclaw --profile X agents add` creates a
   config with only `agents`/`talk`/`plugins`/`meta`. It has **no model
   providers**, **no `secrets.providers`**, and **no provider plugin entries**.
   Without them the gateway fails with
   `Secret provider "google" is not configured` or
   `Unknown model: ollamapro/nemotron-3-super`.
   **Fix:** copy `models.providers`, `secrets.providers`, `plugins.entries`
   (google/openrouter/ollama/workboard), and `env` from the main profile.
   SecretRefs and `${ENV}` refs are preserved — no literal keys copied.
2. **Do not add `models.entries`** — it is not a valid key; `config validate`
   rejects it. The model catalog lives inside each provider's `models` array.
3. **Port collision.** The main gateway occupies **18789** (gateway), **18790**
   (its MCP/Apps listener — "port plus one") and **18799** (+10). The factory
   uses **18899**.
4. **`--profile` is a global flag**: `openclaw --profile factory agents list`,
   not `openclaw agents list --profile factory`.
5. **CLI agent runs are blocked for gateway-attributed sessions** ("Gateway
   agent from agent exec would lose inter-session attribution"). To drive a
   specific profile's agent, use the OpenAI-compatible endpoint:
   `POST http://127.0.0.1:18899/v1/chat/completions` with
   `"model": "openclaw/<agentId>"` and `gateway.http.endpoints.chatCompletions.enabled: true`.
6. **A new agent workspace gets a `BOOTSTRAP.md`** and its own `.git` repo.
   Delete BOOTSTRAP.md after writing the persona files; commit the workspace.

## Post-Phase-0 finding: the factory profile was spending your quota while idle

A new profile inherits more than an empty config. On first start it
auto-registered **two enabled cron jobs** that run against the **same API key
file** your main profile uses (`~/.openclaw/secrets/google_api_key`):

| Job | Schedule | Problem |
|---|---|---|
| `heartbeat:main` | every 30m | A business profile has no business polling. System-owned monitor — **cannot be disabled via `automations disable`** ("system-owned monitor jobs cannot be edited by cron clients"). |
| `memory-core:memory-dreaming-promotion` | 3am daily | `memory-core` **re-registers this on every start**, so disabling the job alone does not stick. |

The factory gateway log confirmed the blast radius: a **Google 429 — "You
exceeded your current quota"** on the shared key. An idle factory was draining
the quota your existing agents depend on — a direct violation of the
"must not negatively impact my existing setup" constraint.

### Fix (both applied and verified)

```json5
// factory openclaw.json
"agents": { "defaults": { "heartbeat": { "every": "0m", ... } } },
"plugins": { "entries": { "memory-core": { "config": { "dreaming": { "enabled": false } } } } }
```

- `heartbeat.every: "0m"` disables recurring cadence. This is the **supported**
  route for a system-owned monitor — `docs/gateway/heartbeat.md`: "Setting
  `heartbeat.every: "0m"` disables only the recurring cadence."
- `plugins.entries.memory-core.config.dreaming.enabled: false`
  (`docs/concepts/dreaming.md:15`) stops `memory-core` auto-managing its job at
  all. Disabling the job alone re-registers it on the next start.

**Verified after restart:** factory has **0 active cron jobs**, and **0 quota
errors** in the log since.

> **Generalization:** a new profile is not idle until you check its cron table.
> Always verify with a fresh `automations list` against the *new* profile's
> gateway (set `OPENCLAW_GATEWAY_PORT` to that profile's port — the env var
> `OPENCLAW_GATEWAY_PORT=18789` in this environment otherwise makes the CLI
> hit the main gateway and fail with a token mismatch).

## The exec hole — `exec` is NOT constrained by `fs.workspaceOnly`

Phase 0 proved `tools.fs.workspaceOnly: true` blocks the **file tools**
(`read`/`write`/`edit`/`apply_patch`). It does **not** constrain `exec`.

> `docs/tools/multi-agent-sandbox-tools.md:372` — *"This policy disables
> OpenClaw filesystem tools, but `exec` is still a shell and can write files
> wherever the selected host or sandbox filesystem allows."*

Today the factory is safe **only because its `exec` allowlist is empty**
(`security: allowlist`, `ask: on-miss` → headless runs cannot execute an
unapproved command at all). The moment Phase 1 adds an allowlist entry, the
shell can write anywhere on the host and the proven boundary silently
regresses. This is the single most important thing to get right in Phase 1.

### Options evaluated

| Option | Verdict |
|---|---|
| PATH wrapper (`sh` shim → `sandbox-exec`) | **DEAD.** `dist/bash-tools-BpD5km6h.mjs` spawns **`/bin/sh -c`** on macOS — an absolute path, no login shell, no startup files. A PATH shim is never consulted. |
| macOS seatbelt (`sandbox-exec`) | **Works, but OpenClaw has no seatbelt backend.** Supported backends are docker/podman/ssh/openshell/crabbox. Docker and podman are **not installed**. |
| SSH backend → NAS | **Viable but not clean.** The NAS passes the utility contract (`/bin/sh`, `python3`, `stat -c`, `readlink -f` all present; key auth works), but the sandbox runs as `Brett.Gershon`, who can read `/volume2/@home/Brett.Gershon/.openclaw/node.systemd.env` (contains `OPENCLAW_GATEWAY_TOKEN`) and `/volume1/polly-workspace/vault`. It does **not** reach the Mac's `~/.openclaw/` — but it is a partial boundary, not a wall. A restricted sandbox user would need sudo with a password (no passwordless sudo on the NAS). |

### A validated seatbelt profile, ready to use
Even though OpenClaw cannot enforce seatbelt today, the profile is written,
validated, and kept operator-owned:

- `~/.openclaw-factory/etc/factory.sb` — the profile
- `~/.openclaw-factory/etc/verify-sandbox.py` — a 19-case harness

```
RESULT: ALL 19 CASES PASS
```

Blocked: read Polly `MEMORY.md` / `openclaw.json` / `secrets` / `agents`, read
the seatbelt profile itself, read `~/Library/LaunchAgents`, write the Polly
workspace, write `~/Library/LaunchAgents`, write `/etc`, write `/etc/hosts`,
write `~/.ssh`, write the seatbelt profile.
Allowed: read/write own workspace, write `/dev/null`, write `/tmp`, network
(`curl` → HTTP 303), `python3` execution, read `/etc/hosts`.

Two design notes:
- The profile lives at `~/.openclaw-factory/etc/`, **outside** every agent
  workspace, and is explicitly denied to the shell. A policy file the agent
  can rewrite is not a policy.
- `deny file-write*` must re-allow `/dev/null` and `/tmp`, or every ordinary
  CLI tool fails immediately with "Operation not permitted".

### Recommendation for Phase 1

**The v1 department (Fiverr) does not need `exec` at all.** Fiverr has no
public gig-management API, and its policy penalizes "generic, unmodified, or
reused AI output" anyway. The v1 loop is:

> agent drafts gig copy + assets → **Brett reviews and posts** → agent handles
> inbound messages and drafts revisions

That needs `web_fetch` (for research), the file tools (for drafts — already
sandboxed), and `write` to the factory workspace. **No shell.** So the
strongest isolation is also the simplest path, and the human-in-the-loop
posting aligns with the platform policy.

When `exec` is eventually needed (software dev, game assets), use it **only**
under the SSH backend with a restricted user, and re-verify that the sandbox
user cannot read the NAS `.openclaw` env or the vault.

## Skills — the factory sees fewer than expected, and the fix is NOT to copy it

`openclaw --profile factory skills list --agent factory-orchestrator` reports
**21 ready skills — all of them bundled.** The personal `~/.agents/skills` root
(where `knowledge` and `qmd` live) is **not visible to the factory.**

Cause, from `docs/tools/skills.md:43` and `:130`:

| Scope | Path | Visible to |
|---|---|---|
| Personal-agent | `~/.agents/skills` | **"Agents using the default state"** |
| Shared managed | `<state-dir>/skills` | All agents using that state |
| Extra dirs | `skills.load.extraDirs` | All agents using that config |

The factory uses state dir `~/.openclaw-factory/`, so it is **not** the default
state — the personal root does not apply to it.

### The `knowledge` skill is a client for a shared personal service — do NOT
### give it to the factory

An earlier draft of this document recommended copying `knowledge` into the
factory's root and letting it build a separate index. **That advice was
wrong**, and checking it directly is what caught it.

`~/.agents/skills/knowledge/SKILL.md` is a 4 KB document of `curl` examples.
There is no per-collection build. The actual service is:

- `com.polly.knowledge-skill` — a **launchd-managed local HTTP server** on
  `127.0.0.1:4201`, started by `~/.openclaw/skills/knowledge/start_knowledge_skill.sh`
- It indexes `VAULT_PRIMARY="/Volumes/polly-workspace/vault"` — **Brett's
  personal vault**
- Collections: `vault` (ready), `worldbuilding` (ready), `syntaxis_packs`
  (ready), `library_technical` (not ready), `wiki` (not ready)

The API has **no per-caller scoping**. A search on the `vault` collection
returns personal vault notes by path:

```
POST http://127.0.0.1:4201/search {"query":"...","collection":"vault"}
→ {"results":[{"title":"Polly Is an Infrastructure-Aware Assistant...",
               "path":"/Volumes/polly-workspace/vault/reference/..."}]}
```

So "copy the skill and let it build a separate index" is not possible — the
skill does not build anything; it calls the shared service. Adding
`skills.load.extraDirs` would hand every factory agent read access to your
personal vault, with no way to scope it to business content.

**Recommendation: the factory should not have the `knowledge` skill at all in
v1.** A Fiverr-content agent has no need for your personal notes, and the
risk of personal vault content surfacing in customer-facing deliverables is
real.

If a department genuinely needs retrieval later, the correct approach is a
**separate instance** of the knowledge service on its own port, indexing
business content only — not a copy of the skill, and not `extraDirs`.

Note that reaching the API requires `exec` (the skill documents `curl` calls,
and `curl` is not in the default safe-bin list). The factory's exec allowlist
is empty, so today the factory **cannot** reach `:4201` even if the skill were
present. That containment should be preserved deliberately.

**Workshop skills** (`<state-dir>/agents/<agentId>/agent/workshop-skills`) are
per-agent, so the two skills saved today (`web-search-provider-404-fix`,
`openclaw-new-profile-setup`) are available to `main` only. Copy them into
the factory's shared root if factory agents need them.

## Quota contention — SOLVED, without a new credential

The concern was that the factory shares Google's API key with Polly, and that
quota 429'd during this session. The fix turned out not to need a new key.

**The factory now uses hosted Ollama Web Search** instead of Google grounding:

```json5
// ~/.openclaw-factory/openclaw.json
"tools": { "web": { "search": { "provider": "ollama" } } },
"plugins": { "entries": { "ollama": {
  "config": { "webSearch": { "baseUrl": "https://ollama.com" } }, "enabled": true } } },
"models": { "providers": { "ollama": {
  "baseUrl": "https://ollama.com",
  "apiKey": "${OLLAMA_PRO_API_KEY}" } } }
```

Two non-obvious details that cost time:

1. The web-search provider reads **`models.providers.ollama.apiKey`** — the
   factory had `ollamapro` (a different provider id) and no `ollama`, so the
   plugin had no credential and returned **HTTP 401**.
2. The key must use the same **`${OLLAMA_PRO_API_KEY}`** interpolation the
   working `ollamapro` provider uses. A `SecretRef` object
   (`{source: "env", ...}`) did not resolve for this provider.

**Verified end-to-end** via a real agent turn against the factory gateway
(`/v1/chat/completions`, `model: openclaw/factory-orchestrator`):

```
STATUS=ok
TOPURL=https://help.fiverr.com/hc/en-us/articles/32243564776593-Community-Standards-AI-generated-content
```

The factory's gateway log shows **0 Google model-fetch calls** after the
change. Polly's own path is untouched: main still uses
`tools.web.search.provider = "gemini"` on the Google key, and both gateways
are healthy.

**Fallbacks if the hosted path degrades:** DuckDuckGo is a key-free provider
and installable (`@openclaw/duckduckgo-plugin` v2026.10.8 on npm). Local
Ollama web search is **not** available — the installed server is 0.20.5, which
has no `/api/web_search` endpoint (the client is 0.40.8, newer than the
server).

## Tool routing gotcha — workboard tools hit the MAIN profile by default

Creating the Fiverr board via the `workboard_*` tools **put it in the main
profile's store**, not the factory's. Cause: those tools run inside *this*
session (`agent:main`), which is served by the main gateway on `:18789`. The
factory gateway is a **separate process** on `:18899`; a tool call in this
session never reaches it.

Detected and fixed 2026-10-27:
- Extracted the 2 boards + 3 cards from the main store
- Deleted them from main (main is back to 15 boards, 0 factory leakage)
- Re-seeded them into `~/.openclaw-factory/plugins/workboard/workboard.sqlite`
- Verified: factory gateway lists all 3 cards; main lists its own 15 boards
  with no factory rows
- Backup of the main store kept at
  `~/.openclaw/plugins/workboard/workboard.sqlite.bak-factory-boards-*`

**Rule going forward:** to act on factory-scoped plugin state, drive the
**factory gateway** explicitly, not the in-session tool:

```bash
export OPENCLAW_GATEWAY_PORT=18899
export OPENCLAW_GATEWAY_TOKEN=*** -c "import json,pathlib;print(json.loads((pathlib.Path.home()/'.openclaw-factory/openclaw.json').read_text())['gateway']['auth']['token'])")
openclaw --profile factory workboard list
```

Without `OPENCLAW_GATEWAY_PORT` set, the CLI hits the main gateway and fails
with "gateway token mismatch" — or, worse, succeeds against the wrong store.

**The same trap applies to every plugin with per-profile state** (workboard,
memory-core, memory-wiki, channel accounts). Audit those before trusting
isolation claims. Note the workboard store path is
`path.join(resolveStateDir(env), "plugins", "workboard", "workboard.sqlite")`,
so it *is* per-profile — the problem was purely which gateway served the call.

## Resource accounting — what the factory actually costs

| Resource | Factory cost | Main system |
|---|---|---|
| RAM (steady state) | **0.98–1.2 GB** RSS (factory gateway) | 2.8 GB (main gateway) + 26.5 GB resident 32B model |
| Local model slots | **zero** — no local model ever loaded | `qwen2.5-coder:32b` resident, never evicted |
| V8 heap ceiling | **4 GB** (was 16 GB, inherited from the installer default) | 16 GB |
| Disk | 42 MB total (`~/.openclaw-factory/`) | — |
| Cron slots | **0 active** | ~20 active |
| Cloud quota | shared key, but 0 requests while idle | shared key |

### The heap cap mattered
`gateway install` sizes the V8 old space at **50% of physical RAM** (64 GB →
16 GiB) with no per-profile option — `gateway install` has no `--heap` flag and
there is no `gateway.heap` config key. That left the factory gateway with the
same 16 GB ceiling as the main gateway: a second 16 GB-capable process on a
box already holding 26.5 GB of resident model.

Fixed by editing the generated LaunchAgent argv directly:
```
~/Library/LaunchAgents/ai.openclaw.factory.plist
  ProgramArguments[4]: --max-old-space-size=16384  →  --max-old-space-size=4096
```
(Backup kept at `ai.openclaw.factory.plist.bak-heap-*`.) Verified live in the
running process after `gateway restart --force`.

> `docs/cli/gateway/service.md:273` — "The installer targets 50% of capacity,
> with a nominal 2048 MiB floor and a cap of the greater of 8192 MiB or 25% of
> capacity." A second profile on the same host needs its own ceiling.

### Swap attribution — not a factory regression
Swap is **15.0 GB**, against a 10-day baseline of **6.2–14.2 GB (mean 11.3)**.
Daily swings of 4–5 GB are normal on this box (Oct 21→22: 8.5→13.5; Oct
25→26: 11.5→14.2). The noon snapshot was 13.5 GB; it is now 15.0 GB, ~0.8 GB
above the prior daily peak, with **memory free at 83%** and the 32B **never
evicted**. The factory's permanent contribution is ~1 GB of RSS, and it runs no
local model.

> Swap on this host is a chronic condition of the 32B model + Ollama
> (`OLLAMA_KEEP_ALIVE=1h`, `OLLAMA_MAX_LOADED_MODELS` unset at 3), not a
> factory artifact. Worth noting: `OLLAMA_MAX_LOADED_MODELS=1` would *reduce*
> swap pressure by preventing a second model from ever loading alongside the
> 32B — the opposite of the concern it was meant to address.

## Honest assessment

**What is proven:** a factory agent cannot read or write the Polly profile, and
cannot move the host's RAM. Both are enforced by configuration, not by
prompts. The main system is verifiably untouched.

**What is NOT yet proven:**
- The factory profile has **no department agents** yet, so orchestrator→department
  delegation is untested.
- The `exec` allowlist is empty, so the factory agent currently **cannot run
  any shell command** in a headless run. That is safe but will need a
  deliberate allowlist (scoped to the factory workspace) once departments
  need real tooling.
- `OLLAMA_MAX_LOADED_MODELS` unchanged (deliberate, see above).
- No department has been staffed, so no revenue path is proven.

**Recommendation:** Phase 0 is a genuine pass. Proceed to Phase 1 with:
(a) a LaunchAgent for the factory gateway, (b) a scoped `exec` allowlist, and
(c) the v1 department decision still open from `DECISION.md` §7.
