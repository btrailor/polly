# Sprint Scope: First Norns Pattern Pack for Syntaxis

**Created:** 2026-08-10
**Author:** main
**Status:** proposed — awaiting Brett's approval

---

## Question

Can a Syntaxis `pattern` pack for norns Lua coding — built from real model failures already logged in the norns specialist's correction cycles — measurably improve a local model's norns script output compared to the same model running bare?

## Context read (exact files, in order)

1. `~/.openclaw/workspace/skills/lexicon-development/SKILL.md` — the extraction methodology, validation protocol, and fold-back loop. This is the governing skill.
2. `~/.openclaw/workspace-norns-specialist/lexicon-inbox.md` — 4 folded corrections + 3 open auto-extracted candidates from real correction cycles. These are the primary source material.
3. `~/.openclaw/workspace/skills/norns-script-lifecycle/SKILL.md` — existing inject-mode skill (1,580 chars). Note its DO NOT list — each entry came from a real failure.
4. `~/.openclaw/workspace/skills/norns-params/SKILL.md` — existing skill (1,640 chars).
5. `~/.openclaw/workspace/skills/norns-engine-interface/SKILL.md` — existing skill (1,720 chars).
6. `~/.openclaw/workspace/skills/norns-screen/SKILL.md` — existing skill (1,380 chars).
7. `~/.openclaw/workspace/skills/norns-clock/SKILL.md` — existing skill (1,660 chars). Note the DO NOT about `clock.transport` — this was added from a real correction cycle where the model invented `clock.transport.toggle()`.
8. `~/.openclaw/workspace/projects/syntaxis/SPEC.md` §4.2 — the `pattern` pack type definition.
9. `~/.openclaw/workspace/projects/syntaxis/reports/auto-extraction-signals.md` — the defined signal for DO NOT violation detection.

## What exists vs. what's missing

### What exists (and works)
- **5 norns SKILL.md files** — hand-authored, validated against real model failures, total ~8K chars. These are the inject-mode lexicon for the norns specialist agent. They are proven to improve qwen2.5-coder:32b output.
- **The norns specialist agent** — running on a local model, using these skills in inject mode (appended to TOOLS.md). It has produced working scripts (probabilistic-arpeggiator reached v5 clean after 5 correction cycles).
- **The lexicon-inbox** — 4 folded corrections + 3 open auto-extracted candidates. Each one is a real failure with a known fix.
- **The Syntaxis framework** — runtime, pack format, governance, staging. All working for `technique` packs.
- **The SPEC defines `pattern` packs** — "compact model-facing patterns: constraints, few-shot examples, DO NOT lists, choosing tables" — but none exist.

### What's missing
- **No `pattern` pack has been built.** The norns skills live as loose SKILL.md files in the workspace skills directory. They are not versioned, governed, or packaged.
- **The auto-extraction scan script (`scan-do-not-violations.js`) was never implemented.** The signal is defined, the inbox format exists, 3 candidates were hand-extracted, but the automated scan doesn't run.
- **No A/B validation has been run through the Syntaxis framework.** The lexicon-development SKILL.md describes the protocol (same model, same params, bare vs. with-lexicon, direct API calls) but it was never formalized.
- **No growth pipeline for pattern packs.** The Lexicon (technique) pack grows by deterministic mutation + structural scoring. Pattern packs grow by extraction from real failures — a fundamentally different mechanism that the framework doesn't yet support.

## The gap this sprint closes

**Build the first `pattern` pack — `norns-lua` — by packaging the 5 existing norns skills into a Syntaxis pack, then running a formal A/B validation to prove the pack measurably improves local model output.**

This is not writing new skills. The skills exist and are proven in inject mode. The work is:
1. Wrapping them in the Syntaxis pack format (manifest, governance, version).
2. Adapting the runtime to load `pattern` pack entries (which are text, not callable functions).
3. Running the A/B validation the lexicon-development skill prescribes.
4. Implementing the auto-extraction scan so the pack can grow from future failures.

## Data plan

- **Source material**: 5 SKILL.md files (measured: 1,380–1,720 chars each, 8,180 chars total)
- **Failure record**: 4 folded corrections + 3 open candidates in lexicon-inbox.md (measured: 7 entries, all from real qwen2.5-coder:32b failures)
- **Validation baseline**: A/B test with qwen2.5-coder:32b, same prompt, bare vs. with-pack-injected. Prompts: 3 norns scripting tasks of increasing complexity (simple: step sequencer with screen; medium: param-driven engine script with clock loop; hard: script with polls + MIDI + grid input).
- **Success metric**: the with-pack output runs clean on first or second correction cycle; the bare output requires 4+ correction cycles or fails to converge. This is the bar the lexicon-development SKILL.md sets: "never trust the lexicon until it beats the bare model."

## Analysis

### Why package existing skills into a Syntaxis pack?

