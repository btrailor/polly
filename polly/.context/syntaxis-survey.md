# Syntaxis System Survey

**Survey date:** 2026-08-12
**Surveyor:** main (subagent)
**Scope:** workspace (`~/.openclaw/workspace/`), vault (`/Volumes/polly-workspace/vault/`), iCloud Drive

---

## 1. Executive Summary

Syntaxis is a local-first agent-augmentation toolkit with six deterministic tools designed to improve small local model (7B–32B) output without consuming AI tokens at consumption time. The project lives at `~/.openclaw/workspace/projects/syntaxis/` with supporting infrastructure in `~/.openclaw/workspace/syntaxis/`, `~/.openclaw/workspace/hooks/`, `~/.openclaw/workspace/specs/`, and `~/.openclaw/workspace/polly-router/`. Nothing was found in the vault.

The SPEC is at version 2.0.0-draft (dated 2026-08-12) and covers all six tools. Three of the six tools are **complete with working implementations** (packs, codemaps, pre-validation hooks). Two tools are **complete with reference implementations** (scaffolds, context budgets). One tool is **complete as a reference implementation** (confidence scoring) but lives in the Polly-Router project, not the Syntaxis project directory. A Polly-Router integration spec exists as a DRAFT.

**Nothing was found in the vault** (`/Volumes/polly-workspace/vault/`).

---

## 2. File Inventory

### 2.1 Core Project Directory (`~/.openclaw/workspace/projects/syntaxis/`)

#### Top-level documentation

| File | Description | Completeness |
|------|-------------|--------------|
| `README.md` | Project overview, tool suite table, current packs/scaffolds, Polly-Router integration summary, growth pipeline diagram | Complete |
| `SPEC.md` | Full framework specification (v2.0.0-draft). 14 sections covering all 6 tools, integration matrix, open-source path, migration, future directions | Complete (draft) |
| `API.md` | API surface for consuming agents — JS runtime, CLI scripts, scaffolds, context budgets, codemaps, hooks, confidence scoring, error codes | Complete |
| `.context/STATE.md` | Project state: architecture decisions, priorities, roadmap, completed work, calibration baseline, auto-extraction status, risks/blockers | Complete (actively maintained) |

#### Scoping / sprint docs

| File | Description | Completeness |
|------|-------------|--------------|
| `scoping-lexicon-refactor-2026-08-10.md` | Sprint scope for renaming `lexicon` pack to `spatial-composition` and re-establishing Lexicon as the broad pattern-extraction category | Complete (approved, executed) |
| `scoping-norns-pattern-pack-2026-08-10.md` | Sprint scope for building the first `pattern` pack (norns-lua) from existing SKILL.md files, with A/B validation protocol | Complete (approved, executed) |
| `reviews/pre-validation-hooks-review-2026-08-12.md` | Review of pre-validation hooks implementation: what was delivered, where files live, gaps | Complete |

#### Specs (sub-specifications)

| File | Description | Completeness |
|------|-------------|--------------|
| `specs/scaffolds.md` | Scaffold specification (v2.0.0-draft): directory structure, manifest schema, variable substitution, integration declarations, error codes | Complete (draft) |
| `specs/context-budgets.md` | Context budget specification (v2.0.0-draft): budget model, allocation categories, algorithm, trim order, escalation policy | Complete (draft) |

#### Runtime (`runtime/js/`)

| File | Lines | Description | Completeness |
|------|-------|-------------|--------------|
| `syntaxis-runtime.js` | 929 | Reference runtime: SyntaxisRuntime class (pack loading, listing, applying, mutation, scoring, staging, promotion), SyntaxisScaffolds class (loading, listing, instantiation, integrations), SeededRandom, SyntaxisError | Complete |
| `contextBudget.js` | 240 | Context budget calculator: per-category token allocation, trim order, starvation detection, escalation warnings | Complete |
| `scaffolds.test.js` | 400 | Test suite for scaffold loading, instantiation, variable substitution, integrations, error cases | Complete |
| `contextBudget.test.js` | 366 | Test suite for context budget calculation, trimming, warnings, edge cases | Complete |

#### Packs

##### `packs/spatial-composition/` (technique pack)

