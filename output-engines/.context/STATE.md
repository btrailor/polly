# Output Engines — Project State

> Created: 2026-08-02
> Last updated: 2026-08-02 23:15 EDT
> Status: Audit complete, cards created, ready for execution

## What this project is

A meta-project covering all of Brett's output engines — the systems that produce things (decks, fiction, art, covers, reports, business briefs) — and the feedback loops that should make them get better over time. The core diagnosis from the 2026-08-02 audit: **every engine produces, none of them improve.** The feedback loop breaks at the human gate in every case.

## Engines audited

| Engine | Maturity | Score | Audit file |
|--------|---------|-------|------------|
| Presentation Engine | Shipped real decks, no feedback loop | 7/10 | `audits/engine-audit-presentation-sensibility.md` |
| Image-Creator Sensibility System | 7 sensibilities, deterministic SVG, no technique growth | 7/10 | `audits/engine-audit-presentation-sensibility.md` |
| The Loom | 20 daily drafts, 22 unreviewed craft lessons, coder model | 6/10 | `audits/engine-audit-the-loom.md` |
| Cron/Synthesis Layer | 42 jobs, 6 erroring, insights carried forward without closure | 5/10 | `audits/engine-audit-cron-dreaming.md` |
| Dreaming System | 99 nights, 7,444 staged candidates, 0 promoted | 3/10 | `audits/engine-audit-cron-dreaming.md` |
| Lexicon/Syntaxis | 14 live moves, 1 promoted, scorer uncalibrated | 6/10 | `audits/engine-audit-lexicon-syntaxis.md` |
| BAD Framework | Never fired, waiting on candidate selection | 4/10 | `audits/engine-audit-bad-fourpillar.md` |
| 4-Pillar Model | Concept only, no metrics, no owner | 2/10 | `audits/engine-audit-bad-fourpillar.md` |
| Mission Control | Next.js + Cloudflare Worker, half mock, blocked on auth | 5/10 | `audits/engine-audit-mission-control.md` |

All audit files: `~/.openclaw/workspace/audits/engine-audit-*.md`

## Core diagnosis

The feedback loop breaks in different places per engine, but the pattern is universal:

| Engine | Generates? | Reviews? | Decides? | Acts? | Feeds back? |
|--------|-----------|---------|---------|-------|-------------|
| Presentation | ✅ | ❌ | ❌ | ❌ | ❌ |
| Sensibility | ✅ | ❌ | ❌ | ❌ | ❌ |
| Loom | ✅ | ✅ | ❌ (22 pending) | ❌ | ❌ |
| Cron | ✅ | ✅ | ❌ (carried forward) | ❌ | ❌ |
| Dreaming | ✅ | ✅ | ❌ (0 promoted) | ❌ | ❌ |
| Lexicon | ✅ | ✅ | ✅ (1 promoted!) | ✅ | ⚠️ (uncalibrated) |
| BAD | ❌ | ❌ | ❌ | ❌ | ❌ |
| 4-Pillar | ❌ | ❌ | ❌ | ❌ | ❌ |

**Lexicon is the closest to a working technique-growth loop.** It has the full cycle but needs scheduled growth, scorer calibration, and more than one promotion.

## Key insight: Mission Control as the nervous system

Mission Control is not a separate engine — it's the mechanism that surfaces all human-gate items in one place. Every action on the dashboard is a technique-growth event for some engine. The dashboard should be a **decision queue**, not a status board.

**Critical path:** Fix Gateway auth → Build Loom approve flow end-to-end → Replicate pattern across other queues.

## Workboard cards created (2026-08-02)

| # | Card ID | Title | Priority | Dependencies |
|---|---------|-------|----------|-------------|
| 1 | `fe4568cf` | Fix Mission Control Gateway auth | urgent | none — unblocks #3 |
| 2 | `26e1dbbb` | Close Loom craft-lesson loop — approve 22 pending | high | none — unblocks #6 |
| 3 | `c75e9226` | Build Loom craft-lesson approve flow in Mission Control | high | depends on #1 |
| 4 | `aa753e89` | Run BAD canvas against top 3 candidates | high | none |
| 5 | `77c4bfee` | Wire Lexicon scheduled growth + structural scorer calibration | normal | none |
| 6 | `7030fdf1` | Cross-engine: Lexicon → Sensibility → Loom cover pipeline | normal | depends on #2 |
| 7 | `490e450c` | Instrument Presentation Engine feedback loop (4-Pillar pillar 4) | normal | none |
| 8 | `4667d558` | Triage and fix 6 erroring cron jobs | normal | none |

## Recommended execution order for tomorrow

1. **Card #2** — Close Loom craft-lesson loop (fastest existing technique-growth win, ~30 min human session)
2. **Card #1** — Fix Mission Control Gateway auth (unblocks dashboard work)
3. **Card #4** — Run BAD canvas against top 3 candidates (first time the framework fires)
4. **Card #8** — Triage cron failures (stop the bleeding)
5. **Card #5** — Wire Lexicon scheduled growth (closest loop to fully working)
6. **Card #3** — Build Loom approve flow in Mission Control (first dashboard decision-queue proof)
7. **Card #7** — Instrument Presentation feedback loop (first 4-Pillar operationalization)
8. **Card #6** — Cross-engine cover pipeline (proves engines can compose, longest timeline)

## Brett's additional context from tonight's session

- Loom should interact with Design Engine for book covers/illustrations
- NOT through traditional LLM image generation — through the procedural SVG sensibility path, like flyers but more elevated
- Each generator should grow together — technique growth in engines has never worked
- Mission Control should provide a dynamic window into "what needs human interaction"
- Moving forward on human-gate items is exactly how output is made quality and consistent

## Open questions

- Should the 4-Pillar Model be operationalized as a skill, an agent procedure, or kept as personal ritual? (Currently concept only, 2/10)
- Which model should replace `qwen2.5-coder:32b` for Loom creative prose? (Current model is a coder doing fiction)
- Should Mission Control move from static export to SSR/ISR to support write-back actions?
- What auth mechanism does the Gateway `/tools/invoke` endpoint actually support? (Needs investigation in card #1)