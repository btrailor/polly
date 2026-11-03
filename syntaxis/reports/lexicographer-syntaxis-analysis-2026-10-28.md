# Syntaxis Integration Analysis — The Lexicographer's Own Skill

**Date:** 2026-10-28
**Target:** the Lexicographer's Syntaxis-integration skill itself
**Author:** The Ward (main), with code-architect and infra-eng build lanes
**Status:** analysis complete; build in progress
**Related:** `specs/local-model-workflows.md` (Chain + Epitome draft), `reports/baseline-measurements-2026-10-26.md` (measured baseline)

---

## 1. Target

The request: a Lexicographer skill that runs a project, workflow, or codebase
through a Syntaxis integration analysis and then *builds* those integrations —
with scripts and local models at key points, minimal cloud usage, and Polly
Router as the routing spine so a fully-integrated process runs seamlessly
through chains of routinized tool calls and script runs.

The target for the first application is the skill itself: the Lexicographer
analyzing a project → building the Syntaxis integration for it → running it.

## 2. Census — the cost axis

Reproduced live on 2026-10-28 against the current tree via
`conductor/census_costs.py` (relocated out of `/tmp`, where it had been living):

```
INTERNAL INFERENCE (what the step's script costs):
  none         10
  embed        1
  generative   5
  TOTAL        16

steps costing NO generative model: 11 of 16
```

This matches the 2026-10-25 baseline exactly. The key structural fact:

> **11 of 16 live conductor actions require no generative model at all** — yet
> the orchestrator model is called after every one of them.

Which generative scripts let the *caller* choose the model:

| Script | `--model` flag? | Model source |
|---|---|---|
| `scene-dispatcher.py` | **no** | `GEN_MODEL = _cfg.get("generation_model", "muse-glimmer-30b")` |
| `revision-pipeline.py` | **no** | `OLLAMA_MODEL = "qwen2.5-coder:32b"` (hardcoded) |
| `worldbuild.py` | **no** | `GEN_MODEL = _cfg.get("generation_model", "qwen2.5-coder:32b")` |
| `idea-init.py` | **yes** | `--model` flag present |

**Consequence (D16):** a chain's per-step `tier` cannot control 3 of the 4
generative scripts, because the model is chosen *inside* the script. `tier` on
those steps is documentation, not control. This is a design constraint, not a
bug to be papered over.

## 3. Two blocking defects found and proven

Both were confirmed by execution, not by reading code.

### D10 — shell injection in the conductor (security)

`conductor.py` ActionExecutor.execute() substitutes params into a shell command
template with a naive `str.replace()`, then runs it with `shell=True`.

**Proof.** Replicating the exact substitution and shell execution with a param
value of `$(touch /tmp/d10_marker_test)` **created the marker file**. The
`story-idea` domain's `capture_idea` mitigation (`mktemp` + `--idea-file`) was
tested separately and **the marker file was still created** — the mitigation
does not close it, because substitution happens before the temp file is written
and the payload sits inside a double-quoted string.

Live free-text params exposed: `story-idea.capture_idea.idea`,
`story-idea.scaffold_project.title`, `loom.search_corpus.query`,
`loom.revise_scene.feedback`.

**Fix mechanism (validated before building):** substitute `{{param}}` with a
shell-variable reference and pass the value via the subprocess `env`. The shell
expands the variable *after* parsing, so `$(...)`, backticks, quotes and `;`
are never interpreted as syntax. Verified: with the payload
`$(touch /tmp/shell_probe_marker)"; echo PWNED; #`, the marker was **not**
created and the value arrived literally.

**Quoting subtlety (also validated):** existing manifests quote some params
(`--query "{{query}}"`) and not others (`--project {{project}}`). Substituting
`"${VAR}"` into an already-quoted slot yields `""${VAR}""`, which word-splits —
`printf "[%s]" "{{x}}"` with value `hello world` produced `[hello][world]`
instead of `[hello world]`. The fix must detect whether the placeholder is
already inside quotes and adapt.

**Why this blocks chain work:** a chain spec is a shell template by
construction, and chain specs are meant to be authored and shared. The raw
substitution becomes a supply-chain-shaped injection surface.

### D-RTR-1 — the router ignores an explicitly requested model (functional)

**Proof.** POST to `http://127.0.0.1:4200/v1/chat/completions` with
`"model":"qwen2.5:7b"` returned `"model":"qwen2.5-coder:32b"`.

**Root cause:** `src/router.ts` `buildChain()` never reads `body.model` for the
local path. `pickLocalModel()` selects purely from `complexity` +
`estimateChars()`. `grep -n "body.model" src/router.ts` returns nothing.

**Consequence:** a chain step that declares `tier: light` cannot be guaranteed
a light model. The whole "isolate inference" goal rests on this being fixed.

### D-RTR-2 — local failures leak to cloud (measured)