| File | Description | Completeness |
|------|-------------|--------------|
| `pack.json` | Manifest: 15 entries (13 canonical + 2 derived), v1.0.0, type=technique, governance (human-gated, threshold 0.65) | Complete |
| `moves/index.js` (16,905 bytes) | All 13 canonical move implementations + 2 derived entries, each with `apply()` returning layout zones | Complete |
| `CHANGELOG.md` | v1.0.0 (initial, 13 moves from legacy lexicon-v7.1.js), v1.0.1 (rename from lexicon → spatial-composition) | Complete |
| `staging/` (30 files) | Staged candidate JSON files from mutation runs (C-007-001 through C-033-030, some missing) | Active staging queue |
| `review/Syntaxis-Spatial-Composition-staging-2026-07-28.md` | Human review artifact for 3 candidates from 2026-07-28 batch (C-007-001, C-007-002, C-007-003) | Complete (1 approved: C-007-003, 1 pending: C-007-002, 1 rejected: C-007-001) |
| `review/renders/` | SVG/PNG renders of staged candidates for visual review (C-007-001 through C-007-003 with parent comparison renders) | Complete |

##### `packs/norns-lua/` (pattern pack)

| File | Description | Completeness |
|------|-------------|--------------|
| `pack.json` | Manifest: 5 entries, v1.0.0, type=pattern, governance (human-gated, growthMechanism=extraction-from-failures) | Complete |
| `patterns/norns-script-lifecycle.json` (2,820 bytes) | Lifecycle pattern: minimal script, rules, DO NOT list | Complete |
| `patterns/norns-params.json` (3,062 bytes) | Params pattern: declaring, reading/writing, groups, DO NOT list | Complete |
| `patterns/norns-engine-interface.json` (3,062 bytes) | Engine interface pattern | Complete |
| `patterns/norns-screen.json` (2,551 bytes) | Screen drawing pattern | Complete |
| `patterns/norns-clock.json` (2,820 bytes) | Clock/timing pattern | Complete |
| `CHANGELOG.md` | v1.0.0 — 5 entries packaged from validated SKILL.md files | Complete |
| `staging/.gitkeep` | Empty staging directory (pattern packs grow by extraction, not mutation) | Stub |
| `review/.gitkeep` | Empty review directory | Stub |

#### Scaffolds (`scaffolds/`)

| Scaffold | Files | Manifest | Completeness |
|----------|-------|----------|--------------|
| `norns-script/` | `PROJECT_NAME.lua` (template), `README.md` | `scaffold.json` with 2 variables, 2 files, full integrations (norns-lua pack, 2 hooks, confidence symbols, context budget 8K) | Complete |
| `design-engine/` | `engine.js`, `canvas.js`, `output.js`, `textures.js`, `config.json`, `package.json`, `README.md` | `scaffold.json` with 3 variables, 7 files, full integrations (spatial-composition pack, 2 hooks, codemap enabled, confidence symbols, context budget 12K) | Complete |
| `nodejs-generic/` | `index.js`, `test.js`, `package.json`, `eslint.config.mjs`, `.prettierrc`, `.gitignore`, `README.md` | `scaffold.json` with 2 variables, 7 files, full integrations (4 hooks, codemap enabled, confidence symbols, context budget 10K) | Complete |

#### Scripts (`scripts/`)

| File | Bytes | Description | Completeness |
|------|-------|-------------|--------------|
| `stage-and-review.js` | 4,808 | Generates candidates via mutation, scores them, writes to staging/, produces review artifact | Complete |
| `promote-reviewed.js` | 2,697 | Reads approved candidates from review artifact, promotes to live pack.json | Complete |
| `render-staged-svgs.js` | 13,271 | Renders staged candidates to SVG for visual review | Complete |
| `calibrate-scorer.js` | 11,615 | Runs structural scorer across all entries × multiple canvases/seeds, outputs calibration baseline | Complete |
| `run-ab-validation.js` | 19,383 | A/B validation harness for pattern packs: runs same model with-pack vs bare, scores violations | Complete |
| `scan-do-not-violations.js` | 35,640 | Auto-extraction scanner: loads DO NOT rules from pattern entries, parses session transcripts, detects violations | Complete |

#### Reports (`reports/`)

