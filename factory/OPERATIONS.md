# AI Factory — Operational Summary

**Date:** 2026-10-27 · **Status:** Foundation complete and verified. Awaiting one decision to begin Phase 1.

---

# 1. What was built

## 1.1 The architecture decision

Brett's requirement: build a business venture that **must not negatively impact**
the existing OpenClaw setup.

**Answer: bifurcate at the process level, integrate at the reuse level.**

| Layer | Decision | Why |
|---|---|---|
| Process | **Separate OpenClaw profile** (`~/.openclaw-factory/`) | A business agent physically cannot corrupt your config, cron, sessions, or workboard |
| Filesystem | **Sandbox root** via `tools.fs.workspaceOnly` | Blocks all reads/writes outside the factory workspace — enforced, not prompted |
| Reuse | **Mission Control, Syntaxis Conductor, Workboard** | Don't rebuild what's already built |

Scored against the six shared resources that actually matter — filesystem, local
model RAM, cloud rate limits, credentials, cron slots, operator attention —
this was the only option isolating 4 of 6 outright.

**Rejected alternatives:** sibling agents in the main profile (fails on 4 of 6
resources); sandboxed agents in the main profile (Docker and Podman are **not
installed**); separate machine (overkill before revenue exists).

## 1.2 What exists and runs right now

### The factory profile
```
~/.openclaw-factory/
├── openclaw.json              own config, own model policy, own tool policy
├── agents/factory-orchestrator/agent/   own auth, models, session store
├── workspace-factory-orchestrator/      own git repo, 5 persona files
├── plugins/workboard/                   own boards, own SQLite
├── state/                               own session + cron state
└── etc/                                 operator-owned: sandbox profile, harness
```

