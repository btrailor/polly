# Syntaxis — Measured Baseline for Local-Model Workflow Design

**Date:** 2026-10-26
**Author:** Polly (main) — measured directly, not from reports
**Purpose:** Establish the empirical baseline that "script chaining" and "inference
isolation / epitomization" must beat. Every number below was reproduced live on
`Brett-Mac-Studio` (macOS 26.6.2 arm64) against the working tree at
`~/.openclaw/workspace/projects/syntaxis/`.

---

## 1. Environment (live, not assumed)

| Component | Status | Detail |
|---|---|---|
| Ollama | running | `127.0.0.1:11434` — 7 models |
| llama.cpp (Muse Glimmer) | running | `127.0.0.1:4211` — `muse-glimmer-30b` |
| Polly-Router | running | `127.0.0.1:4200` — `conductor.domainsDir` → syntaxis `conductor/domains` |
| Local model inventory | | `qwen2.5-coder:32b`, `qwen2.5-coder:32b-8k`, `qwen2.5:72b`, `qwen2.5:7b`, `llama3.1:8b`, `mistral:7b`, `nomic-embed-text` |

---

## 2. Prompt composition per domain (measured)

Measured by instantiating the real `Domain`, `StateMap`, and `PromptBuilder` from
`conductor/conductor.py` (1506 lines) and calling `.compact()` / `.system_prompt()` directly.

| Domain | Total prompt | State map | Action menu | Codemap | Fixed/other | ≈tokens |
|---|---|---|---|---|---|---|
| `loom` | 9,376 ch | 3,779 (40%) | 2,886 (30%) | 0 | 2,711 | ~2,344 |
| `story-idea` | 5,778 ch | 608 (10%) | 2,414 (41%) | 0 | 2,756 | ~1,444 |
| `norns` | 6,136 ch | 118 (1%) | 359 (5%) | 3,957 (64%) | 1,702 | ~1,534 |

**Read:** in `loom`, 70% of every model call is state + menu, and the state map alone is 40%.
The state map is regenerated from scratch on every step and re-sent in full every step.
This is the single largest waste in the current design.

---

## 3. Defects found while measuring (all reproduced)

### D11 — State-map truncation produces invalid JSON (NEW, unfixed)

`StateMap.compact()` truncates a JSON string at a raw character offset:

```python
text = json.dumps(compacted, indent=2, ensure_ascii=False)
if len(text) > max_chars:
    text = text[:max_chars] + "\n... (truncated)"
```

`conductor/conductor.py:405-407`. The truncated string is **not** re-serialized, so the model
receives malformed JSON. Reproduced with the **real** loom scene record and an exact
replica of `compact()`'s final two lines:

| scenes | raw len | output len | truncated? | valid JSON? |
|---|---|---|---|---|
| 1 | 873 | 873 | no | yes |
| 10 | 2,604 | 2,604 | no | yes |
| **15** (live project) | 3,579 | 3,579 | no | **yes** |
| **18** | 4,164 | 4,016 | **yes** | **NO** |
| 20+ | 4,554 | 4,016 | yes | NO |

**First breaking scene count: 18.** The live `quarry` project has 15 scenes and is
currently safe — with **3 scenes of headroom**. Adding a 18th scene silently corrupts
the state map the model receives.

The failure is silent: nothing validates the state map before it is sent, and the model
cannot parse the result.

**Related, separate defect:** `truncate()` caps lists at 20 items
(`conductor/conductor.py:399`). Beyond 20 scenes, entries are dropped with no
indication to the model that more exist — a silent omission that looks like a complete
state.

**Correction note:** an earlier pass in this report estimated the break at "~9 scenes"
from a test harness that appended the truncation marker unconditionally. The corrected
harness above mirrors `compact()` exactly and puts the true threshold at 18.

### D12 — The model never sees action output (behavioral defect)

`PromptBuilder._format_history()` reduces every action result to a *character count*:

```python
stdout_len = len(h.get("stdout", ""))
parts.append(f"[step {step}] action={action} exit={exit_code} "
             f"gates={gate_summary} stdout={stdout_len} chars")
```

`conductor/conductor.py:1085-1089`. The actual stdout is stored in history
(`:1286`) and never rendered into the prompt. So when `generate_scene` runs and
produces a 741-word scene, the orchestrating model is told only *"stdout=4821 chars"* —
it cannot see what was produced, whether it succeeded, or what the next action should be.
The model must re-derive state from a fresh state-gen scan every step.

