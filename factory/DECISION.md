# AI Factory — Decision Document

**For:** Brett Gershon · **Date:** 2026-10-27 · **Status:** ready for your decision

Your question was: *"How do I build this in OpenClaw without overtaking my current
setup? Do we need clear bifurcation, or can it integrate non-disruptively?"*

**Short answer: bifurcate at the process level, integrate at the reuse level.**
A separate OpenClaw profile for the business (`~/.openclaw-factory/`), while
reusing your existing Mission Control, Syntaxis Conductor, and Workboard as
shared infrastructure. This gets you a real wall against the business agents
without rebuilding anything you've already built.

---

## 1. What "not impacting my setup" actually means

The instinct is "keep the files separate." But files are the *easy* part. The
things that would actually hurt your existing system are:

| Shared resource | Current state | Real risk |
|---|---|---|
| **Local model RAM** | `qwen2.5-coder:32b` resident at **26.5 GB** on a **64 GB** box | A second 31B+ load evicts your resident model → your existing agents crawl or die |
| **Cloud rate limits** | Polly-Router budgets: groq 100, deepseek 50, openrouter 200, google 1500, kimi 300, glm 300, qwen 300/day — **all shared** | The factory burns them and your existing agents start failing |
| **Filesystem** | Agent workspaces are the default cwd, **not a sandbox** | A factory agent can read/write anywhere on the host via absolute paths |
| **Cron slots** | ~20 active jobs already | Factory jobs compete and delay your maintenance jobs |
| **Credentials** | Only 3 team-scoped secrets, but "SecretRefs are not a process boundary" | Business agent reads your NAS password / CF tokens |
| **Your attention** | You are the routing layer for everything | A 5-department business generates far more decisions than you have hours |

**Your existing setup is the good stuff.** The isolation plan below is designed
so that a factory agent having a bad day costs the business zero, and costs
Polly zero.

---

## 2. The recommendation: separate profile, shared infrastructure

```
~/.openclaw/                    YOUR SETUP (untouched)
├── workspace/                  main + Polly agents, vault, projects
├── polly-mission-control/      dashboard
├── polly-router/               model router
├── plugins/workboard/          workboard sqlite
└── projects/factory/           ← the spec (this dir)

~/.openclaw-factory/            THE BUSINESS (new, isolated)
├── openclaw.json               own config
├── workspace/                  factory agents
├── agents/<id>/agent/          own auth, models, sessions
├── plugins/workboard/          own boards
└── ...                         own cron, own gateway port
```

**What the profile wall actually gives you** (verified against the docs and by
running the CLI):

| Isolated | Not isolated |
|---|---|
| Config, workspace, agentDir, session store | **Host RAM** (Ollama is one shared system service) |
| Cron / automations | **Host filesystem** (unless you add sandboxing) |
| Workboard boards + all plugin state | **Provider-side quotas** (same Google/OpenRouter account) |
| Auth profiles, model registry | **Your attention** |

So: **the profile prevents a factory agent from corrupting your config, cron,
sessions, or workboard.** It does *not* by itself stop it from reading your
files or from eating your RAM. Those two need their own guards — covered in §4.

### Why not the alternatives

| Option | Why not |
|---|---|
| **Same gateway, sibling agents** | Cheap, but a factory agent shares your cron pool, your Workboard, your router budgets, your RAM, and can read your whole filesystem. Your "zero impact" requirement fails on 4 of 6 resources. |
| **Same gateway, sandboxed agents** | **Docker and Podman are not installed on this Mac.** Only the SSH backend (to your NAS) is available, and it isolates *filesystem only* — not RAM, not budgets. Good as a later hardening layer, not a foundation. |
| **Separate profile (recommended)** | Strongest wall available without a second machine. Costs: a second gateway process, a second config to maintain, and you need to remember to update both. |
| **Separate machine** | Cleanest isolation, but adds hardware cost and a network hop. Worth considering later if the business actually makes money. |

