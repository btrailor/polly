# Audit — architecture.md vs. verified source

Audit date: 2026-10-27. Auditor: main. Method: read the spec, then verify each
load-bearing claim against source (OpenClaw docs, CLI, config files, source code).
Do not trust the spec's own self-report; every line below was independently checked.

## Verdict

The **recommendation (Option C — separate profile) is correct and survives audit.**
The reasoning and Phase 0 exit criteria hold up. The *mechanisms* named in the
spec have four errors that would cause build-phase surprises, and one
overstated safety claim. All are correctable without changing the architecture.

## Claim-by-claim

| # | Spec claim | Verdict | Evidence |
|---|---|---|---|
| 1 | Named profile isolates config/workspace/agentDir/session store | **CONFIRMED** | `docs/concepts/multi-agent.md:52-66`; verified live: `openclaw --profile factory agents list` → workspace `~/.openclaw-factory/workspace`, agentDir `~/.openclaw-factory/agents/main/agent` |
| 2 | Profile gives factory independent cloud rate-limit budgets | **PARTLY FALSE** | Router budget is **in-memory, per-router-process** (`polly-router/src/budget.ts:16-19` — `const usage = new Map()`, "resets on restart"). A second router process *does* get a separate counter, but the **real provider quota is not isolated** — it's the same Google/OpenRouter account. The spec's ceilings protect the router's *own* accounting, not the provider's allowance. |
| 3 | `agents.defaults.modelPolicy.allow` can deny local 32B/72B in the factory profile | **CONFIRMED (mechanism exists)** | `docs/concepts/models.md:60,225` — `agents.entries.*.modelPolicy.allow` is a real per-agent allowlist; "Selecting a model outside that allowlist returns before any normal reply is generated." |
| 4 | That policy prevents the RAM/eviction risk | **INSUFFICIENT** | `modelPolicy` restricts *which model an agent may select*. It does **not** bound Ollama's resident set. Ollama here has `OLLAMA_MAX_LOADED_MODELS` **unset** (default 3), `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE=1h`. A single 32B load is 26.5 GB VRAM-resident; the 72B is 47.4 GB. On a 64 GB box the guard must be at the **Ollama service** level, not the agent-config level. |
| 5 | Polling `~/.openclaw/workspace/STATE.md` from a factory agent "should fail or return not found" | **FALSE** | `docs/concepts/multi-agent.md` — "Each agent's workspace is the **default cwd, not a hard sandbox**. Relative paths resolve inside the workspace, but **absolute paths can reach other host locations** unless sandboxing is enabled." A factory agent CAN read `~/.openclaw/workspace/STATE.md` via absolute path. Phase 0's exit criterion as written is unmeetable without sandboxing. |
| 6 | `sandbox.workspaceAccess: none` blocks host filesystem access | **CONFIRMED** | `docs/gateway/sandboxing/workspace-access.md` — "none (default) — the agent workspace is not exposed"; isolated workspace under `~/.openclaw/sandboxes` |
| 7 | Docker/podman sandbox backend usable | **FALSE (unavailable)** | `docker` and `podman` are **not installed** on this host. Only the SSH backend (to NAS 192.168.1.199) is realistic — and it does **not** isolate RAM or cloud budgets. |
| 8 | Heartbeat `every` can take a cron expression | **FALSE** | `docs/gateway/heartbeat.md:21,37` — heartbeat cadence is owned by the Automations scheduler; `heartbeat.every` takes a **duration string** ("30m", "1h", "0m"), not a cron expr. The spec's "assign each department a heartbeat with cron expression `0 */3 * * *`" is not a valid config. |
| 9 | The correct mechanism for per-agent cron scheduling is automations with `--agent` | **CONFIRMED** | `openclaw automations create --help` → `--agent <id>` ("Agent id for this job"), `--cron <expr>` (5- or 6-field). This is the right primitive; the spec reached for heartbeat instead. |
| 10 | Workboard data is isolated per profile | **CONFIRMED** | Plugin storage resolves under the profile's state dir (`~/.openclaw/plugins/workboard/workboard.sqlite`), so a `factory` profile gets its own boards. |
| 11 | `openclaw agents list --profile factory` is valid syntax | **FALSE (order)** | The flag is **global**, so it must precede the subcommand: `openclaw --profile factory agents list`. The spec's form errors out. |
| 12 | Two Mission Control instances is the low-risk path | **CONFIRMED, but incomplete** | The existing MC reads `/api/*` from the Cloudflare Worker (`polly-api-worker/src/router.ts` — `case "/api/agents"`, `"/api/projects"`, etc.). A factory view = one new worker handler + one new widget in the *existing* MC. The spec dismissed this as "requires modification," which overstates the cost; it is ~2 files, not a rewrite. The spec's alternative (copy the whole MC app + write a second Worker with mock handlers) is the *more* expensive path. |
| 13 | Ollama model blobs are shared across profiles | **CONFIRMED** | `~/.ollama/models/` is a single host-level store; Ollama is one system service on :11434. Profiles cannot have separate model stores. |

## Corrections to apply before building

1. **§4 concurrency cap** — restate as two independent guards:
   - *Selection guard* (per-agent): `agents.entries.<id>.modelPolicy.allow` excludes `ollama-32b/*` and `ollama-72b/*`.
   - *Residency guard* (host service): set `OLLAMA_MAX_LOADED_MODELS=1` on the Ollama launch agent, or pin factory agents to a small model. **This is the only guard that actually protects the resident 32B.**
2. **§2/§6 credential + filesystem risk** — stop claiming profile separation prevents cross-workspace reads. It does not. The real guard is `sandbox.workspaceAccess: none` (SSH backend to the NAS) or an explicit tool deny on `exec`/`read` outside the factory root. Until sandboxing is on, treat factory agents as having read access to the whole host.
3. **§3 cron** — replace heartbeat-cron with `openclaw automations create --agent <dept> --cron "<expr>"`.
4. **§4 budgets** — restate as "the factory's router keeps its own accounting; the provider-side quota is still shared, so factory ceilings must be conservative enough that combined Polly+factory usage stays under the provider's real allowance."
5. **§5 reuse map** — replace "copy Mission Control" with "add a `/api/factory` handler to the existing worker + a Factory widget in the existing MC."
6. **§7 Phase 0 exit criteria** — replace "cannot read `~/.openclaw/workspace/STATE.md`" with a two-part test that reflects reality:
   - (a) *now*: assert the factory agent **can** read it, documenting the gap.
   - (b) *target*: with the SSH sandbox backend on, assert it **cannot**.

## Unverified assumptions carried forward

- NAS at 192.168.1.199 reachable and capable of running a sandbox with an Ollama client (not tested).
- Provider-side real quotas are not machine-readable, so "leave headroom" is a judgement, not a measurement.
- `OLLAMA_MAX_LOADED_MODELS=1` is untested on this host and would change behaviour for existing Polly workloads.