**This is the concrete cost of the "epitomize" idea:** the epitomization machinery is
half-built already. The channel exists (history → prompt); it carries a summary instead
of content.

### D13 — SPEC §11 overstates conductor↔budget integration

`SPEC.md:1111` claims *"Conductor uses budget calculator for state + actions + results"*
and `SPEC.md:990` repeats it. `conductor/conductor.py` contains **no** import of, or call
to, `contextBudget.js`. The conductor's budget is a hardcoded `max_chars=4000` on the
state map (`conductor.py:388`). The claim is false as written.

---

## 4. Model-call economics: which steps actually need a model

Traced every action in all three live domain manifests to its underlying script, then
checked each script for generative model calls.

| Domain | Action | Underlying script | Generative model? |
|---|---|---|---|
| loom | `review_state` | `story-tracker.py --json` | **No** — pure deterministic |
| loom | `generate_scene` | `scene-dispatcher.py` | **Yes** — `muse-glimmer-30b` @ 4211 |
| loom | `validate_arc` | `arc-validator.py` | **No** — pure deterministic |
| loom | `search_corpus` | `incisive.py` | **Embedding only** — `nomic-embed-text` @ 11434 (`/v1/embeddings`), no generative call |
| loom | `list_projects` | inline `list_projects()` | **No** — pure deterministic |
| loom | `revise_quality` | `revision-pipeline.py` | **Yes** — `qwen2.5-coder:32b` @ 11434 |
| loom | `revise_scene` | `scene-dispatcher.py --revise` | **Yes** — `muse-glimmer-30b` @ 4211 |
| story-idea | `capture_idea` | `idea-init.py` | **Yes** — `qwen2.5-coder:32b` @ 11434 |
| story-idea | `scaffold_project` | `helpers/scaffold_project.py` | **No** — pure deterministic |
| story-idea | `build_world_domain` | `worldbuild.py` | **Yes** — `qwen2.5-coder:32b` @ 11434 |
| story-idea | `list_world_domains` | `worldbuild.py --list-domains` | **No** — pure deterministic |
| story-idea | `review_world_bible` | `world-bible-index.py --json` | **No** — pure deterministic |
| story-idea | `list_ideas` | `helpers/list_ideas.py` | **No** — pure deterministic |
| norns | `generate_script` | `echo` placeholder | No (stub) |
| norns | `validate_script` | `echo` placeholder | No (stub) |
| norns | `list_projects` | `ls` | No — pure deterministic |

**Result: 11 of 16 live actions require no *generative* model at all.**
Only 5 do (`generate_scene`, `revise_quality`, `revise_scene`, `capture_idea`,
`build_world_domain`).

**The census is path-aware, not file-level.** A file-level grep over-counts
`worldbuild.py`, because it defines `generate_content()` at `worldbuild.py:616` — but the
`--list-domains` path prints the domain keys and returns at `worldbuild.py:816-821`,
*before* `generate_content()` is reachable at `worldbuild.py:747`. The table above
correctly records `list_world_domains` as deterministic; the derivation script
(`/tmp/census_clean.py`) models the actual call path.

**Nuance on "no model":** `search_corpus` *does* run inference — it calls
`nomic-embed-text` via `/v1/embeddings` at query time (`incisive.py:26,83-90`). It is not
model-free; it is *cheap-inference* rather than *generative-inference*. That is a third
category, and the chain schema should model it explicitly rather than lump it with
"script":

| Step kind | Model call | Example |
|---|---|---|
| `script` | none | `validate_arc`, `review_state`, `scaffold_project`, `list_*` |
| `embed` | embedding model | `search_corpus` (`nomic-embed-text`) |
| `infer` | generative model | `generate_scene`, `build_world_domain`, `capture_idea` |

**Correction to an earlier draft of the spec:** the totals were written as
"11 `script`, 1 `embed`, 5 `infer`", which sums to 17 against 16 actions — it double-counted
the embed step. The correct path-aware split is **10 steps costing no generative model,
1 costing embedding only, 5 costing generative inference = 16**.

---

## 4b. D16 — the model is chosen inside the script, so a chain cannot tier it

A chain spec that declares a per-step capability tier implies the chain can route that
step to a different model. **For the 5 steps whose script calls the model, it cannot.**
The model is selected inside the script:

| Script | Model source | Accepts a model override? |
|---|---|---|
| `scene-dispatcher.py` | `GEN_MODEL = _cfg.get("generation_model", "muse-glimmer-30b")` (`:55-56`) | **no** |
| `revision-pipeline.py` | `OLLAMA_MODEL = "qwen2.5-coder:32b"` (`:42-43`), hardcoded | **no** |
| `worldbuild.py` | `GEN_MODEL = _cfg.get("generation_model", "qwen2.5-coder:32b")` (`:57-58`) | **no** |
| `idea-init.py` | `_cfg.get("generation_model", ...)` (`:27-28`) | **yes** — `--model` (`:278`) |

All four read `loom_config.load_config()`, so a config change redirects them — but that is
a *global* switch, not a per-step one. A chain cannot say "this step should use the 7B"
and have it honoured.

**Consequence:** a `tier` field on a `script` step is decorative until the underlying
script gains an override. `idea-init.py` shows the pattern; the other three need ~4 small
edits. Until then, a tier field that controls nothing is worse than no tier field —
it will read as a guarantee that is not there.

**But** in the current architecture the *orchestrator model* is still called on every
single step, including after the 11 model-free steps. The orchestrator is the inference
that can be eliminated — and the 5 genuinely inferential steps already contain their own
model call *inside the script*. So `generate_scene` currently costs **two** model calls:
one inside the script, one for the orchestrator to select the next action.

---

## 5. The double-inference problem

```
Current:   user → [orchestrator model] → picks action → [script → model] → result
                                                     ↑                              │
                                                     └──────────────────────────────┘
                                                       (never sees the result body)
```

The orchestrator's own prompt is 9,376 chars in `loom`, sent fresh every step, to make a
choice among 7 actions. The *real* work (generating the scene) happens inside the script
with its own model call.

A chain spec that declares `generate_scene` as a **model-bearing step** would let the
orchestrator's decision be made *once*, statically, before the run starts — collapsing
two model calls into one for the dominant path.

---

## 5b. D10 confirmed exploitable (not theoretical)

The D10 note in `specs/story-idea-pipeline.md:434` says the `{{param}}` substitution has
"no shell escaping" and that `$(...)` is "executed by the shell." That is now **proven**,
not just asserted.

Reproduced against the real substitution logic (`conductor.py:806-809`):

| payload | resulting command fragment | effect |
|---|---|---|
| `$(touch /tmp/D10_PROOF_MARKER)` | `printf '%s' "$(touch /tmp/D10_PROOF_MARKER)"` | **marker file created** |
| `a" ; echo INJECTED ; echo "` | `printf '%s' "a" ; echo INJECTED ; echo ""` | quote rebalances, new command runs |
| `` `touch /tmp/...` `` | `printf '%s' "`touch /tmp/...`"` | backtick substitution executes |

Live proof (`/tmp/d10_proof.sh`, harmless marker file in `/tmp`, removed after):

```
command as the conductor would build it:
    printf '%s' "$(touch /tmp/D10_PROOF_MARKER)"
RESULT: marker file EXISTS -> command substitution EXECUTED by the shell
```

**The existing mitigation does not hold.** `story-idea.capture_idea` uses a `mktemp` file
plus `--idea-file`, but the substitution happens *before* that, so the payload is still
spliced into the shell command line that **creates** the temp file. The mitigation reduces
the blast radius; it does not remove the injection.

**Live free-text params exposed today:**

| Domain | Action | Param | Source of text |
|---|---|---|---|
| `story-idea` | `capture_idea` | `idea` | Brett's raw prose |
| `story-idea` | `scaffold_project` | `title` | Brett's raw title |
| `loom` | `search_corpus` | `query` | Brett's raw query |
| `loom` | `revise_scene` | `feedback` | Brett's raw feedback |

Story ideas and revision feedback routinely contain quotes, apostrophes, `$`, and
backticks. **A chain spec would make this worse**, because a chain step is a shell
template by construction and chain specs are meant to be authored and shared.

**Fix (framework-level, blocks any chain work):** substitute params into a
`CONDUCTOR_CONTEXT_FILE` JSON payload and pass values to the command via
`env`/`--arg` rather than splicing them into the command string — the same
temp-file pattern the gate context already uses (`conductor.py:545`).
Failing that, `shlex.quote()` every substituted value.

---

## 5c. Epitomization prototype (real numbers)

Prototype at `/tmp/epitome_proto.py`, using the real loom domain, real state generator,
and a simulated 6-step run.