| File | Bytes | Description | Completeness |
|------|-------|-------------|--------------|
| `calibration-baseline.json` | 195,394 | Full calibration data: 14 entries × 6 canvases × 5 seeds = 420 runs, per-entry per-metric scores | Complete |
| `calibration-report.md` | 7,700 | Human-readable calibration summary: global avg 0.797, per-canvas, per-metric, per-entry breakdowns | Complete |
| `norns-lua-ab-validation-2026-08-10.md` | 51,722 | A/B validation report: 3 prompts × 2 runs, qwen2.5-coder:32b, verdict PASS (87.5% violation reduction) | Complete |
| `auto-extraction-signals.md` | 3,518 | Signal definition for DO NOT violation detection from session transcripts | Complete (defined, scanner implemented) |

#### Integrations (`integrations/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `design-engine/lexicon-syntaxis-adapter.js` | Backward-compatible adapter: loads spatial-composition pack via Syntaxis runtime, exposes legacy short move keys | Complete |
| `norns-coder/README.md` | Documentation for Norns Coder consumption path (JSON catalog, Lua dispatch, regeneration) | Complete |
| `norns-coder/generate-catalog.js` | Node script that regenerates `spatial-composition-catalog.json` from the live pack | Complete |
| `norns-coder/spatial-composition-catalog.json` (20,365 bytes) | Flattened, language-agnostic catalog for Norns Coder consumption | Complete |

### 2.2 Codemap Tool (`~/.openclaw/workspace/syntaxis/codemap/`)

| File | Lines | Description | Completeness |
|------|-------|-------------|--------------|
| `codemap.sh` | 778 | Full codemap generator: overview, module map, export surfaces (C/C++, Lua, Python, JS/TS, Rust, Go), dependency graph, type index, build targets, call graph | Complete |
| `callgraph.py` | 321 | Clang AST-based call graph extractor (requires python3, clang, universal-ctags) | Complete |
| `README.md` | — | Full documentation: problem, solution, usage, output size examples, design decisions, limitations, future work | Complete |
| `TODO.md` | — | Follow-up work tracking: 3 enhancement cards, 2 already-tracked items, 3 minor/future items | Complete |
| `sample-aleph-codemap.md` | ~1,030 lines | Sample codemap output from aleph codebase (1244 files, ~12.5K tokens) | Complete |
| `sample-aleph-callgraph.md` | — | Sample call graph output | Complete |

### 2.3 Pre-Validation Hooks (`~/.openclaw/workspace/hooks/`)

| File | Bytes | Description | Blocking | Completeness |
|------|-------|-------------|----------|--------------|
| `lua-syntax-check.sh` | 1,392 | Lua syntax validation via `luac -p` | Yes | Complete |
| `js-lint-check.sh` | 2,693 | JS/TS lint via `eslint` | Yes | Complete |
| `import-resolution-check.sh` | 7,761 | Resolves `require`/`include`/`import` paths for Lua and JS/TS | Yes | Complete |
| `ts-type-check.sh` | 3,568 | TypeScript type checking via `tsc --noEmit` | Yes | Complete |
| `statement-detection-check.sh` | 5,914 | Detects debug statements (`console.log`, `print`, `debugger`) | Configurable | Complete |
| `format-check.sh` | 6,557 | Prettier format check (multi-file, `--dir` mode) | Non-blocking | Complete |
| `hook-chain.sh` | 5,548 | Runs multiple hooks in sequence per file type, stops on first blocking failure | Wrapper | Complete |
| `hook-retry-loop.sh` | 11,237 | Automated retry loop: runs hook → sends correction to agent → retries up to 3× → escalates | Wrapper | Complete |
| `test-retry-loop.sh` | 7,994 | Unit test suite (8 tests) | Test | Complete |
| `integration-test-retry-loop.sh` | 8,993 | Integration test suite (12 assertions) | Test | Complete |

### 2.4 Confidence Scorer (`~/.openclaw/workspace/polly-router/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `src/confidenceScorer.ts` (~482 lines) | Five weighted checks: import validity (0.25), type consistency (0.20), API call validity (0.20), code structure (0.20), hallucination markers (0.15). Produces 0–1 score, tier label, shouldEscalate flag | Complete |
| `tests/confidenceScorer.test.ts` | Test suite | Complete |
| `dist/confidenceScorer.js` | Compiled output | Complete |

