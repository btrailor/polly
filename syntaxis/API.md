# Syntaxis API Surface — Consuming Agents

Quick reference for agents and engines that consume Syntaxis tools through the reference runtime.

## 1. Packs — JavaScript / Node.js runtime

### Load a pack

```js
const { SyntaxisRuntime } = require('./runtime/js/syntaxis-runtime');
const runtime = new SyntaxisRuntime('~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition');
```

### List entries

```js
runtime.list({ deprecated: false, type: 'technique' });
// => [{ id, name, type, techniqueIds, parents, deprecated }]
```

### Get and apply a single entry

```js
const entry = runtime.get('asymmetric-balance');
const zones = runtime.apply('asymmetric-balance', {
  width: 1200,
  height: 1600,
  seed: 123,
  plan: { strategy: 'asymmetric', density: 'medium' }
});
```

### Apply many entries

```js
const results = runtime.batch(
  ['asymmetric-balance', 'triangulation', 'radial-expansion'],
  { width: 1200, height: 1600, seed: 1 }
);
// => { 'asymmetric-balance': [...zones], 'triangulation': [...zones], ... }
```

### Inject pattern entries (pattern packs)

```js
runtime.inject();  // returns all pattern bodies as a string
runtime.inject(['norns-script-lifecycle', 'norns-params']);  // specific entries
```

### Mutate the live pack (technique packs)

```js
const candidates = runtime.mutate({ count: 20, seed: 1 });
// => [{ id, name, derivation: { parents, seed, mode }, score: { score, report } }]
```

### Score an entry

```js
const { score, report } = runtime.score('asymmetric-balance', {
  widths: [600, 1200],
  heights: [800, 1600],
  seeds: [1, 2, 3]
});
```

### Stage and promote candidates

```js
runtime.stage(candidate);
// writes to packs/spatial-composition/staging/candidate-<id>.json

runtime.promote('candidate-001');
// moves candidate into live pack.json entries
```

### Verify manifest

```js
runtime.verifyManifest();
// throws SyntaxisError if manifest is invalid
```

## 2. Packs — CLI scripts

### Generate and stage candidates for review

```bash
node scripts/stage-and-review.js \
  --pack ~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition \
  --count 20 \
  --seed 1 \
  --review-dir ~/Library/Mobile\ Documents/com~apple~CloudDocs/Documents/_review/
```

### Promote reviewed candidates

```bash
node scripts/promote-reviewed.js \
  --pack ~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition \
  --review ~/Library/Mobile\ Documents/com~apple~CloudDocs/Documents/_review/Syntaxis-Spatial-Composition-staging-YYYY-MM-DD.md
```

Both scripts support `--dry-run` to preview changes.

### Ground-truth harness (CLI)

`scripts/ground_truth_harness.js` measures a pack's live checks against a
ground-truth corpus and exits non-zero when the pack is not trustworthy.

```bash
node scripts/ground_truth_harness.js                      # human-readable + exit code
node scripts/ground_truth_harness.js --json               # the numbers, exit 0
node scripts/ground_truth_harness.js --pack aleph-bees
node scripts/ground_truth_harness.js --rebuild            # stage, validate, then promote
```

| Flag | Meaning |
|------|---------|
| `--pack <id>` | Pack to measure. Resolved through `scripts/pack_resolver.js`; defaults to `creative-prose`. |
| `--json` | Emit the summary as JSON. **Exits 0** — the JSON is the result, and a consumer reads the numbers from it. |
| `--rebuild` | Rebuild the corpus: stage it, validate it, and promote it **only** if it reproduces the tracked corpus. A rejected or failed rebuild leaves the tracked corpus byte-identical. |
| `--report <path>` | Use a specific A/B report as the rebuild source instead of the auto-picked one. |
| `--baseline <path>` | Use a specific baseline instead of `<pack>/validation-baseline.json`. |
| `--tmp <path>` | Refresh the shared corpus copy at `<path>` instead of `/tmp/corpus.json`. Only a **promoted** prose-filter rebuild refreshes it. |
| `--no-tmp` | Do not refresh the shared copy at all. |

Exit codes: `0` = ran, live checks within tolerance (always `0` in `--json`
mode); `1` = a check is outside tolerance, or the harness could not run.

The harness reads the corpus shape **structurally** — never by pack name and
never by output length — and reports mechanical sensitivity and corpus
sensitivity separately, because a rule with no mechanical check can never be
caught and hiding it inside one ratio would flatter the pack.

### Ground-truth corpus builder (CLI)

`scripts/build_ground_truth.js` rebuilds the tracked corpus from the tracked
A/B reports.

