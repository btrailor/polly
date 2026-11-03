# Story Idea Pipeline — Specification

**Version:** 1.0.0-draft
**Date:** 2026-10-25
**Author:** The Ward (main)
**Canonical project:** `~/.openclaw/workspace/projects/syntaxis/`
**Related:** `specs/scaffolds.md`, `specs/context-budgets.md`, `SPEC.md` §9 (Conductor)
**Upstream context:** `~/.openclaw/workspace/projects/the-loom/.context/STATE.md`

---

## 1. Purpose

When Brett says **"a story idea about …"**, the system should treat the utterance as a
request to stand up a *Loom project* — a scaffolded story directory with a world bible
skeleton — built through the existing world bible workflow, optimized for **local models**
via Syntaxis, and decomposed into **separately invokable workflows** so that a small local
model never has to hold the whole pipeline in one context.

This spec defines the interface contract between three layers:

| Layer | Owner | Location |
|---|---|---|
| Scripts (content + pipeline) | the-writer | `workspace/projects/the-loom/scripts/` |
| Conductor domain pack (orchestration) | the-lexicographer | `workspace/projects/syntaxis/conductor/domains/story-idea/` |
| Skill (invocation surface) | the-lexicographer | `~/.openclaw/skills/story-idea/SKILL.md` |

The scripts layer is the **interface contract**. The domain pack codes against the exact
CLI flags in §4. Any deviation must be reflected here first.

---

## 2. Why a separate domain pack (not new actions on `loom`)

Polly-Router's conductor probe (`workspace/polly-router/src/conductorProbe.ts`) scans
**every** directory under `config.conductor.domainsDir` and scores the user query against
each manifest independently, keeping the single best match. Two domains coexist cleanly
because the probe applies a **domain-relevance gate**: a domain only wins if at least one
query word overlaps its description or any action description.