**The honest cost of this choice:** two OpenClaw installs to update, two
dashboards to look at, and duplicated configuration. That's the price of the
guarantee. If you later find the factory is a bust, you delete
`~/.openclaw-factory/` and nothing else changes.

---

## 3. Reuse, not rebuild

You already built the hard parts. The factory should rent them:

| Asset | How the factory uses it | Cost |
|---|---|---|
| **Polly Mission Control** (Next.js 16, 12 widgets, live `/api/*` worker) | Add one `/api/factory` handler to the existing Cloudflare Worker + one "Factory" widget | **~2 files.** Not a rewrite, not a second dashboard |
| **Syntaxis Conductor** (constrained action space, deterministic gates) | New domain packs for factory workflows (e.g. `product_launch`, `gig_fulfillment`) | New manifest + gates, no core changes |
| **Workboard** (15 boards, cards/claims/heartbeats/proof) | One board per department in the factory profile | Config only |
| **Polly-Router** | Give the factory its own router instance with its own counters | Small config |
| **the-knowledge-skill** | Point at a read-only view of your vault | Config only |

The **Conductor is the underrated asset here.** It's exactly the right tool for
"an agent that keeps departments running": the model picks from a *declared*
action menu, the conductor executes and applies *deterministic* gates. That's
how you keep a 7B–32B model from wandering. You've already proven it works.

---

## 4. The two guards the profile doesn't give you

### Guard A — RAM (the one that will actually bite)

Your Ollama has `OLLAMA_MAX_LOADED_MODELS` **unset** (defaults to 3) and
`OLLAMA_KEEP_ALIVE=1h`. The 32B is 26.5 GB resident; the 72B is 47.4 GB. On
64 GB, one 72B load alone nearly fills the box.

Three layers:
1. **Selection:** `agents.entries.<id>.modelPolicy.allow` on factory agents
   excludes `ollama-32b/*` and `ollama-72b/*`. (Verified real — per-agent
   allowlist, and it blocks selection before any reply is generated.)
2. **Residency:** set `OLLAMA_MAX_LOADED_MODELS=1` on the Ollama launch agent.
   **This is the guard that actually protects your resident 32B** — the
   selection policy doesn't bound memory, only the service config does.
3. **Preference:** factory agents default to cloud models
   (`ollamapro/*`, `google/gemini-2.5-flash`), with local 7B as the only
   local fallback.

> **Note:** layer 2 changes behaviour for your *existing* Polly workloads
> too. That's deliberate — but it's your call, and I'd measure it before
> flipping it.

### Guard B — filesystem

Docs are explicit: *"Each agent's workspace is the default cwd, not a hard
sandbox. Absolute paths can reach other host locations unless sandboxing is
enabled."*

So a factory agent **can** read `~/.openclaw/workspace/STATE.md` and your
secret files today. The fix, in increasing order of strength:
1. Factory agents get **no** `exec`/`read` access outside their own root
   (tool deny + path discipline in their `AGENTS.md`).
2. `sandbox.workspaceAccess: "none"` with the **SSH backend to your NAS** —
   gives a real filesystem boundary without needing Docker.
3. Keep business credentials in the factory profile's own secret store only.

---

## 5. The business side — what the research actually found

I verified the platform policies myself against official sources. Two findings
change the picture materially:

### Etsy is not the win it looks like

Etsy's rules (effective **Oct 22, 2026**) — 5 days ago:
- **Bot-generated listings are banned.** Mass-automated creation without
  individual human prompting and curation is prohibited.
- Must be classified **"Designed by seller"**, not "Made by seller".
- Must **disclose AI use** in the description.
- Must include **≥1 unedited photo of the real product**.
- **AI-generated functional guides banned** (patterns, recipes, instructions).
- Repeated violations → **shop removal**.