`llamacpp/muse-glimmer-30b` fails with `decode() failed: failed to process
speculative batch` at an **8.8% rate** (150 failures / 1706 dispatches in
`~/.openclaw/logs/polly-router.log`). Over the last 4000 completions, **984
were served by a cloud provider.**

**Mitigation:** a per-request `localOnly` flag that strips the cloud fallback
chain exactly as the existing `forcedTarget === 'LOCAL'` path does. Stronger
than the `syntaxis` mode, because it is per-step rather than per-session.

## 4. Architecture decision: Chain, not Conductor

| | Conductor | Chain |
|---|---|---|
| Who picks the next step | the model, every step | declared in the spec |
| Model calls | 6 per loom run | 2 (only the `infer` steps) |
| Model-free steps | still followed by an orchestrator call | no call at all |
| Adaptivity | high (re-plans mid-run) | low (fixed sequence) |

For the Lexicographer's workflow the steps *are* known in advance: census →
classify → analyse → build → verify → report. That is a chain. The conductor
remains the escape hatch for genuinely open-ended work, and a chain step may
hand back to it at a declared decision point.

**Measured saving** (from `reports/baseline-measurements-2026-10-26.md` §5d,
6-step loom run):

| | Current conductor | Chain + epitome |
|---|---|---|
| orchestrator model calls | 6 | **2** (−67%) |
| orchestrator prompt per step | 9,364 ch | 6,285 ch (−33%) |
| orchestrator tokens per run | ~14,226 | **~835** (−94%) |

The 5 genuinely inferential steps keep their own in-script model call — that is
the real work and is unchanged. What the chain removes is the orchestrator call
that followed every step, including the 11 model-free ones.

## 5. Proposed chain for the Lexicographer skill

The skill's own workflow, expressed as a chain. Step kinds per
`specs/local-model-workflows.md` §4.1.

| # | Step | Kind | Tier | Gates | Notes |
|---|---|---|---|---|---|
| 1 | `census_target` | script | — | `exit_zero` | `census_costs.py` + manifest walk |
| 2 | `codemap_scan` | script | — | `exit_zero` | codemap of the target codebase |
| 3 | `hook_scan` | script | — | `exit_zero` | pre-validation hooks over the target |
| 4 | `pack_inventory` | script | — | `exit_zero` | which packs/scaffolds apply |
| 5 | `classify_steps` | infer | light | — | map target steps → chain kinds + tiers |
| 6 | `write_spec` | script | — | `chain_spec_valid` | emit the chain JSON |
| 7 | `adversarial_review` | infer | medium | — | review the spec before it executes |
| 8 | `build_integration` | script | — | `exit_zero` | the actual code change |
| 9 | `verify` | script | — | `hook_validation` | run the target's own gates |
| 10 | `report` | infer | light | — | measured before/after |

**Model calls: 3** (steps 5, 7, 10). **Script steps: 7.** Under the conductor,
the same workflow would call the orchestrator after *every* step — 10 calls.

This is the concrete expression of the request: scripts and local models at key
points, with the model invoked only where a decision is genuinely needed.

## 6. Integration points used from the Syntaxis tool suite

| Tool | Role in this integration |
|---|---|
| Packs (Lexicon) | pack inventory tells the analysis which domain knowledge applies |
| Codemaps | target codebase summary so the model does not invent APIs |
| Pre-validation hooks | deterministic gates on the built integration |
| Confidence scoring | structural signal; extended to score only model-bearing steps |
| Scaffolds | the chain spec itself is a scaffoldable artifact |
| Context budgets | `epitome` becomes a new allocation category (ratio 0.10) |
| Conductor | retained as the open-ended escape hatch |
| **Chain** | the primary artifact of this work |
| **Epitome** | the model-ready delta between steps |

## 7. Measurement plan

The claim to verify is not "chains are cheaper" in the abstract. It is:

| Claim | How it is measured | Pass condition |
|---|---|---|
| A chain makes fewer model calls than the conductor | runner's per-step call count vs the conductor's | strictly fewer; exactly one call per `infer` step |
| No chain step reaches a cloud provider | completion provider in the router log | 100% local |
| The epitome shrinks the prompt | chars per step vs the conductor baseline | ≤ 6,285 ch for loom |
| Tier pinning actually controls the model | live curl + router log provider line | requested model id appears |
| D10 is closed | regression test with a `$(...)` payload | marker file NOT created |

## 8. Risks

| # | Risk | Severity | Mitigation |
|---|---|---|---|
| R1 | Chain specs execute shell commands and are meant to be shared | **High** | D10 fix lands first; human review gate via `adversarial-audit` before a spec executes |
| R2 | `tier` on a script step is decorative (D16) | Medium | Report the model a step will *actually* use; do not claim control we do not have |
| R3 | llamacpp 8.8% failure rate pushes runs to cloud | Medium | `localOnly: true` on every infer step — it errors instead of escalating |
| R4 | Epitomization drops context the model needed | Medium | Epitome keeps artifact *pointers*, not just diffs; A/B against the existing `run-ab-validation.js` harness |
| R5 | A fixed chain is less adaptive than a live orchestrator | Medium | Keep the conductor as the escape hatch; allow a `branch` step to hand back |
| R6 | Router change breaks existing behaviour | Medium | 302-test baseline must stay green; new tests added; live curl verification |
| R7 | Scope creep into a 9th SPEC tool | Low | `SPEC.md` deliberately not edited; draft into `specs/` pending review |