```bash
node scripts/build_ground_truth.js                      # rebuild + refresh /tmp/corpus.json
node scripts/build_ground_truth.js --check              # verify, write nothing
node scripts/build_ground_truth.js --out <path>         # write the candidate elsewhere
node scripts/build_ground_truth.js --tmp <path>         # refresh the shared copy elsewhere
node scripts/build_ground_truth.js --ref <path>         # take the reference corpus from <path>
```

| Flag | Meaning |
|------|---------|
| `--out <path>` | Where to write the corpus. Defaults to `packs/creative-prose/ground-truth.json`. |
| `--check` | Verify only; writes nothing and does not refresh the shared copy. |
| `--tmp <path>` | Refresh the shared copy at `<path>` instead of `/tmp/corpus.json`. Redirects both the read and the write. |
| `--no-tmp` | Do not refresh the shared copy. |
| `--ref <path>` | Take the reference corpus from `<path>`. **Authoritative or it fails** — see below. |

**An explicit `--ref` is authoritative or it fails.** The reference supplies
the blocks, the judgement **and** the `groundTruthFile`. The output file's own
metadata does *not* displace it: in a staged rebuild `--out` is a CANDIDATE,
and a stale candidate judgement must not overwrite the reading the reference
was read for. A missing, malformed, corpus-less or judgement-less reference
exits `1` and writes **nothing** — never a silent fallback to the output file
or to `/tmp`, which would report success for a rebuild of a *different*
corpus.

Exit codes: `0` = corpus built or verified; `1` = error (including an invalid
explicit `--ref`).

## 3. Scaffolds — JavaScript / Node.js

### Load scaffolds

```js
const { SyntaxisScaffolds } = require('./runtime/js/syntaxis-runtime');

const scaffolds = new SyntaxisScaffolds('~/.openclaw/workspace/projects/syntaxis/scaffolds');
scaffolds.load();
```

### List available scaffolds

```js
scaffolds.list();
// => [{ id, name, description, version, fileCount }]
```

### Get a scaffold manifest

```js
const manifest = scaffolds.get('norns-script');
```

### Instantiate a scaffold

```js
scaffolds.instantiate('norns-script', '/target/project/dir', {
  PROJECT_NAME: 'my-script',
  ENGINE_NAME: 'SoftCut'
});
// Copies all files, substitutes variables, runs postInstantiate commands.
// Returns { files: [...], commands: [...], hooks: {...} }
//
// Variable values are treated as untrusted:
//   - a resolved source or target path that escapes its directory throws
//     SCAFFOLD_PATH_ESCAPE
//   - a value that fails its declared `pattern` throws SCAFFOLD_VARIABLE_INVALID
//   - values interpolated into postInstantiate commands are shell-escaped
```

### Get integration declarations

```js
const integrations = scaffolds.integrations('norns-script');
// => { packs: [...], hooks: [...], codemap: {...}, confidence: {...}, contextBudget: {...} }
```

## 4. Context budgets — JavaScript / Node.js

### Calculate token allocations

```js
const { ContextBudget } = require('./runtime/js/contextBudget');

const result = ContextBudget.calculate({
  modelWindow: 8192,
  domain: 'norns',
  scaffoldId: 'norns-script',   // optional: look up scaffold defaults
  packs: [                       // loaded pack entries with token estimates
    { id: 'norns-script-lifecycle', tokenSize: 450 },
    { id: 'norns-params', tokenSize: 300 },
  ],
  codemap: { mode: 'compact', tokenSize: 4700 },
  hooks: [                       // hook descriptors with token estimates
    { name: 'lua-syntax-check', tokenSize: 100 },
  ],
  systemPrompt: 800,
  taskPayload: 500,
  outputReserve: 819,            // optional, defaults to 10% of modelWindow
});

// result.allocations: { patterns, codemap, system, conversation, task, output }
// result.total: sum of all allocations
// result.warnings: string[]
```

### Calculate via runtime (with scaffold and pack lookups)

```js
const result = runtime.calculateBudget({
  modelWindow: 8192,
  scaffoldId: 'norns-script',
  // packs are loaded from the runtime's loaded packs
  codemap: { mode: 'compact', tokenSize: 4700 },
  systemPrompt: 800,
  taskPayload: 500,
});
```

## 5. Codemaps — CLI

### Generate a full codemap

```bash
./codemap.sh /path/to/codebase --out codemap.md
```

### Generate a compact codemap

```bash
./codemap.sh /path/to/project --no-deps --no-types --max-sigs 200 --out compact-codemap.md
```

### Generate just the call graph

```bash
python3 callgraph.py /path/to/codebase --max-edges 200 --out callgraph.md
```

### Options

```
--max-sigs N       Maximum function signatures (default: 400)
--max-deps N       Maximum dependency edges (default: 200)
--max-types N      Maximum type definitions (default: 150)
--no-deps          Skip dependency graph
--no-types         Skip type index
--no-callgraph     Skip call graph section
--max-callgraph N  Maximum call graph edges (default: 200)
--out FILE         Write to file instead of stdout
```