### 2.5 Specs (`~/.openclaw/workspace/specs/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `pre-validation-hooks.md` | Full hook spec: problem, design, lifecycle, hook definition format, registration, categories, implementation surface | Complete |
| `rfc-retry-loop.md` | RFC for automatic retry loop (shell wrapper implemented, core feature proposed) | Complete |
| `rfc-after-tool-validation.md` | RFC for future OpenClaw `after_tool_validation` typed plugin hook | Complete (RFC) |

### 2.6 Skills (`~/.openclaw/workspace/skills/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `pre-validation-hooks/SKILL.md` | Skill doc with purpose, when-to-use, hook lifecycle, available hooks, retry loop usage, procedure, DO NOT list, "adding new hooks" guide | Complete |
| `pre-validation-hooks/scripts/` | Copies of 8 hook scripts | Complete |

### 2.7 Polly-Router Integration (`~/.openclaw/workspace/projects/polly/.context/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `syntaxis-router-integration-spec.md` | Integration spec: architecture, capability manifest format, lifecycle, router behavior, model assignments, implementation phases | Draft (§7 TODO references this survey) |

### 2.8 Audit (`~/.openclaw/workspace/audits/`)

| File | Description | Completeness |
|------|-------------|--------------|
| `engine-audit-lexicon-syntaxis.md` | Engine audit (2026-08-02): agents, project structure, REGISTRY status, recommendations | Complete |

### 2.9 iCloud Drive

| File | Description | Completeness |
|------|-------------|--------------|
| `_review/Syntaxis-Lexicon-staging-2026-08-10.md` | Staging review artifact (could not read — iCloud symlink error) | Exists |

### 2.10 Memory / Daily Logs referencing Syntaxis

| File | Description |
|------|-------------|
| `memory/dreaming/light/2026-07-01.md` | Early Syntaxis concept references |
| `memory/dreaming/light/2026-08-03.md` | Syntaxis development notes |
| `memory/dreaming/light/2026-08-11.md` | Recent Syntaxis work |
| `memory/dreaming/light/2026-08-12.md` | Current Syntaxis state |
| `memory/2026-07-04.md` | Early project reference |
| `memory/weekly-2026-W27.md` | Weekly summary mentioning Syntaxis |
| `MEMORY.md` | Main memory file referencing Syntaxis |

### 2.11 Cron Jobs referencing Syntaxis

| File | Description |
|------|-------------|
| `scripts/crons/repertoire-growth.sh` | Weekly growth pipeline: runs stage-and-review.js, announces to Telegram |
| `scripts/crons/technique-expansion-loop.sh` | Deprecated (neutralized, exits 1) |
| `scripts/crons/quarterly-review.js` | Quarterly review referencing Syntaxis |
| `scripts/crons/repertoire-growth.log` (in `logs/`) | Growth pipeline logs |

---

## 3. Capability Domains

### 3.1 Domain: Coding

| Task Type | Status | Pack/Scaffold | Model Assignment | Completeness |
|-----------|--------|---------------|-------------------|--------------|
| norns-scripts (Lua) | **active** | `norns-lua` pattern pack (5 entries, 11,868 chars), `norns-script` scaffold, 2 hooks (lua-syntax, import-resolution) | qwen2.5-coder:32b (per integration spec) | **Complete** — pack built, A/B validated (87.5% violation reduction), scaffold with full integrations, hooks operational |
| spatial-composition (design engine) | **active** | `spatial-composition` technique pack (13 canonical + 2 derived moves), `design-engine` scaffold, 2 hooks (js-lint, format) | (consumer-dependent, not model-routed) | **Complete** — pack built, calibration baselined (avg 0.797), mutation pipeline operational, 1 derived entry promoted, adapter backward-compatible |
| nodejs-generic | **active** | `nodejs-generic` scaffold, 4 hooks (js-lint, format, import-resolution, statement-detection) | (no pack assigned) | **Complete** — scaffold with full integrations, no domain pack needed |
| avr32-firmware | **declared in integration spec only** | none | qwen2.5-coder:32b (per integration spec) | **Stub** — no pack, no scaffold, no hooks. Declared as a capability in the router integration spec but nothing built |
| python-data | **declared in integration spec only** | none | qwen2.5-coder:32b (per integration spec, status=beta) | **Stub** — no pack, no scaffold. Declared in integration spec as beta |