## 9. Open questions for Brett

These are inherited from `specs/local-model-workflows.md` §10 and remain open;
the build does not depend on the answers.

1. **Naming.** "Chain" + "Epitome", or match the existing register ("Flows" /
   "Digests")?
2. **New tool or conductor capability?** A chain is arguably a conductor
   capability rather than a 9th tool. Recommendation: conductor capability
   first — ship inside §9, promote to a tool section only if it earns its own
   lifecycle.
3. **Human gating.** Should chain specs go through the same human-gated
   promotion path as pack entries? Recommendation: **yes, mandatory** — a chain
   executes shell commands.
4. **Default tier policy.** When a step declares no tier: `light` (cheap, may
   fail) or inherit the chain's `defaultModel`?
5. **Do we add `--model` to the three generative scripts?** ~4 small edits to
   files the-writer owns, and it is the only way per-step tiering is real.
6. **Should the router learn the 4 unregistered local models?** A separate
   card; the tier table here deliberately covers only the RAM-safe set.

## 10. MEASURED RESULTS (2026-10-28, live)

The analysis above was a hypothesis. Here is what was measured.

### A/B through the same router

Both paths were pointed at `http://127.0.0.1:4200` so model calls were counted
identically (the conductor defaults to Ollama directly, which would have made
the comparison meaningless).

| | Conductor | Chain |
|---|---|---|
| steps executed | 4 | 6 |
| **model calls** | **4** | **1** |
| model served | qwen2.5-coder:32b | qwen2.5:7b (light tier) |
| prompt volume | 5,802 ch system prompt per step | ~2,422 ch total |

**Model calls: 4 → 1 for a longer workflow.** The chain is not merely cheaper
per step — it made *fewer calls while doing more work*, because the 5
model-free steps no longer trigger an orchestrator call.

### Defects closed

| Defect | Before | After | Evidence |
|---|---|---|---|
| **D10** shell injection | `$(touch …)` param value EXECUTED | marker NOT created | `conductor/test_d10_injection.py` — 4 payload classes, all PASS |
| **D-RTR-1** model pin ignored | asked `qwen2.5:7b`, got `qwen2.5-coder:32b` | asked `qwen2.5:7b`, got `qwen2.5:7b` | live curl; router log `provider=ollama/qwen2.5:7b` |
| **D-RTR-2** cloud leak | 984/4000 completions served by cloud | chain steps are local-only | `chain_runner_test.py` — served by LOCAL provider |

### Regression status

- Polly Router: **312 tests pass** (302 baseline + 10 new), `tsc --noEmit` clean.
- D10 regression: **all checks pass**.
- Chain runner verification: **18 checks pass** (dry-run = 0 model calls; live
  = exactly 1 per infer step; local-only; epitome excludes raw bodies).
- `SPEC.md` mtime unchanged (`Sep 14 18:51`) — deliberately not edited.
- Conductor intact: `--list-domains` and `--dry-run` both work.

### What this did NOT change

- **D16 stands.** 3 of the 4 generative scripts (`scene-dispatcher.py`,
  `revision-pipeline.py`, `worldbuild.py`) still hardcode their model. A chain's
  `tier` on those steps remains documentation, not control. The `idea-init.py`
  `--model` flag is the only override that exists.
- **The llamacpp 8.8% `decode() failed` rate is unfixed.** `localOnly` stops it
  leaking to cloud, but the underlying failure remains.
- **Brett's 8 open questions are unanswered.** The naming question, the
  new-tool-vs-conductor-capability question, and the human-gating question are
  all still open, and they should be answered before the chain format hardens.

## 11. What shipped

- **Skill:** `~/.openclaw/skills/the-lexicographer-syntaxis-integration/SKILL.md`
  (registered for the-lexicographer in `openclaw.json`)
- **Chain runner:** `conductor/chain_runner.py`
- **Chain specs:** `conductor/chains/syntaxis-self-audit.chain.json`,
  `conductor/chains/story-idea-capture.chain.json`
- **D10 fix:** `conductor.py` — `substitute_params_safely()`
- **Regression tests:** `conductor/test_d10_injection.py`,
  `conductor/chain_runner_test.py`
- **Census tool:** `conductor/census_costs.py` (relocated from `/tmp`)
- **Router tier contract:** `src/types.ts`, `src/router.ts`, `src/server.ts`,
  `tests/router-tier.test.ts` in `~/.openclaw/workspace/polly-router/`
- **Contract doc:** `projects/syntaxis/specs/router-tier-contract.md`