## 6. Pre-validation hooks — CLI

### Run a single hook

```bash
./hooks/lua-syntax-check.sh /path/to/file.lua
# Exit 0 = pass, Exit 1 = fail (with diagnostic output)
```

### Run a hook chain

```bash
./hooks/hook-chain.sh /path/to/file.lua
# Runs: lua-syntax-check → import-resolution → statement-detection
# Stops on first blocking failure. Non-blocking hooks run last.
```

### Run the retry loop (automatic correction)

```bash
./hooks/hook-retry-loop.sh \
  --file /path/to/file.lua \
  --hook ./hooks/hook-chain.sh \
  --session-key agent:main:session-123 \
  --max-retries 3 \
  --workboard-card <card-id>
```

### Custom hook chain

```bash
HOOK_CHAIN="lua-syntax-check.sh import-resolution-check.sh" \
  ./hooks/hook-chain.sh /path/to/file.lua
```

## 7. Confidence scoring — TypeScript / Node.js

### Score model output

```ts
import { score } from './confidenceScorer.js';

const signal = score(modelOutput, {
  knownImports: ['fs', 'path', 'express', ...],
  knownApiCalls: ['fetch', 'console.log', ...],
  knownTypes: ['string', 'number', 'Buffer', ...],
  escalationThreshold: 0.45,  // optional, default 0.45
});

if (signal.shouldEscalate) {
  // fall through to next provider
}

console.log(signal.score);    // 0.0 – 1.0
console.log(signal.tier);     // 'high' | 'medium' | 'low' | 'very-low'
console.log(signal.checks);   // per-check detail
```

### Score with domain-specific known symbols (from scaffold)

```ts
// Known symbols and imports come from the scaffold's integrations.confidence
const signal = score(modelOutput, {
  knownImports: scaffold.integrations.confidence.knownImports,
  knownApiCalls: scaffold.integrations.confidence.knownSymbols,
  knownTypes: ['string', 'number', ...],
});
```

## 8. Pack manifest access (language-agnostic)

Any runtime can read `pack.json` directly. Entry contracts:

- Canonical entry: `{ id, module }` → load the module and resolve the entry by id.
- Derived entry: `{ id, derivation: { parents, seed, mode } }` → reconstruct using the pack's blender.

## 9. Lua / Norns Coder consumption path

Norns Coder can consume Spatial Composition as a JSON catalog:

```lua
local pack = json.decode(io.open('packs/spatial-composition/pack.json'):read('*a'))
for _, entry in ipairs(pack.entries) do
  -- select by techniqueIds or strategy
  -- call a Lua port of the desired move, or dispatch to a Norns drawing routine
end
```

A full Lua runtime port is not required to start; the manifest is the contract.

## 10. Error codes

| Code | Meaning |
|------|---------|
| `MANIFEST_INVALID` | `pack.json` fails schema validation. |
| `ENTRY_NOT_FOUND` | Requested id does not exist in the manifest. |
| `MODULE_LOAD_FAILED` | Could not load the module for a canonical entry. |
| `DERIVATION_FAILED` | Could not reconstruct a derived entry from its parents. |
| `SCORE_FAILED` | Structural scorer threw an exception. |
| `STAGE_FAILED` | Could not write a staged candidate. |
| `PROMOTE_UNAPPROVED` | Attempted to promote a candidate without explicit approval. |
| `SCAFFOLD_NOT_FOUND` | Requested scaffold id does not exist. |
| `SCAFFOLD_MANIFEST_INVALID` | `scaffold.json` fails schema validation. |
| `SCAFFOLD_FILE_MISSING` | A declared source file does not exist. |
| `SCAFFOLD_VARIABLE_MISSING` | A required variable was not provided. |
| `SCAFFOLD_VARIABLE_INVALID` | A resolved variable value failed its declared pattern. |
| `SCAFFOLD_PATH_ESCAPE` | A resolved source or target path escapes its own directory. |
| `SCAFFOLD_INSTANTIATE_FAILED` | File copy or post-instantiate command failed. |

## 11. Context object passed to `apply`

```ts
{
  plan?: object;      // consumer-specific plan/strategy/density hints
  seed?: number;      // RNG seed; used if rng is not provided
  width: number;      // canvas/output width
  height: number;     // canvas/output height
  rng?: object;       // optional SeededRandom-compatible interface
}
```

The runtime provides a default `rng` if none is supplied. The `rng` interface is:

```ts
{
  random(): number;                 // [0, 1)
  range(min: number, max: number): number;
  bool(p: number): boolean;
  pick<T>(arr: T[]): T;
  randomInt(min: number, max: number): number;
}
```

All consuming agents should pass the same `seed` when they want deterministic output.