### 3.2 Domain: General

| Task Type | Status | Pack/Scaffold | Model Assignment | Completeness |
|-----------|--------|---------------|-------------------|--------------|
| summarization | **declared in integration spec** | none | muse-glimmer (per integration spec) | **Stub** — no Syntaxis tooling built |
| email-drafting | **declared integration spec** | none | muse-glimmer (per integration spec) | **Stub** — no Syntaxis tooling built |

### 3.3 Cross-cutting Tools (not domain-specific)

| Tool | Completeness | Notes |
|------|--------------|-------|
| Codemaps | **Complete** — 778-line shell script + 321-line Python call graph extractor, tested on aleph codebase (1244 files), multi-language support (C/C++, Lua, Python, JS/TS, Rust, Go) | Enhancement backlog: section-based output, diff mode, norns prototype |
| Pre-validation hooks | **Complete** — 6 individual hooks + 2 wrappers + 2 test suites, skill doc written | Delivered as workspace-level infrastructure, not inside `projects/syntaxis/` |
| Confidence scoring | **Complete** — 482-line TypeScript implementation in Polly-Router, 5 weighted checks, tier system, escalation threshold | Lives in `polly-router/src/`, not `projects/syntaxis/` |
| Scaffolds | **Complete** — 3 reference scaffolds with full integration declarations, runtime loader + test suite | Runtime supports load, list, instantiate, integrations |
| Context budgets | **Complete** — 240-line calculator + 366-line test suite, 6 allocation categories, trim order, starvation detection | Runtime integration via `runtime.calculateBudget()` |
| Capability manifest (`capabilities.yaml`) | **Not yet created** | Router integration spec defines the format but the file does not exist at `~/.openclaw/workspace/syntaxis/capabilities.yaml` |

---

## 4. Model Assignments

From the Polly-Router integration spec (DRAFT, not yet implemented):

| Domain | Task Types | Local Model | Cloud Fallback |
|--------|-----------|-------------|----------------|
| General | summarization, drafting, email | Muse-Glimmer | Ollama Pro Kimi K2.7 (or K3) |
| Coding | norns-scripts, avr32-firmware, python-data | Qwen 2.5 Coder 32B (local) | Ollama Pro GLM 5.2 |

These are **declared in the spec only** — the `capabilities.yaml` manifest file does not yet exist. The router integration is not yet implemented.

---

## 5. Manifests, Registries, and Index Files

| File | Type | Status |
|------|------|--------|
| `projects/syntaxis/packs/spatial-composition/pack.json` | Pack manifest | Complete (v1.0.0, 15 entries) |
| `projects/syntaxis/packs/norns-lua/pack.json` | Pack manifest | Complete (v1.0.0, 5 entries) |
| `projects/syntaxis/scaffolds/norns-script/scaffold.json` | Scaffold manifest | Complete (v1.0.0) |
| `projects/syntaxis/scaffolds/design-engine/scaffold.json` | Scaffold manifest | Complete (v1.0.0) |
| `projects/syntaxis/scaffolds/nodejs-generic/scaffold.json` | Scaffold manifest | Complete (v1.0.0) |
| `~/.openclaw/workspace/syntaxis/capabilities.yaml` | Capability manifest (router) | **Does not exist** — defined in spec but not created |
| `projects/syntaxis/SPEC.md` | Framework spec | Complete (v2.0.0-draft) |
| `projects/syntaxis/API.md` | API reference | Complete |

---

## 6. Growth Pipeline Status

### Spatial Composition (technique pack)
- **Mutation engine:** Operational (pairwise-interleave blender in runtime)
- **Structural scorer:** Operational (6 metrics: coverage, marginSafety, overlap, roleDiversity, complexity, determinism)
- **Calibration:** Baseline established (avg 0.797, 420 runs)
- **Staging queue:** 30 candidate files staged
- **Human review:** 1 batch reviewed (3 candidates), 1 promoted (C-007-003), 1 approved-pending (C-007-002), 1 rejected (C-007-001)
- **Cron job:** Weekly repertoire growth (Mondays 9am ET) → `repertoire-growth.sh` → stage-and-review.js → Telegram announce
- **Known issue:** `convergent-stream` scores below promotion threshold (avg 0.540)