- **Gateway:** supervised LaunchAgent `ai.openclaw.factory`, `127.0.0.1:18899`, token auth
- **Heap cap:** 4 GB (lowered from the installer's 16 GB default)
- **Model policy:** `ollamapro/*`, Gemini 2.5 Flash / 3.1 Pro, DeepSeek V3/R1, local **7B only** — local 32B and 72B are *excluded*
- **Tool policy:** `fs.workspaceOnly: true` · `exec.security: allowlist` + `ask: on-miss` · `elevated: false` · main's 18-tool deny list mirrored
- **Cron:** **0 active jobs** (heartbeat and memory-dreaming both disabled)
- **Footprint:** ~1.0 GB RSS · 42 MB disk · **0 cloud requests while idle**

### Verified isolation (measured, not assumed)

| Test | Result |
|---|---|
| Read `~/.openclaw/workspace/main/MEMORY.md` | **BLOCKED** — "Path escapes sandbox root" |
| Read `~/.openclaw/openclaw.json` | **BLOCKED** |
| List `~/.openclaw/workspace` | **BLOCKED** |
| Write into `~/.openclaw/workspace/main/` | **BLOCKED** (no file created) |
| Shell escape via `exec` | **BLOCKED** — headless runs cannot get approval |
| Write inside own workspace | **SUCCESS** |
| macOS seatbelt profile (19 cases) | **ALL PASS** |

### Your existing setup — verified untouched
17 agents intact · gateway live on `:18789` · workspace linter clean ·
`qwen2.5-coder:32b` resident at 26.5 GB (never evicted) · memory free 84% ·
swap 15.0 GB (within the 6.2–14.2 GB ten-day range) · zero cloud requests
from the factory.

## 1.3 Bugs found and fixed in your existing setup

**1. `web_search` was completely broken** — every query returned
`provider_error: HTTP 404`.

*Root cause:* the Google plugin's `webSearch` block had no `model` key, so it
defaulted to `gemini-3.6-flash` — **a model that does not exist** in the
Google API. The plugin then fell back to the OpenAI-compat baseUrl, which
doesn't implement the `:generateContent` + `google_search` grounding endpoint.
Your API key was valid the whole time.

*Fix:* `model: gemini-2.5-flash`, `baseUrl: .../v1beta`,
`tools.web.search.provider: gemini`. Verified live — real results with
citations. **No restart needed.** Saved as skill `web-search-provider-404-fix`.

This mattered: the first research run failed *silently* and would have
produced a market report built on nothing.

**2. The factory profile was burning your shared Google key.** A new profile
auto-registers `heartbeat:main` and memory-core dreaming jobs that run against
the *same* key file as Polly. The log showed a **429 "exceeded your current
quota."** Fixed with `heartbeat.every: "0m"` (the supported route — cron
clients can't edit system-owned monitors) and
`plugins.entries.memory-core.config.dreaming.enabled: false` (disabling the job
alone doesn't stick; it re-registers on every start).

**3. The factory gateway inherited a 16 GB heap cap.** `gateway install` sizes
V8 at 50% of physical RAM with no per-profile option. Lowered to 4 GB in the
LaunchAgent argv.

## 1.4 The audit that changed the plan

The architecture spec was **audited against source**, not trusted. **4 real
errors found**, all corrected:

| Spec claimed | Reality |
|---|---|
| `modelPolicy` bounds RAM | It bounds *model selection*; only the Ollama service config bounds memory |
| Profile separation stops filesystem access | It doesn't — "workspace is the default cwd, **not a hard sandbox**" |
| Heartbeat `every` takes cron expressions | It takes duration strings; the right primitive is `openclaw automations create --agent --cron` |
| Separate profile = separate cloud budgets | Router budgets are an **in-memory Map**; the real provider quota is shared |

Plus 1 overstatement: adding a Factory view to Mission Control is ~2 files
(one worker handler + one widget), not a rewrite — the spec had proposed copying
the whole dashboard app instead.

## 1.5 Business research (independently verified)

Both research agents' summaries were **superseded** — the first run's metrics
were gathered while `web_search` was broken and it said so itself. I re-verified
the policy claims against official sources.

| Department | Verdict | Basis |
|---|---|---|
| **Fiverr** | ✅ **v1** | AI permitted in all categories; disclosure is *conditional*; 14–30d to revenue |
| Custom CRM | ⏸️ Later | Real margin, but 90–180d sales cycle, high-touch, Zoho/Airtable competition |
| Courses | ⏸️ Later | Passive upside, saturated, EU AI Act from Aug 2026 |
| Etsy | ⏸️ **Reframe** | Oct 22 2026 rules **ban bot-generated listings** — viable only human-in-the-loop |
| Game dev | ⛔ Defer | Median Q1-2026 Steam release earned **~$250** (n=7,478); only ~300 of ~20,000 games in 2025 cleared $1M |

**The two findings that matter most:**

1. **Etsy is not the win the Instagram video implies.** Its Oct 22, 2026 rules
   (five days ago) ban mass-automated listings, require "Designed by seller"
   classification, AI disclosure, an unedited product photo, and ban
   AI-generated patterns/recipes. Repeated violations → shop removal. There *is*
   a POD/digital-download exception to the photo rule, so a human-in-the-loop
   path survives — but it's an assistant, not an autonomous shop.

2. **Fiverr permits AI but penalizes bulk output.** "Generic, unmodified, or
   reused AI output" fails quality standards → suspension, earnings frozen up
   to 180 days. So 3–5 gigs customized per order, never 50 blasted from a
   template. Economics: flat **20%** commission, buyer pays separate ~5.5%,
   **14-day earnings clearance** (so 30-day revenue ≈ 45-day cash), price at
   gross = target ÷ 0.80.

## 1.6 Artifacts

| File | Lines | Contents |
|---|---|---|
| `projects/factory/DECISION.md` | 306 | The answer, the research synthesis, the 7 open decisions, Phase 0 results |
| `projects/factory/specs/architecture.md` | 279 | Technical spec: 4 isolation options scored, roster, delegation graph, cron, risk register |
| `projects/factory/specs/architecture-audit.md` | 49 | The audit — 4 errors + 1 overstatement |
| `projects/factory/specs/phase0-results.md` | 345 | Phase 0 spike: mechanism, probes, resource accounting, exec analysis, skills gap |
| `projects/factory/research/market-validation.md` | 107 | Market research with citations |
| `projects/factory/research/policy-verification.md` | 136 | Platform policies I verified myself |
| `projects/factory/.context/STATE.md` | 80 | Resumable project state |

Plus **6 new MEMORY.md entries** (3 decisions, 3 facts) and **2 reusable
skills**: `web-search-provider-404-fix`, `openclaw-new-profile-setup`.

---

# 2. What must happen to make it operational

## 2.1 Blocked on you — one decision

### Which department for v1?

**Recommended: Fiverr.** 3 gigs — social content packs, video subtitling, CSV
cleanup. AI-assisted and human-reviewed, output customized per order.
**30-day target:** $300 net (15 orders × $20 gross, after 20% fee).
**Kill criterion:** fewer than 2 orders in 30 days.

Rationale: fastest path to real revenue, most permissive AI policy, lowest
friction to test. And the v1 loop — *agent drafts, you review and post* —
needs **no shell at all**, which is the strongest isolation *and* the simplest
build, and it matches Fiverr's rule against unmodified bulk output.

## 2.2 The six remaining decisions

| # | Decision | Recommendation | Default |
|---|---|---|---|
| 1 | **v1 department** | Fiverr | Fiverr |
| 2 | **Isolation model** | Separate profile (done) | — |
| 3 | ~~Separate API key for the factory?~~ | **RESOLVED — not needed.** The factory now uses hosted Ollama Web Search on the `ollamapro` key, leaving Polly's Google quota untouched. Verified end-to-end: 0 Google calls from the factory. | Done |
| 4 | **Etsy: keep or drop?** | Drop for now; revisit if Fiverr works | Deferred |
| 5 | **`OLLAMA_MAX_LOADED_MODELS=1`?** | **Reconsider** — it would *reduce* your swap churn (15 GB now) by preventing a second model loading alongside the resident 32B. I left it alone because it changes Polly's behavior | Unchanged |
| 6 | **Factory dashboard** | Existing Mission Control, one new widget (~2 files) | Existing MC |
| 7 | **Business secrets storage** | SecretRefs in the factory profile's own store | SecretRefs |
| 8 | **Give the factory the `knowledge` skill?** | **No** — it indexes your personal vault with no per-caller scoping. See §2.4. | Not granted |

## 2.3 Phase 1 — staff the first department

**Status 2026-10-27: steps 1-4 done, step 6 drafted. Step 5 in progress.**

**Estimated: 1–2 days.**

1. **Separate API key** for the factory profile (decision #3) — add to
   `~/.openclaw-factory/secrets/`, reference via SecretRef. Do this *first*;
   it protects Polly's quota while you build.

   **RESOLVED — no longer needed.** The factory's `web_search` now runs on
   hosted Ollama Web Search (`ollamapro` key), verified end-to-end with 0
   Google calls from the factory. Polly's Google quota is untouched. Keep
   this step only for *platform* credentials (Etsy/Fiverr API keys), which are
   a different concern.
2. **Create the department agent** — `dept-fiverr` at
   `~/.openclaw-factory/workspace-dept-fiverr/`, workspace + agentDir, model
   `ollamapro/nemotron-3-super` with fallbacks to Gemini Flash then local 7B.
   Copy the isolation policy block from `factory-orchestrator`.
3. **Fix the skills gap** (see below).
4. **Create the workboard board** — `fiverr` (kind `tasks`) in the factory
   profile, plus a `factory-orchestrator` board (kind `sessions`) for
   decomposition.
5. **Write the v1 offer** — 3 gig descriptions, pricing at gross = target ÷
   0.80, and the disclosure language (disclose on request; keep an internal
   per-order AI-use record).
6. **Test the loop end-to-end** — agent drafts a gig + assets into its
   workspace; you read them in the factory workspace; you post.

### DONE so far (2026-10-27)

- **`dept-fiverr` agent** created at `~/.openclaw-factory/workspace-dept-fiverr`,
  isolation policy mirrored from the orchestrator, and **independently
  verified**: reads and writes outside its workspace are blocked with
  "Path escapes sandbox root", its own workspace is writable.
- **Workboard boards** `fiverr` (cards) and `factory-orchestrator` (sessions)
  seeded into the **factory's** store, with 3 launch cards.
- **Three v1 gig listings drafted** into `workspace-dept-fiverr/gigs/`:
  `01-social-content-pack.md`, `02-video-subtitling.md`, `03-data-cleanup.md`,
  plus `00-README.md` (index, pricing math, what Brett needs, open questions).
  191 lines total. Audited by `etc/audit-gigs.py` — all checks pass
  (required sections, pricing math, customization language, no bulk/template
  language, no off-platform solicitation, no placeholders).

> **Tool-routing gotcha — the workboard tools hit the MAIN profile.** The
> `workboard_*` tools run inside the `main` session, which is served by the
> main gateway. The factory gateway is a separate process, so those calls
> never reach it. The first attempt put the boards in *your* workboard. They
> were extracted, deleted from main, and re-seeded into the factory store;
> main is back to 15 boards with zero factory rows. **For factory-scoped
> plugin work, drive the factory gateway directly** —
> `etc/factory-wb.py` wraps this:
> ```bash
> export OPENCLAW_GATEWAY_PORT=18899
> export OPENCLAW_GATEWAY_TOKEN=<factory token>
> openclaw --profile factory workboard list
> ```
> The same applies to any per-profile plugin state (memory-core, memory-wiki).

### What still needs you

1. **Create the Fiverr account** — the agent will not log in or post.
2. **Review the 3 gig drafts** in `~/.openclaw-factory/workspace-dept-fiverr/gigs/`
   and post them yourself.
3. **Supply thumbnails** — there is no image generation available to the
   agent, and each gig file lists the specific images it needs. Thumbnails
   are the single biggest lever on click-through, so this is worth doing
   well.
4. **Two open questions the agent flagged honestly:**
   - Thumbnail effectiveness is unproven — it has no CTR data.
   - Pricing is a judgment call from the 0.80 net formula, not from observed
     competitor rates. Card `4c461202` exists to research that properly.

## 2.4 The skills gap (found today) — and why the obvious fix is wrong

`openclaw --profile factory skills list --agent factory-orchestrator` reports
**21 ready skills — all bundled.** The personal `~/.agents/skills` root (your
`knowledge` and `qmd` skills) is **invisible to the factory**.

Per `docs/tools/skills.md:43,130`, personal-agent skills are visible to
**"agents using the default state"** — and the factory uses state dir
`~/.openclaw-factory/`, so it isn't.

**But do not fix this with `skills.load.extraDirs`.** Checking the skill
directly: `~/.agents/skills/knowledge/SKILL.md` is a 4 KB document of `curl`
examples pointing at `127.0.0.1:4201` — a **launchd-managed shared service**
(`com.polly.knowledge-skill`) that indexes `/Volumes/polly-workspace/vault`,
**your personal vault**. It has no per-caller scoping; a `vault` search
returns personal notes by path. Adding `extraDirs` would hand every factory
agent read access to your personal vault, with no way to scope it.

**Recommendation: leave it as-is.** A Fiverr-content agent has no need for
your personal notes, and the risk of personal content surfacing in
customer-facing deliverables is real. Reaching the API also needs `exec`
(`curl` is not a default safe bin), and the factory's exec allowlist is empty
— so the containment is currently enforced by two independent layers.

If a department later needs retrieval, the right answer is a **separate
instance** of the knowledge service on its own port indexing business content
only — not a copied skill, not `extraDirs`.

Also note **workshop skills are per-agent**, so the two skills saved today are
available to `main` only. Copy them into the factory's shared root if needed.

## 2.5 Phase 2 — the rest of the machine

**Estimated: 2–3 days.** Only after v1 shows real demand.

- Remaining department agents, each with a scoped tools policy
- **Syntaxis Conductor domain packs** for factory workflows (`gig_fulfillment`,
  `product_launch`) — this is where your existing Conductor pays off: the model
  picks from a *declared* action menu and deterministic gates verify results,
  which is how you keep a small model from wandering
- `svc-factory-knowledge` — RAG over a factory-specific collection
- Orchestrator → department delegation exercised end-to-end
- Per-department cron (via `openclaw automations create --agent <dept> --cron
  "<expr>"`, **not** heartbeat)

## 2.6 Phase 3 — integrations and visibility

**Estimated: 2–4 days.**

- Real platform APIs (Etsy, Fiverr) where they exist
- **`/api/factory` handler in `polly-api-worker` + a Factory widget in the
  existing Mission Control** — ~2 files, and it means you see the business
  next to the personal system in one dashboard
- `svc-factory-conductor` wired to the department workflows
- Update cadence for the factory profile (recommend: manual monthly, test in
  factory first, then mirror Polly's schedule)

---

# 3. Risks carried forward

| Risk | Severity | Status |
|---|---|---|
| `exec` bypasses `fs.workspaceOnly` | **High if exec is granted** | Contained — allowlist is empty and v1 needs no shell. Re-verify before any allowlist entry. |
| Shared Google quota contention | Medium | **Open** — needs a separate key before Phase 1 |
| Cloud budgets shared with Polly | Medium | Mitigated — factory idle costs 0 requests; cap when it starts working |
| Etsy policy violation → shop removal | Medium | Avoided — Etsy deferred |
| Fiverr account suspension (unmodified bulk output) | Medium | Avoided — 3–5 gigs, customized per order |
| Local RAM eviction of your 32B | Low | Mitigated — model policy excludes 32B/72B; 4 GB heap cap; 0 local loads |
| Business agent writes to your workspace | **Critical** | **Mitigated and verified** — sandbox root blocks it; seatbelt harness 19/19 |

---

# 4. The one thing to read before building

**Read `specs/architecture-audit.md` first.** The spec's recommendation
survived scrutiny, but its *mechanisms* would have cost you time in Phase 1 —
the RAM guard was at the wrong layer, the filesystem claim was false, and the
cron mechanism wouldn't have worked.

And a process note worth carrying: **a probe must run under the policy it is
testing.** Two of the three isolation probes ran under the main profile's
policy (inheriting it), so they could read and write freely. Only probe v3,
run against the factory gateway's own endpoint, tested the real boundary. The
results doc says so explicitly, so nobody later mistakes the earlier runs for
proof.
