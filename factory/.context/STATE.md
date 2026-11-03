name: AI Factory
domain: business
status: Phase 1 COMPLETE — dept-fiverr staffed, isolated, exec-scoped, assets rendered. Awaiting Brett to post the gigs.
last_worked: 2026-10-27
next_session: Brett creates the Fiverr account and posts the 3 gigs; approve thumbnails; then run a live order end-to-end.
maturity: 🌱

constraint: >
  Hard constraint from Brett: this venture must not negatively impact the
  existing Polly setup. Shared resources that must be protected:
  local Ollama RAM (26.5GB resident 32B model on a 64GB box),
  polly-router cloud provider dailyRequestLimit budgets,
  the ~20 active cron slots, credentials, and operator attention.

departments:
  etsy: "DEFER. Oct 2026 rules ban bot-generated listings. Viable ONLY human-in-the-loop."
  software: "DEFER. Viable but 90-180 day sales cycle, high-touch. Later phase."
  game: "DEFER. Confirmed weak: median Q1-2026 Steam release earned ~$250."
  fiverr: "RECOMMENDED v1. Most permissive AI policy; 14-30d to first revenue."
  courses: "DEFER. Moderate barrier, passive upside. Must respect EU AI Act Aug 2026."

artifacts:
  - OPERATIONS.md                    (the full build + operational summary — START HERE)
  - DECISION.md                      (the answer to bifurcation-vs-integration)
  - specs/architecture.md            (technical spec, 279 lines)
  - specs/architecture-audit.md      (audit vs. verified source — 4 errors found)
  - specs/phase0-results.md          (Phase 0 spike results — PASSED)
  - research/market-validation.md    (market research, 107 lines)
  - research/policy-verification.md  (independently verified platform policies)

phase0_results:
  profile: "~/.openclaw-factory/ — SUPERVISED LaunchAgent ai.openclaw.factory on 127.0.0.1:18899"
  agent: factory-orchestrator
  isolation: "ENFORCED — tools.fs.workspaceOnly blocks all reads/writes outside the factory workspace"
  ram: "ZERO impact — no local model ever loaded; qwen2.5-coder:32b still resident at 26.5GB"
  footprint: "~1.0GB RSS, 4GB V8 heap cap, 42MB disk, 0 active cron jobs, 0 cloud requests while idle"
  main_system: "UNTOUCHED — 17 agents, gateway live on :18789, linter clean"
  quota_leak_fixed: "heartbeat:main disabled (every=0m) + memory-core dreaming disabled — was burning the shared Google key"
  quota_note: "Search shares one Google key with Polly. Factory made 0 model calls; this session's own research used it and hit 429. Give the factory its own key before Phase 1."

phase1_todo:
  - "DONE: dept-fiverr agent created, isolation mirrored, isolation VERIFIED (reads/writes outside workspace BLOCKED)"
  - "DONE: workboard boards 'fiverr' (cards) + 'factory-orchestrator' (sessions) seeded into the FACTORY store"
  - "DONE: 3 launch cards created (gig listings, demand research, order-intake + metrics)"
  - "DONE: 3 v1 gig listings DRAFTED by dept-fiverr into workspace-dept-fiverr/gigs/ (191 lines) — audited, all policy checks pass. Card in review."
  - "DONE: video Premium $90 -> $80 (Brett's decision 2026-10-27). Audit updated, re-run: all pass."
  - "DONE: subtitling capability tested on this Mac (research/04-subtitling-capability-test.md) — transcription is easy (0.04x realtime, verbatim); burn-in needs PIL+overlay workaround because this ffmpeg has no subtitles filter/drawtext/libass"
  - "DONE: demand + competitor research (research/, 252 lines) — video Premium \$90 flagged possibly overpriced (suggest \$75-80); data-cleanup low end \$5. Card in review."
  - "DONE: order-intake + reply templates + metrics/kill-criterion (ops/, 151 lines) — 0 placeholder gaps in sendable copy. Card in review."
  - "DONE: dept-fiverr granted scoped exec (ffmpeg, ffprobe, python3, say) — it can now produce the video deliverable it sells. Verified 7/7 boundary cases + full acceptance test (captioned video + valid SRT, unattended)."
  - "TODO: Brett reviews all 3 cards (all in 'review'), creates the Fiverr account, and posts the gigs"
  - "DONE: exec boundary verifier rebuilt as 4 layers and NEGATIVE-CONTROLLED (29/29). The old suite was quietly wrong — it scored real seatbelt denials as ALLOW."
  - "DONE: 9 gig thumbnails rendered (3 per gig), 1200x800 PNG, verified 9/9 no clipped text. Text-led designs — photos would still need a human or another tool."

  - "TODO: Decide on video Premium tier pricing — DONE, $80 (set 2026-10-27)"
  - "TODO: Add a /api/factory handler to the existing polly-api-worker + a Factory widget in Mission Control"
  - "DONE: search provider — factory uses hosted Ollama Web Search (ollamapro key), 0 Google calls from factory"
  - "NOT granted: knowledge skill — it indexes Brett's personal vault via a shared launchd service with no per-caller scoping"
  - "NOT granted: exec — RESOLVED: dept-fiverr has a scoped allowlist (ffmpeg/ffprobe/python3/say); factory-orchestrator deliberately keeps an EMPTY allowlist (plans and routes, does not run binaries)."