### Norns Lua (pattern pack)
- **Growth mechanism:** Extraction from failures (not mutation)
- **Auto-extraction scanner:** Operational (`scan-do-not-violations.js`, 35,640 bytes)
- **A/B validation:** Complete (87.5% violation reduction, PASS verdict)
- **Inbox:** `~/.openclaw/workspace-norns-specialist/lexicon-inbox.md` with folded corrections + auto-extracted candidates
- **Remaining:** Ground-truth testing on norns hardware; multi-seed study; Lua AST parser for validation checker

---

## 7. Completeness Summary

| Tool | Implementation | Tests | Docs | Integration | Overall |
|------|---------------|-------|------|-------------|---------|
| Packs (technique) | Complete | Via calibration | Complete | Design-engine adapter complete | **Complete** |
| Packs (pattern) | Complete | A/B validated | Complete | Norns specialist operational | **Complete** |
| Codemaps | Complete (778+321 lines) | Sample output | Complete (README + TODO) | Standalone CLI | **Complete** |
| Pre-validation hooks | Complete (10 scripts) | Unit + integration tests | Complete (spec + RFC + skill) | Workspace-level, scaffold-declared | **Complete** |
| Confidence scoring | Complete (482 lines TS) | Test suite | In SPEC §6 | Polly-Router (not yet wired) | **Complete (reference)** |
| Scaffolds | Complete (3 scaffolds) | 400-line test suite | Complete (spec + API) | Runtime loader complete | **Complete** |
| Context budgets | Complete (240 lines) | 366-line test suite | Complete (spec + API) | Runtime integration | **Complete** |
| Polly-Router integration | Draft spec only | — | Draft spec | Not implemented | **Draft** |
| Capability manifest | Not created | — | Format defined in spec | Not created | **Not started** |

---

## 8. Key Findings

1. **Three of six tools are fully implemented and operational.** Packs, codemaps, and pre-validation hooks are working with real test output, calibration data, and A/B validation results.

2. **Scaffolds and context budgets are complete with reference implementations and test suites.** Three scaffold templates exist with full integration declarations wiring them to packs, hooks, confidence symbols, and budget defaults.

3. **Confidence scoring is complete but lives in Polly-Router, not Syntaxis.** The implementation is in `~/.openclaw/workspace/polly-router/src/confidenceScorer.ts`. It is not yet wired into the actual routing pipeline.

4. **The Polly-Router integration is a DRAFT spec only.** The `capabilities.yaml` manifest file does not exist. The routing logic is not implemented. The spec's §7 explicitly says "TODO: Populate from the survey subagent results" — referring to this survey.

5. **Two packs are complete and operational:**
   - `spatial-composition` (technique): 13 canonical + 2 derived moves, mutation pipeline, structural scoring, calibration baseline, human-gated promotion verified.
   - `norns-lua` (pattern): 5 entries, A/B validated (87.5% violation reduction), auto-extraction scanner operational.

6. **Two declared task types have no tooling:** `avr32-firmware` and `python-data` are mentioned in the integration spec but have no packs, scaffolds, or hooks. `summarization` and `email-drafting` in the general domain are similarly bare.

7. **The project has 108 files** across the `projects/syntaxis/` directory, plus implementations in `~/.openclaw/workspace/syntaxis/codemap/`, `~/.openclaw/workspace/hooks/`, `~/.openclaw/workspace/specs/`, `~/.openclaw/workspace/skills/pre-validation-hooks/`, and `~/.openclaw/workspace/polly-router/src/`.

8. **Nothing exists in the vault.** All Syntaxis material is in the workspace or iCloud Drive.

9. **Staging queue has 30 unreviewed candidates** from the 2026-08-09 growth run. Only 3 have been through human review (2026-07-28 batch). The weekly cron job is scheduled but the first run hasn't happened yet (or hasn't been logged).

10. **SPEC v2.0.0-draft** (2026-08-12) is the canonical framework document. It covers all six tools, the integration matrix, open-source path, and migration strategy. It is still a draft — the tool-suite backlog cards (codemaps, hooks, confidence, scaffolds, budgets) were the prerequisites for the SPEC v2 synthesis, and they are now all complete.