- `"a story idea about dragons and a drowning city"` → `story-idea` (trigger `story idea`,
  trigger boost +0.4, keyword overlap on *story*/*idea*) wins decisively; `loom` scores
  below `minScore` (0.25) because no `loom` trigger matches.
- `"generate scene 3 of quarry"` → `loom` wins; `story-idea` scores ~0 and is rejected by
  the relevance gate.

Keeping them separate also keeps each action menu short. A single merged domain would put
~14 actions in front of a 7B model every step (PITFALLS §6 — context crowding degrades
action selection). Split domains keep each menu at 6–7 actions.

**Boundary:** the `story-idea` domain covers *project setup only*. It ends when the
project is scaffolded and the world bible is populated. Scene writing is the `loom`
domain's job. The handoff between them is the skill's responsibility (§6), not the
conductor's.

---

## 3. Design rules (binding)

1. **The conductor never writes content.** The conductor's model does one thing per step:
   select a JSON action from the menu (~200 tokens). Every heavy generation happens
   *inside* a script, in its own isolated context, over its own API call. This is the core
   local-model optimization — the orchestration context stays tiny no matter how large the
   world bible gets.
2. **One workflow per action.** Each action is independently invokable and independently
   verifiable. A local model can run `build_world_domain` ten times, one domain at a time,
   and resume after any failure.
3. **Deterministic gates only.** Gates check existence, structure, and counts. Quality
   judgments are `decision_point`s with `auto_decide: false`, never gates.
4. **Local models only for generation.** See §7.
5. **No hardcoded series lore.** The current `worldbuild.py` injects Underlight-specific
   text (Sestet, the Touch, the data center) into every world bible prompt. That is
   correct for Underlight and fatal for a new story idea. It becomes project-premise-driven.
6. **Idempotent where possible.** Re-running a workflow should not destroy prior work.
   `story-init.py` gains `--if-exists reuse` to fill gaps without clobbering.

---

## 4. Interface contract (scripts)

All scripts live in `~/.openclaw/workspace/projects/the-loom/scripts/` and are invoked
with `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3`.

Paths resolve via `loom_config.py`:
- `loom_config.get_stories_base()` → `/Volumes/polly-workspace/vault/Projects/The Loom/Stories`
- `loom_config.find_project(slug)` → resolves vault (incl. nested `World/Book/`) and workspace fallback

### 4.1 `idea-init.py` (NEW)

Captures a raw idea as a structured premise brief. This is workflow #1 and it is
**safe to run standalone** — it creates the project directory but only populates `idea/`.

```
idea-init.py --idea "<raw idea text>"        # required
              [--title "<title>"]             # default: derived from idea
              [--slug "<slug>"]               # default: slugified title
              [--form novel|novella|short-story|collection]   # default: novel
              [--out-dir "<path>"]            # default: loom_config.get_stories_base()
              [--model "<name>"]              # default: loom-config generation_model
              [--dry-run]
```

**Writes:**
- `<out-dir>/<slug>/idea/brief.md` — human/agent-readable, frontmatter + sections
- `<out-dir>/<slug>/idea/idea.json` — machine-readable, for downstream scripts

**`brief.md` frontmatter (required keys):**
```yaml
---
title: <title>
slug: <slug>
form: <form>
created: <YYYY-MM-DD>
status: draft
---
```

**`brief.md` body sections** (each may be empty but the heading must exist):
`## Premise`, `## Central Question`, `## Protagonist`, `## Core Conflict`, `## Tone & Genre`,
`## Setting Sketch`, `## Themes`, `## Open Questions`.

**`idea.json` keys:**
`title`, `slug`, `form`, `created`, `raw_idea`, `premise`, `central_question`,
`protagonist` (object: `want`, `need`, `flaw`, `ghost`), `conflict`, `tone`, `genre`,
`setting_sketch`, `themes` (list), `open_questions` (list).

**`--idea-file <path>`** — read the raw idea text from a file instead of the command
line. Mutually exclusive with `--idea`; supplying both is a usage error (exit 2).
Text is read verbatim (one trailing newline stripped, everything else preserved —
including quotes, `$`, and backticks).

**Why the file path exists (D10):** the conductor substitutes params into the `execute`
shell template with a naive `str.replace()` and no shell escaping. Verified
concretely — an idea containing `$(echo X)` or backticks has them **executed** by the
shell rather than passed through as literal text, and a double quote silently
rebalances the shell string. A file-based input sidesteps the shell entirely for the
one param that carries raw user prose. The `capture_idea` execute template writes the
idea to a temp file and passes `--idea-file`.

**stdout:** a single JSON object — `{"slug", "project_path", "brief_path", "idea_json_path", "premise"}`.

**Exit codes:** `0` success · `1` error · `2` usage.

**Model note:** the brief is an *extraction + light synthesis* task, not a creative
generation task. A 7B–8B local model is sufficient. Keep the prompt tight and the output
schema rigid.

---

### 4.2 `story-init.py` (UPDATE)

Existing script. New flags:

```
story-init.py --title "<title>" [--slug "<slug>"] [--form <form>]
              [--from-idea "<path/to/idea.json>"]   # NEW: seed premise + form from a captured idea
              [--world-bible]                        # NEW: scaffold world-bible/ skeleton
              [--if-exists reuse|error]             # NEW: default error (back-compat)
              [--dir "<base>"]
```

New behavior:
- `--slug` overrides the title-derived slug (currently always derived).
- `--from-idea` reads `idea.json`, sets form, and writes `outline/premise.md`.
- `--world-bible` creates `<project>/world-bible/` containing:
  - `world-bible.md` (index skeleton — populated later by `world-bible-index.py`)
  - the 11 framework domain subdirs: `genre/ geography/ societies/ culture/ history/ myth/ religion/ magic/ technology/ collapse/ tropes/`
  - `characters/`
- **Both** the scaffolded project **and** `story-init.py` write `<project>/project.json`.
  This is required: `loom_config.find_project()` and `list_projects()` only recognize a
  directory as a project when it contains `outline/arc.md` **or** `project.json`. Without
  it, `capture_idea` output is invisible to every other Loom script and to the router.
- `--if-exists reuse` fills in only missing files/dirs; never overwrites existing content.

**stdout:** unchanged shape — keep printing `Created story project: <path>` plus the
slug/title/form lines, and add one line `Project manifest: <path>/project.json`.

---

### 4.3 `worldbuild.py` (UPDATE)

Existing script. The generation behavior stays; the *context* becomes project-driven.

```
worldbuild.py --project <slug>
              [--domain <domain>]              # one domain, or use --all
              [--all]
              [--world-bible-dir <path>]
              [--premise <path>]               # NEW: explicit premise file
              [--domain-templates-dir <path>]   # NEW: override domain templates
              [--list-domains]                 # NEW: print available domains, exit 0
              [--dry-run] [--force] [--no-incisive]
```

Changes:
- **Remove all hardcoded Underlight lore** from the prompt (currently `worldbuild.py`
  lines ~355-357 and ~401-412 inject the series premise, Sestet, the Touch, and the
  data center into every generation). Replace with a **WORLD CONTEXT** block assembled
  from the project's premise.
- **Premise resolution order** (first hit wins):
  1. `--premise <path>`
  2. `<project>/idea/brief.md`
  3. `<project>/outline/premise.md`
  4. `<project>/project.json` → `premise` field
  5. Empty — prompt states the world is undefined and asks the model to establish it.
- **The WORLD CONTEXT block carries the author's constraints, not just the premise.**
  Removing the hardcoded lore must not also remove the series-specific creative
  constraints that live in project metadata. The block assembles, in order:
  1. `premise` (primary)
  2. `central_question`, `genre`, `register`, `series` — when present
  3. `author_directives` — when present, rendered as an explicit
     **AUTHOR DIRECTIVES (must be honored)** section
  4. `themes` / `tone` / `setting_sketch` — when the premise came from `idea/brief.md`

  For a new project the same block is populated from the idea brief; for a project with
  no metadata it stays empty, which is correct. Net effect: the system is **more**
  capable for Underlight than before, not less — constraints that were previously
  hardcoded prose become structured metadata.
- **Domain templates move out of code** into
  `~/.openclaw/workspace/projects/the-loom/templates/world-domains/<domain>.md`
  (11 files, one per framework domain). Each template file contains the domain's
  generation prompts, required sections, and cross-domain linkage guidance — with
  **no series-specific content**. `worldbuild.py` reads `--domain-templates-dir` or
  defaults to that path. The `worldbuilding-framework.md` skeleton remains the
  canonical source of domain ordering and coverage; the per-domain files carry the
  prompts.
- `--list-domains` prints one domain key per line (e.g. `magic`) and exits 0 — this is
  what the conductor action `list_world_domains` calls, and what the model reads to
  pick a valid `--domain` value.

**stdout:** keep the existing log lines. The final summary line must remain
`Done: N succeeded, M failed, K total`.

---

### 4.4 `world-bible-index.py` (NEW)

Refreshes the world bible index and reports population state. This is the
read/verify workflow and the source of truth for "is the world bible done yet?".

```
world-bible-index.py --project <slug>
                     [--world-bible-dir <path>]
                     [--write]        # default: report only; --write updates world-bible.md
                     [--json]         # machine-readable report
                     [--min-words 200] # per-file threshold for "populated"
```

**Report contents:** total domain files, per-domain file counts, list of populated files
(≥ `--min-words`), list of empty/stub files, cross-domain wikilink count, and a
`complete: bool` flag (true when every domain subdir has ≥1 populated file).

**`world-bible.md` index format** (when `--write`): title, generation date, per-domain
sections with `[[domain/file]]` wikilinks, and a coverage table.

---

### 4.5 Not in Phase 1

`arc-init.py` (arc outline generation from the premise) and per-character generation are
Phase 2. Phase 1 delivers: capture idea → scaffold project + world bible skeleton →
populate world bible domains one at a time → index/verify.

---

## 5. Conductor domain pack

**Location:** `~/.openclaw/workspace/projects/syntaxis/conductor/domains/story-idea/`

```
story-idea/
├── manifest.json
├── state-gen.sh
└── gates/
    ├── project_dir_exists.sh
    ├── brief_exists.sh
    ├── world_bible_skeleton.sh
    ├── world_domain_populated.sh
    └── world_bible_index_current.sh
```

**Domain id:** `story-idea`

**Description** (this is probe-matched text — must contain *story*, *idea*, *world bible*,
*project*):
> "Story idea to Loom project setup. Capture a raw story idea as a premise brief, scaffold a Loom story project with a world bible skeleton, and populate the world bible one domain at a time."

**System prompt:** emphasize the one-action-per-step rule, that the model selects
actions and never writes content itself, and that the heavy lifting is inside the scripts.

### 5.1 Actions

| id | script call | gates | timeout |
|---|---|---|---|
| `capture_idea` | `idea-init.py --idea "{{idea}}" --slug "{{slug}}" --form "{{form}}"` | `project_dir_exists`, `brief_exists` | 300 |
| `scaffold_project` | `story-init.py --title "{{title}}" --slug "{{slug}}" --form "{{form}}" --from-idea "<project>/idea/idea.json" --world-bible --if-exists reuse` | `project_dir_exists`, `world_bible_skeleton` | 120 |
| `build_world_domain` | `worldbuild.py --project "{{slug}}" --domain "{{domain}}"` | `world_domain_populated` | 600 |
| `list_world_domains` | `worldbuild.py --project "{{slug}}" --list-domains` | `exit_zero` | 60 |
| `review_world_bible` | `world-bible-index.py --project "{{slug}}" --json` | `exit_zero` | 120 |
| `list_ideas` | read-only listing of `<stories_base>/*/idea/brief.md` | `exit_zero` | 30 |
| `done` | built-in terminal | — | — |

**Param notes:**
- `capture_idea.idea` is the only free-text param in the whole menu. It carries Brett's raw
  idea. It must be `required: true`. The model copies it verbatim from the goal.
- `capture_idea.slug` — optional, `default: ""`; when empty the script derives it.
- `build_world_domain.domain` — required, must be one of the keys from `list_world_domains`.
  The `list_world_domains` action exists precisely so the model can discover valid values
  instead of guessing (PITFALLS §6 — a wrong domain name burns a step).
- `scaffold_project.title` — required. If the model doesn't know it, it should call
  `capture_idea` first, whose stdout carries the title.

### 5.2 Gates

All gate scripts follow PITFALLS §7 — logic that needs quotes lives in a `.py` helper next
to the `.sh` wrapper — and PITFALLS §9 — project paths resolve through
`loom_config.find_project()`, never by string concatenation.

Gates read `GATE_PARAM_SLUG` / `GATE_PARAM_DOMAIN` first, falling back to
`CONDUCTOR_GATE_CONTEXT_FILE`.

**Slug resolution is ground-truth-first (D11).** `_resolve_slug.py` resolves, in order:
1. the slug in the action's stdout JSON (what actually happened),
2. a project path printed on stdout (shallowest path segment first),
3. the model-declared `GATE_PARAM_SLUG` / action params — **last**.

A model can declare a slug that does not exist, or name a different existing project
(e.g. `quarry`). Resolving from the action's own output first avoids both false passes
and false failures.

- `project_dir_exists` — `loom_config.find_project(slug)` resolves and the dir exists.
- `brief_exists` — `<project>/idea/brief.md` exists, has frontmatter with the required
  keys, and has a non-empty `## Premise` section.
- `world_bible_skeleton` — `<project>/world-bible/` exists, contains `world-bible.md`,
  contains all 11 domain subdirs, and `<project>/project.json` exists.
- `world_domain_populated` — for `GATE_PARAM_DOMAIN=<domain>`: at least one `.md` in
  `<project>/world-bible/<domain>/` with word count ≥ 200 and valid frontmatter.
- `world_bible_index_current` — `<project>/world-bible/world-bible.md` exists and its
  mtime is ≥ the mtime of the most recently written domain file.

### 5.3 State map

`state-gen.sh` emits **compact JSON** (keep under 4KB — PITFALLS §6) with per-project:
`slug`, `path`, `has_brief`, `premise` (truncated to ~200 chars), `world_bible_domains`
populated list, `world_bible_domains_empty` list, `has_index`, `index_current`,
`days_since_idea`.

Slugs are **lowercased** (PITFALLS §8). Project discovery scans both the vault stories
base and the workspace fallback, at top level and one level deep (`World/Book/`).

### 5.4 Decision points

- after `capture_idea` — "Did the brief capture the idea's premise and central question?
  If the premise is empty or generic, retry once with a more specific `--idea`." (`auto_decide: true`)
- after `build_world_domain` — "The domain was populated. Continue with the next domain
  from `list_world_domains`, or finish?" (`auto_decide: false`)

---

## 6. Skill

**Location:** `~/.openclaw/skills/story-idea/SKILL.md`

Trigger: the phrase **"a story idea about …"** (and close variants — "story concept",
"new story idea", "story premise").

Procedure:
1. Extract the raw idea text from the message. Do not paraphrase — pass it through.
2. Check whether the project already exists (`list_ideas` / `review_world_bible`).
3. Run the `story-idea` conductor domain with a goal that names the idea verbatim and
   the intent to build the world bible.
4. Poll the log; report the created project path, the captured premise, and which world
   bible domains are populated vs. still empty.
5. **Hand off:** when setup completes, report the project path and state that scene
   drafting is the `loom` conductor's job (`loom-conductor` skill). Do not auto-start
   scene generation without Brett asking.

The skill must use the **daemon double-fork launch pattern** from `loom-conductor/SKILL.md`
— the conductor takes minutes and plain `exec` calls die at 60s.

---

## 7. Local model policy

Generation is **local only**. The Cloud Dependency Trap principle
(`workspace/principles/cloud-dependency-trap.md`) applies.

> Note: `loom-config.json` currently points `generation_url` at
> `http://localhost:11434/v1/chat/completions` with model `qwen2.5-coder:32b`. This is
> correct and deliberate (changed 2026-09-14 after Polly-Router `auto` routed to
> Gemini Flash — a *cloud* model — and truncated output). Some documentation is stale on
> this point; the config file wins.

Verified locally available models:

| Model | Use |
|---|---|
| `qwen2.5:7b`, `llama3.1:8b`, `mistral:7b` | Idea extraction, index generation, state map |
| `qwen2.5-coder:32b` | Default world bible domain generation |
| `qwen2.5:72b` | Higher-quality synthesis (arc planning, Phase 2) |
| `nomic-embed-text` | Embeddings for RAG |

Do **not** use Polly-Router's `auto` routing for generation. Use it only if a human
explicitly asks for a cloud model.

**Context budget per workflow** (Syntaxis `specs/context-budgets.md`):

| Workflow | Input material | Budget |
|---|---|---|
| `capture_idea` | raw idea + schema | ~1.5K tokens in, ~800 out |
| `build_world_domain` | domain template + RAG passages + premise | ~4K in, ~4K out |
| `review_world_bible` | file listing only | <500 in, ~1K out |

The conductor's own context stays under ~2K per step because the state map is compact
and the action menu is 7 items. This is the whole point of the design.

---

## 8. Known defects discovered during reconnaissance (2026-10-25)

These are real and must be fixed by the implementation lanes.

| # | Defect | Location | Severity |
|---|---|---|---|
| D1 | `worldbuild.py` hardcodes Underlight lore in every world bible prompt | `scripts/worldbuild.py` ~355-357, ~401-412 | **Blocking** — a new story idea would get Sestet and the Touch |
| D2 | `story-init.py` writes no `project.json`, so `find_project()` can't see the project | `scripts/story-init.py` | **Blocking** |
| D3 | `story-init.py` doesn't scaffold a world bible dir | `scripts/story-init.py` | **Blocking** |
| D4 | `story-piece` scaffold references hooks that don't exist | `scaffolds/story-piece/scaffold.json` → `scripts/hooks/prose-word-count.sh`, `scripts/hooks/frontmatter-check.sh` (no `scripts/hooks/` dir) | High — dead integration |
| D5 | `story-piece` scaffold declares `format-check` hook for a markdown piece | `scaffolds/story-piece/scaffold.json` | Medium — wrong hook for prose |
| D6 | `the-writer` has no `TOOLS.md`; its content is inlined in `AGENTS.md` | `workspace-the-writer/` | Medium — registry claims 7/7, actual 6/7 |
| D7 | `loom-conductor/SKILL.md` and the-writer's TOOLS both say generation goes through Polly-Router `auto` | `~/.openclaw/skills/loom-conductor/SKILL.md` | Medium — stale; contradicts local-first and D1's config |
| D8 | `daily-cron.sh`, `glean-cron.sh`, `pensive-cron.sh` all modified 2026-10-23 — unreviewed in this pass | `scripts/` | Low — not in scope, flag only |
| D9 | D1's fix would also strip the *author's* series constraints (`register`, `genre`, `central_question`, 6 × `author_directives`) that live in `project.json` — they were previously masked by the hardcoded lore | `scripts/worldbuild.py` + `Quarry/project.json` | **High** — would silently degrade the existing Underlight series. Fixed by carrying project metadata into the WORLD CONTEXT block (§4.3) |
| D10 | The conductor substitutes action params into the `execute` shell template with a naive `str.replace()` — **no shell escaping**. Verified: an idea containing `$(echo X)` or backticks has them **executed by the shell** rather than passed as literal text. A double quote in the idea silently rebalances the shell string. | `conductor/conductor.py` ~805-810 (the `{{param}}` replace loop) | **High** — `capture_idea.idea` is the only free-text param in the menu and carries Brett's raw words; story ideas routinely contain quotes, `$`, and apostrophes. Mitigated for this pipeline by a file-based path (§4.1 `--idea-file`); the underlying conductor weakness remains a framework-level issue for a future fix (shell-quote the substituted value, or pass params via a context file) |

---

## 9. Acceptance criteria

1. `idea-init.py` turns a raw idea into a brief with all required sections populated and
   `idea.json` matching the schema.
2. `story-init.py --world-bible` produces a project with `project.json`, `idea/` (if
   `--from-idea` given), `world-bible/` with 11 domain subdirs + `characters/` +
   `world-bible.md`, plus the pre-existing `characters/ settings/ outline/ scenes/
   research/ craft/`.
3. `worldbuild.py --project <new-slug> --domain magic` generates a magic domain file with
   **no Underlight content** — verifiable by grep for `Sestet`, `Touch`, `Underlight`,
   `data center` returning nothing.
3a. **Regression guard (existing series must not degrade):**
   `worldbuild.py --project quarry --domain magic --dry-run` still renders a WORLD CONTEXT
   block containing the Quarry premise, `register`, and its six `author_directives` — the
   constraints that D1's removal must not take with it.
3b. **The hand-written Underlight world bible (49 files) must be unmodified** by any
   test run. `--force` against `quarry`/`Underlight` would overwrite hand-written
   content — never run it there. Verify by mtime/checksum comparison.
4. `worldbuild.py --project <new-slug> --list-domains` prints the 11 domain keys.
5. `world-bible-index.py --project <new-slug> --json` reports per-domain population and a
   `complete` flag.
6. `conductor.py --domain story-idea --dry-run` loads without error and emits a state map
   under 4KB.
7. `conductor.py --domain story-idea --goal "set up a story idea about X" --max-steps 3`
   completes against a local model with gates passing.
8. Every gate script has a test that makes it fail on bad input and pass on good input.