Right now the norns skills are loose files. They work, but:
- No version history (CHANGELOG doesn't exist).
- No governance (no steward, no review policy, no deprecation path).
- No growth mechanism (the inbox accumulates corrections but fold-back is manual and untracked).
- No distribution format (can't be installed into another agent or shared).

Packaging them as a Syntaxis `pattern` pack gives them version, governance, and a growth path. The pack format is already specified in SPEC.md §4.2 — this sprint makes it real.

### Why the A/B validation matters

The lexicon-development SKILL.md is explicit: "Never trust the lexicon until it beats the bare model." The norns skills were validated informally during the probabilistic-arpeggiator build (5 correction cycles to clean with skills; unknown how many without). A formal A/B test gives a measured baseline.

### Why the auto-extraction scan

The pattern pack grows by extraction from real failures, not by deterministic mutation. The scan script is the growth engine for pattern packs — it's the equivalent of `stage-and-review.js` for technique packs. Without it, corrections accumulate in the inbox but never auto-propagate to the pack.

## Gaps (what will remain unknown)

- **Lua runtime port**: The Norns Coder integration is still a JSON catalog. A full Lua consumer that loads the pack at runtime on a norns device is out of scope. The pack is consumed by the agent (injected into context), not by the device.
- **Other pattern packs**: This sprint builds one pattern pack (norns-lua). Pattern packs for other domains (e.g., SuperCollider, crow) are out of scope.
- **Pack distribution**: Publishing to a registry, installing into other agents — the SPEC describes this but implementation is out of scope. The pack lives in the canonical directory.
- **Skill Workshop integration**: SPEC §4.3 defines `skill-bundle` packs routed through the Skill Workshop. This sprint doesn't build that bridge.

## Deliverables (exact paths + acceptance criteria)

### 1. Norns Lua pattern pack
- **Path**: `~/.openclaw/workspace/projects/syntaxis/packs/norns-lua/`
- **Files**:
  - `pack.json` — manifest with `type: "pattern"`, 5 entries (one per skill), governance section
  - `patterns/` — directory containing the 5 SKILL.md bodies as pack entries (not as SKILL.md frontmatter files; as pattern entries with `id`, `name`, `body`, `techniqueIds`)
  - `CHANGELOG.md` — v1.0.0 entry
  - `staging/` — empty (no candidates yet)
  - `review/` — empty
- **Acceptance**: `pack.json` validates against the Syntaxis runtime's `verifyManifest()`. All 5 entries load. The total pack body is under 10K chars (measured, not estimated).

### 2. Runtime support for pattern packs
- **Path**: `~/.openclaw/workspace/projects/syntaxis/runtime/js/syntaxis-runtime.js` (modify)
- **Change**: Add `loadPatternPack()` path that reads `pattern` type entries as text bodies (not callable modules). Expose `runtime.getPattern(id)` returning the full text. Expose `runtime.inject(targets?)` returning a concatenated string of all pattern bodies suitable for context injection.
- **Acceptance**: A consumer can call `runtime.inject()` and get back the concatenated text of all 5 norns patterns. The existing technique pack (Lexicon) still loads and works unchanged.

### 3. A/B validation report
- **Path**: `~/.openclaw/workspace/projects/syntaxis/reports/norns-lua-ab-validation-2026-08-10.md`
- **Content**: For each of 3 prompts: the prompt text, bare output (full), with-pack output (full), token counts for both, correction cycles needed for each, and a verdict (pass/fail).
- **Acceptance**: The report exists on disk. The with-pack output requires fewer correction cycles than bare for at least 2 of 3 prompts. If it doesn't, the report says so plainly and identifies which skill entries failed to help.

### 4. Auto-extraction scan script
- **Path**: `~/.openclaw/workspace/projects/syntaxis/scripts/scan-do-not-violations.js`
- **Function**: Reads a session transcript (JSONL or markdown), loads all pattern entries from a specified pack, extracts DO NOT rules from each entry, pattern-matches against code blocks in the transcript, cross-references with error/correction messages, and appends candidates to the agent's `lexicon-inbox.md`.
- **Acceptance**: Running it against one existing norns specialist session transcript produces at least 1 candidate that matches a real folded correction (ground truth from the inbox). False positive rate is reported in the script output.

## Verification (how the agent checks its own output before claiming done)

1. `pack.json` passes `new SyntaxisRuntime(packDir).load().verifyManifest()` — no exceptions.
2. `runtime.inject()` returns a string of ~8K chars (±500) containing all 5 skill bodies.
3. `node scripts/scan-do-not-violations.js --pack .../norns-lua --transcript <existing-session> --inbox .../lexicon-inbox.md` exits 0 and outputs at least 1 match.
4. The A/B report file exists and contains measured token counts (not estimated).
5. `node -e "const r = new (require('./runtime/js/syntaxis-runtime'))('./packs/lexicon').load(); r.list()"` still works (Lexicon pack unaffected).

## Constraint preamble

Every concrete number in this scope is labeled:
- Skill char counts: **measured** (read from files this session)
- Inbox entry count: **measured** (read from file this session)
- Validation prompt count: **example** (3 is the minimum from lexicon-development SKILL.md §3)
- ~8K total chars: **measured** (sum of 5 file sizes)
- 10K char budget: **estimated** (allows for pack metadata overhead)
- Correction cycle counts in A/B: will be **measured** during validation

Generating plausible-looking numbers is a failure mode. The agent must read files to confirm counts before stating them.

---

## Estimated effort

- Pack manifest + entry files: 1–2 hours (mostly mechanical: copy skill bodies, write JSON)
- Runtime `pattern` support: 2–3 hours (new loader path, inject method, ensure no regression)
- A/B validation: 2–4 hours (6 model runs minimum, plus on-device or simulated testing)
- Scan script: 2–3 hours (transcript parsing, DO NOT pattern extraction, matching logic)
- Total: ~8–12 hours of focused agent work

## Recommended execution

Split into two cards:
1. **Pack + runtime + A/B** (the proof point — does the packaged lexicon still help the model?)
2. **Scan script** (the growth engine — can we automate fold-back?)

Card 1 is the priority. If the A/B doesn't show improvement, the scan script is premature.