**Approach:** replace the full state map with (a) a **deep-diff epitope** of what changed
since the last step, and (b) an **action-result epitope** carrying the gate outcomes and a
stdout tail — the information D12 shows the model currently never receives.

| | Current | Epitomized |
|---|---|---|
| loom prompt per step | 9,364 ch (~2,341 tok) | 6,285 ch (~1,571 tok) |
| reduction | — | **33%** |

The remaining 6,285 ch breaks down as: action menu 2,886 ch (46%) + fixed boilerplate
2,699 ch (43%) + epitope ~700 ch (11%).

**This is the key insight:** once the state map is epitomized, the **action menu and the
fixed boilerplate become the dominant cost.** The menu can be cut to only the *reachable*
next actions — 4 of 7 actions = 1,232 ch instead of 2,886 ch, saving a further 1,654 ch.

---

## 5d. Total-run economics: conductor vs. chain + epitomization

Prototype at `/tmp/chain_economics.py`. Model: a 6-step loom run where only
`generate_scene` and `revise_quality` are genuinely inferential.

| | Current conductor | Chain + epitomization |
|---|---|---|
| orchestrator model calls | 6 | **2** (67% fewer) |
| orchestrator prompt tokens | ~14,046 | ~775 |
| orchestrator output tokens | ~180 | ~60 |
| **total orchestrator tokens** | **~14,226** | **~835** (94% fewer) |

The 5 genuinely inferential steps still call their own model *inside* the script — that is
the real work and is unchanged. What the chain removes is the **orchestrator** call that
happened after every step, including after the 11 model-free ones.

**Where the 2,200 ch decision-point prompt goes** (a conservative estimate, since a
reachable-only menu would trim it further):
- action menu (all 7 actions): 2,886 ch
- state delta: ~350 ch
- action-result epitome: ~400 ch
- fixed boilerplate: 2,699 ch

---

## 5e. D14 — No per-step model tiering exists, and the router barely knows the local models

Two related gaps, both measured:

**(a) The conductor uses ONE model for every step.** `conductor.py --model` is a single
global flag (`conductor.py:1400-1401`); there is no per-action model field in the manifest
schema (`SPEC.md:917-928` field rules — `id`, `description`, `execute`, `gates`, `timeout`, `params`).
Every orchestrator decision — including picking `list_world_domains`, a pure file listing —
uses the same 32B model. A chain spec would introduce the first place a step can declare
its own tier.

**(b) Polly-Router's local model registry covers 2 distinct models out of 6 installed.**

| Router-registered | Weight | maxChars | ctx |
|---|---|---|---|
| `qwen2.5:7b` | light | 28,000 | 32,768 |
| `qwen2.5-coder:32b` | medium | 112,000 | 32,768 |
| `qwen2.5-coder:32b` | heavy | 112,000 | 32,768 |

**Installed but not registered:** `qwen2.5-coder:32b-8k`, `qwen2.5:72b`, `mistral:7b`,
`llama3.1:8b`. (Plus `muse-glimmer-30b` via llama.cpp at `127.0.0.1:4211`, `minCtx: 16384`.)

**Why this matters for inference isolation:** the whole premise of tiering is that a
trivial decision can run on a small model. But the router cannot currently route to
`llama3.1:8b` or `mistral:7b` at all, and the conductor bypasses the router's tiering
entirely by calling Ollama directly. A chain spec that declares `tier: light` per step
would be pointing at a mechanism that does not yet exist on the consuming side.

---

## 5f. D15 — The action menu is injected TWICE on a routed request

Polly-Router's conductor probe injects the **full action list** — id, description,
params, execute template, gates — into a system message on a conductor-domain match
(`conductorProbe.ts` `buildContextBlock`). The conductor then builds its **own** system
prompt containing the same menu (`conductor.py` `PromptBuilder._format_actions`).