There *is* an exception to the unedited-photo rule for POD/digital-download/
made-to-order goods, so a path survives. But the shape changes: **the Etsy
department becomes a human-in-the-loop design assistant, not an autonomous
shop.** The Instagram video shows agents replacing the seller. Etsy policy
requires a human in the loop. That's a material difference in cost and
ceiling.

### Fiverr is the better v1 — with a sharp edge

Fiverr explicitly **permits AI in all service categories**, and disclosure is
*conditional* (only if the client asks, or states a "no AI" preference). Most
permissive of the three platforms.

**The edge:** Fiverr penalizes *"generic, unmodified, or reused AI output."*
Account suspension for "trust breach" — order cancellation, refunds, permanent
ban, earnings frozen **up to 180 days**. Also: location inconsistencies, and
off-platform solicitation.

So the v1 must be **3–5 gigs, not 50**, each positioned as AI-assisted +
human-reviewed, with output **customized per order**. A gig-spamming bot is a
suspension strategy.

**Economics:** flat **20%** commission, no tiered reduction. Buyer pays a
separate ~5.5% fee. **14-day earnings clearance** (7 for Top Rated) — so a
30-day revenue target is ~45-day cash. Price at gross = target ÷ 0.80.
The **EU AI Act applies from Aug 2, 2026** (disclosure for deepfakes and
AI-generated text on public-interest matters — relevant to courses).

### Game dev: confirmed weak, with numbers

Q1 2026 Steam releases (n=7,478): **median revenue ≈ $250**, average ≈ $110k
(skewed by a few hits). Only ~300 of ~20,000 games released in 2025 cleared $1M.
Median 2025 indie revenue $347 — a **44% five-year decline**. It's a lottery
ticket, not a department.

### Verdicts

| Department | Verdict | Why |
|---|---|---|
| **Fiverr** | ✅ **v1** | Most permissive policy, fastest to revenue (14–30d), cheapest to test |
| **Software (CRM)** | ⏸️ Later | Real margin and stickiness, but 90–180 day sales cycle, high-touch, and incumbents (Zoho/Airtable) |
| **Courses** | ⏸️ Later | Passive upside, but saturated and needs your credibility |
| **Etsy** | ⏸️ Reframe | Only viable human-in-the-loop; not an autonomous shop |
| **Game dev** | ⛔ Defer | Median $250/release |

### Proposed v1

**3 gigs** (not 50), each "AI-assisted, human-reviewed":
1. Social media content packs for small businesses
2. Short-form video subtitling/clipping
3. CSV/Excel data cleanup and formatting

**30-day target:** $300 net (15 orders × $20 gross). **Kill criterion:** fewer
than 2 orders in 30 days → stop. Those kill criteria are already written into
the research doc so the agents have explicit stop rules.

---

## 6. What I fixed along the way

**Your `web_search` was completely broken** — every query returned
`provider_error: HTTP 404`. Root cause: the Google plugin had no `model` set, so
it defaulted to `gemini-3.6-flash`, **a model that doesn't exist**, then fell
back to an OpenAI-compat endpoint that 404s. Your API key was fine the whole
time.

Fixed in `~/.openclaw/openclaw.json` (backup taken first, apiKey secretRef
preserved): `model: gemini-2.5-flash`, `baseUrl: .../v1beta`,
`tools.web.search.provider: gemini`. Verified live — it now returns real
results with citations. **No restart needed.** Saved as a reusable skill.

This mattered: the first research run failed silently because of it, and I'd
have handed you a market report built on nothing.

---

## 7. Decisions I need from you