tool_routing_note: >
  The workboard_* tools run in the MAIN session's gateway. To act on factory
  plugin state, drive the factory gateway directly:
  export OPENCLAW_GATEWAY_PORT=18899 + OPENCLAW_GATEWAY_TOKEN=<factory token>,
  then `openclaw --profile factory workboard list`. Otherwise boards land in
  the main store.

exec_isolation:
  status: "RESOLVED — two independent layers, both verified"
  detail: >
    exec is NOT bounded by tools.fs.workspaceOnly. The factory is now
    confined by TWO independent layers: (1) the gateway's per-agent exec
    allowlist (dept-fiverr only: ffmpeg, ffprobe, python3, say), and
    (2) a macOS seatbelt profile at ~/.openclaw-factory/etc/factory.sb
    applied to the agent shell, which denies reads of Brett's Polly
    profile and denies writes outside ~/.openclaw-factory.
    factory-orchestrator deliberately keeps an EMPTY allowlist.
  verification: >
    etc/verify-exec-boundary.py — 29/29, four layers: (1) policy audit of
    the allowlist read from the approvals store, (2) the seatbelt executed
    DIRECTLY via sandbox-exec with no agent involved, (3) end-to-end
    through the agent with the verdict taken from the gateway log hash
    and the real side effect, (4) documented gateway quirks.
    The suite is NEGATIVE-CONTROLLED: etc/negctl-boundary.py inverts the
    expectations and requires the suite to fail (it drops to 26/29 with
    exactly the 3 expected failures). A PASS here is meaningful.
  gotchas_found:
    - "The seatbelt refusal writes NO gateway log record — it surfaces only as the tool's error text. A log-grep verdict scores a real seatbelt denial as ALLOW, i.e. in the UNSAFE direction."
    - "The agent returns stale result lines when several cases share one conversation. Use a fresh 'user' key per case."
    - "The gateway stops a turn after 3 consecutive identical tool failures. Reset the counter with a permitted command between refusal cases."
    - "The agent normalises command text, so hash the command the AGENT reports it ran, not one you composed locally."
    - "Gateway quirk: python3 -c 'print(1)' is permitted but python3 -c print(1) is refused (allowlist miss). Fails closed; not a security hole. Documented in dept-fiverr/AGENTS.md."
  options_considered:
    - "PATH wrapper — DEAD (gateway spawns absolute /bin/sh -c on macOS)"
    - "SSH backend to NAS — viable, NAS passes the utility contract, but the sandbox user can read the NAS .openclaw env (OPENCLAW_GATEWAY_TOKEN) and the vault; no passwordless sudo to create a restricted user"
  recommended: "Keep the seatbelt + scoped allowlist. It is what dept-fiverr needs to fulfil the video gig."

decisions_made:
  isolation: "Option C — separate OpenClaw profile ~/.openclaw-factory/ (Phase 0 VERIFIED)"
  v1_department: "fiverr — CONFIRMED by Brett 2026-10-27. dept-fiverr agent staffed and isolation-verified."
  ram_guard: "modelPolicy.allow + 4GB heap cap. OLLAMA_MAX_LOADED_MODELS deliberately NOT changed (host-wide; and it would REDUCE swap pressure, so it deserves reconsideration on the merits)"
  search_provider: "Hosted Ollama Web Search (ollamapro key) — keeps Polly's Google quota untouched. Required models.providers.ollama with \${OLLAMA_PRO_API_KEY} interpolation; a SecretRef does not resolve for this provider."
  knowledge_skill: "NOT granted to factory — it indexes Brett's personal vault via a shared launchd service with no per-caller scoping"

phase0_scope:
  - "Create ~/.openclaw-factory/ via openclaw --profile factory"
  - "Add factory-orchestrator agent with modelPolicy.allow excluding ollama-32b/* and ollama-72b/*"
  - "Test filesystem isolation (document that it is NOT isolated without sandbox)"
  - "Measure Ollama RAM impact of one factory agent turn"
  - "DONE: all four complete and verified. See specs/phase0-results.md"

notes: >
  Factory runs as a SEPARATE OpenClaw profile from the Polly agent network.
  Architecture answer to Brett's bifurcation-vs-integration question:
  bifurcate at the profile level, integrate at the reuse level.
  Verify every claim in specs/architecture.md against specs/architecture-audit.md
  before building — the audit found 4 mechanical errors and 1 overstatement.
  web_search was broken on 2026-10-27 and is now fixed; the first research
  run failed silently because of it.
  Reusable skills: web-search-provider-404-fix, openclaw-new-profile-setup.