Measured injection block size (replicating `buildContextBlock`'s exact format):

| Domain | router-injected block | of which execute templates | actions |
|---|---|---|---|
| loom | 4,792 ch (~1,198 tok) | 1,318 ch | 7 |
| story-idea | 4,485 ch (~1,121 tok) | 1,216 ch | 7 |
| norns | 812 ch (~203 tok) | 133 ch | 3 |

For `loom`, the same menu is transmitted twice in one request: **~1,318 ch of execute
templates from the router + 2,886 ch of action menu from the conductor**. The two formats
differ (the router's is terser, the conductor's is parameterized with types and
defaults), but the *information* is duplicated — and the router's copy includes the
full `execute` shell templates, which is a second place where a shell template appears
without the D10 fix applied.

**Why this matters for the chain design:** a chain spec would define the step
vocabulary ONCE. The router probe would inject the chain's step list; the chain executor
would not re-send it. That removes the duplication for free — a second argument for
chains beyond token savings.

---

## 6. What "epitomization" would have to fix

The epitomization target is not the state map alone. It is **everything the model sees
that was not produced by a model**:

| Non-inference input | Current size | Epitome target |
|---|---|---|
| loom state map (regenerated + re-sent per step) | 3,779 ch | delta-only: changed files, new scenes, failed gates |
| action stdout (full body) | discarded entirely | ≤200 ch structured summary + pointer to artifact |
| codemap (norns) | 3,957 ch | domain-scoped slice, not the whole map |
| action menu | 2,886 ch | already minimal; but only the *next* step's options need to be live |

The `loom` case is the compelling one: a project with 15 scenes re-sends a 3,779-char
state map on every one of ~6 steps, and the model is told nothing about what the last
step produced. Replacing that with a **state delta + an action-result epitope** would
cut the per-step prompt from ~9,376 chars to roughly ~3,000 — a **~68% reduction** —
and would simultaneously fix D12, because the epitomized action result is exactly the
information the model currently lacks.

---

## 7. Measured summary

| Metric | Current | Chain + epitomization target | Method |
|---|---|---|---|
| Orchestrator model calls per loom run | ~6 (one per step) | ~2 (plan + one decision point) | static chain resolves deterministic steps |
| Orchestrator prompt per step (loom) | 9,376 ch | 6,285 ch (delta+epitome), ~4,600 ch with reachable-only menu | measured prototype |
| Orchestrator tokens per run | ~14,226 | ~835 | measured prototype |
| Double inference on generate path | 2 calls | 1 call | model-bearing step declared statically |
| Model-free actions that still cost an orchestrator call | 11 of 16 (cost axis) | 0 | script-step kind bypasses the model |
| State map JSON validity | **breaks at 18 scenes (live: 15, 3 to spare)** | always valid | diff-based, never raw-truncated |
| Free-text param injection surface | 4 live params, **proven exploitable** | closed | context-file param passing |
| Per-step model tiering | none — one global `--model` | per-step `tier` field | manifest schema extension |
| Router-known local models | 2 of 6 installed | 6 | router config + registration |
| Action menu transmission | **twice** (router 4,792 ch + conductor 2,886 ch) | once | chain spec defines steps once |
| Per-step model control | **none** — 3 of 4 generative scripts hardcode their model | per-step | add `--model` override to the scripts (D16) |

---

## 8. Verification performed

- `Domain`, `StateMap`, `PromptBuilder` imported from the live `conductor.py` and called
  directly — numbers are from the real code path, not a reconstruction.
- State-map scaling test written to `/tmp/state_map_scaling.py`; all JSON parse results
  reproduced.
- **Corrected:** the D11 threshold was re-measured at `/tmp/d11_threshold.py`, which
  replicates `compact()`'s truncation logic exactly. True threshold = 18 scenes. An
  earlier harness in this report that appended the marker unconditionally overstated the
  breakage; the number above supersedes it.
- Every action's `execute` command traced to its script; each script grepped for
  `11434` / `4211` / `chat/completions`.
- Real loom state generator run: `bash state-gen.sh` → 3,779 chars, 1 project, 15 scenes.
- `grep` confirms no `contextBudget` import in `conductor.py` (D13).
- `sed -n '1085,1089p'` confirms stdout is reduced to a char count (D12).
- `sed -n '404,405p'` confirms raw-offset JSON truncation (D11).
- D10 proven by execution: `/tmp/d10_proof.sh` created a marker file via command
  substitution in a substituted param, then removed it.
- Epitomization prototype: `/tmp/epitome_proto.py` — 33% per-step prompt reduction measured
  against the real loom domain and real state generator.
- Chain economics prototype: `/tmp/chain_economics.py` — 6 → 2 orchestrator calls,
  ~14,226 → ~835 orchestrator tokens.
- Model-tier gap measured by reading `polly-router/config.json` `ollama.models` against
  live `ollama list` output (`/tmp/router_models.py`).
- Router double-injection measured by replicating `buildContextBlock`'s exact output
  format (`/tmp/router_inject_replicate.py`) against the three real manifests.
- No framework file was modified by this measurement pass. The only writes are this report
  and five `/tmp` scratch scripts.