| # | Decision | My recommendation | Default if you don't say |
|---|---|---|---|
| 1 | **Which department for v1?** | Fiverr | Fiverr |
| 2 | **Separate profile, or same gateway?** | Separate profile (`~/.openclaw-factory/`) | Separate profile |
| 3 | **Allow `OLLAMA_MAX_LOADED_MODELS=1`?** (affects existing Polly too) | Yes — it's the only real RAM guard | Test first, don't flip blind |
| 4 | **Sandbox the factory filesystem?** | Yes, via SSH backend to the NAS | Defer to Phase 1, document the gap in Phase 0 |
| 5 | **Factory in the existing Mission Control, or its own dashboard?** | Existing MC, one new widget | Existing MC |
| 6 | **Budget: separate provider accounts for the business?** | Yes if you can — same account means shared quota | Same account, conservative ceilings |
| 7 | **Do you personally keep the Etsy shop** (human creative input) or drop it? | Drop it for now; revisit if Fiverr works | Deferred |

---

## 8. What happens next

**Phase 0 — zero-risk spike** (~2 hours, touches nothing of yours):
- Create `~/.openclaw-factory/` via `openclaw --profile factory`
- Add one `factory-orchestrator` agent with `modelPolicy.allow` excluding local 32B/72B
- **Test** whether it can read `~/.openclaw/workspace/STATE.md` (it probably can — I want that measured, not assumed)
- Run one orchestrator turn and **measure** the RAM delta against your resident 32B
- Exit: your existing agents keep running unchanged, and you have real numbers

If Phase 0 shows the isolation is too leaky or the RAM impact too high, we stop
and you've lost an afternoon, not a system.

**Phase 1** — orchestrator + knowledge service, `modelPolicy` locked, first
workboard board, Fiverr gig templates.
**Phase 2** — department agents + Conductor domain packs + per-department boards.
**Phase 3** — real platform integrations (Etsy/Fiverr APIs), production cron.

---

## 8b. Phase 0 result — ✅ PASSED (2026-10-27)

Phase 0 was run and **every exit criterion met**. Details in
`specs/phase0-results.md`.

| Test | Result |
|---|---|
| Read `~/.openclaw/workspace/main/MEMORY.md` | **BLOCKED** — "Path escapes sandbox root" |
| Read `~/.openclaw/openclaw.json` | **BLOCKED** |
| List `~/.openclaw/workspace` | **BLOCKED** |
| Write into `~/.openclaw/workspace/main/` | **BLOCKED** (no file created) |
| Write inside own workspace | **SUCCESS** |
| Your 17 agents / gateway / linter | **Untouched** — live, clean |
| RAM | **Zero impact** — no new local model; 32B still resident at 26.5 GB |

**The mechanism that works:** `tools.fs.workspaceOnly: true` creates a real
sandbox root. It's enforced by the tool layer, not by instructions the agent
might ignore. Paired with `exec.security: allowlist` + `ask: on-miss`, the
factory agent also can't shell out to escape.

**What Phase 0 does NOT yet cover:** the factory gateway is a manual daemon
(not reboot-safe), its `exec` allowlist is empty (so it can't run shell
commands yet), and only one agent exists. Those are Phase 1.

---

## Appendix — artifacts

| File | What's in it |
|---|---|
| `projects/factory/specs/architecture.md` | Full technical spec (279 lines): 4 isolation options scored, roster, delegation graph, cron, contention budget, risk register, phased build |
| `projects/factory/specs/architecture-audit.md` | My audit of the spec against source — **found 4 real errors** (RAM guard at wrong layer, false filesystem-isolation claim, heartbeat-cron misuse, cloud-budget overstatement) and 1 overstatement (Mission Control cost) |
| `projects/factory/specs/phase0-results.md` | Phase 0 spike results — isolation proven, with the exact config that works and the setup traps hit |
| `projects/factory/research/market-validation.md` | Market research with citations (107 lines) |
| `projects/factory/research/policy-verification.md` | Platform policies I verified myself, incl. the POD exception and the 14-day Fiverr clearance |
| `projects/factory/.context/STATE.md` | Project state for resumption |

**Read the audit before building.** The spec is directionally right and its
recommendation survived scrutiny, but its *mechanisms* would have cost you
time in Phase 1.
