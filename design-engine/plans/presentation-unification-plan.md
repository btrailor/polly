# Presentation Engine / Flyer Engine Unification Plan — Phase 1

**Scope:** Phase 1 only. No code changes in `design/engines/presentation/` or `sketches/`.
**Goal:** Identify the exact gap causing same-sensibility / same-layout repetition in the Presentation Engine and propose the smallest refactor that borrows the flyer engine’s decision-tree vocabulary.

---

## 1. Current Presentation Engine Architecture

### 1.1 Files and responsibilities

| File | What it does |
|------|--------------|
| `presentation-engine.js` | Entry point. Validates `PresentationInput`, builds a `DeckManifest`, loops over slides, derives per-slide seed, loads palette, builds a `composition` object from `slide.role`, calls `CompositionEngine.compose(...)`, converts returned zones into slide-space unit zones, and hands off to `slide-renderer.js`. |
| `lib/palette-loader.js` | Loads a palette keyed by sensibility; falls back to sensible defaults. |
| `lib/layout-strategies.js` | Exports `presentationStrategyResolver`. It maps a `plan.composition.strategy` string to one of the five strategy functions in `composition-strategies.js` and currently returns a default strategy if none is found. |
| `lib/composition-strategies.js` | Five named strategies (`grid`, `monumental`, `asymmetric`, `flow`, `void`). Each is a hand-written function that partitions the slide into unit zones (headline, body, art, caption) using a fixed split ratio. The only variation comes from `plan.composition.density` (number of body zones) and `plan.composition.placement` (which is ignored or only lightly mapped). |
| `lib/slide-composition.js` | A large standalone composition library imported by the renderer. It contains its own grid/strategy logic, role-based layout templates (`title`, `section`, `body`, `image+text`, `contrast`, `closing`), and text-safe-zone computation. It is largely independent of the shared `CompositionEngine` path. |
| `lib/slide-renderer.js` | Consumes the slide zones + slide narrative + palette and emits the final SVG. It calls `slide-composition.js` to compute the actual art/text layout, overlays texture, and renders headline/body/caption text. |
| `lib/slide-grid.js` | Lower-level responsive grid helpers used by `slide-composition.js` to snap rectangles to a grid. |
| `lib/typography.js` / `lib/typography-system.js` | Legacy stubs and the newer shared typography integration. `presentation-engine.js` instantiates `TypographyEngine` and calls `render({ plan, target, zones })`, but the actual slide text is rendered inside `slide-renderer.js`. |
| `bin/generate.js` | CLI wrapper. Reads an input JSON, calls `PresentationEngine.generate(...)`, writes SVG files to a directory, and writes `manifest.json`. |

### 1.2 Data flow per slide

```
input.sensibility / input.seed
        │
        ▼
for each slide i:
  slideSeed = deriveSlideSeed(deckSeed, i)
  slidePalette = loadPalette(..., slideSensibility)
  composition = roleToComposition(slide.role)
        │
        ▼
  CompositionEngine.compose({
    seed: slideSeed,
    sensibility,
    palette,
    composition: { strategy, placement, density, balance },
    target: { width, height, margin, gutter: 0 },
    overrides: { vocabulary: { role }, meta: { slideRole, slideIndex } }
  })
        │
        ├──▶ createPlan(seed, sensibility, palette, composition, overrides)
        │       plan.vocabulary = { moves: [] }   ← hard-coded empty
        │
        ├──▶ strategyResolver(plan.composition)
        │       → picks from grid/monumental/asymmetric/flow/void
        │
        └──▶ strategy(plan, target) → zones
                    │
                    ▼
        presentation-engine.js maps zones → slideZones [{id, role, x,y,w,h,...}]
                    │
                    ▼
        renderSlide(slide, slideZones, palette, slideMood) → SVG
                    │
                    ▼
        slide-composition.js independently recomposes the slide
        from slide.role + available text + palette/mood
```

### 1.3 Key observation

The **shared `CompositionEngine`** currently uses `defaultStrategyResolver`, which is overridden by `presentationStrategyResolver`. However, the **renderer largely ignores those zones** and recomposes the slide from the slide role inside `slide-composition.js`. Therefore the presentation engine has *two* layout systems running in parallel: a thin shared one that returns generic zones, and a richer role-based one inside the renderer. They are not unified.

---

## 2. Flyer Engine Decision-Tree Architecture

The flyer engine under `sketches/` is built around a deterministic **decision tree** that is independent of canvas size until rendering time.

### 2.1 Core files

| File | Responsibility |
|------|----------------|
| `engine-v7.1.js` / `engine-v7.0.js` | Decision tree planner. Produces a plain JSON plan from seed + sensibility. |
| `lexicon-v7.1.js` | **Vocabulary / dispatch table.** Defines the legal moves, strategy-to-arrangement mappings, density-to-count mappings, anchorings, material/technique dispatch, and family-specific defaults. |
| `sensibility-v7.2.js` | Sensibility definitions: palette pools, typeface lists, technique filters, stroke/noise preferences, and the `SENSIBILITIES` dispatch table that maps a canonical sensibility name to its renderer/config. |
| `sensibility-configs.js` | Numerical constants per sensibility (counts, padding, flow-field parameters, etc.). |
| `typography-v7.3.js` | Typeface registry, line-height, and text-layout helpers used by renderers. |
| `family-renderers-v7.3.js` | Family-level renderer dispatcher (`CODE_RULE`, `SYSTEM_STRUCTURE`, `TEXTURE_NARRATIVE`). |
| `sensibility-renderer-v7.2.js` | Per-sensibility renderers that consume the plan and emit SVG/art. |

### 2.2 Decision tree data structures and function names

The hardened engine exposes these exact decision functions and constants:

```js
// Decision dictionaries (engine v7.0/v7.1)
const STRATEGIES = ['symmetric','asymmetric','radial','void','organic','flow','grid','monumental'];
const FIGURE_PLACEMENTS = ['center','peripheral','diagonal','scattered'];
const DENSITIES = ['sparse','medium','dense'];
const TEXT_ANCHORINGS = ['top','bottom','overlay','marginal'];

// Exported functions
chooseStrategy(rng, sensibility)          // weighted by STRATEGY_WEIGHTS[sensibility]
chooseFigurePlacement(rng, strategy)        // strategy → placement map
chooseDensity(rng, strategy)                // strategy → density weights
deriveCounts(density, family, rng)           // returns { figures, accents }
chooseTextAnchoring(rng, strategy, placement)
chooseFamily(sensibility)                    // FAMILY map → 'CODE_RULE' | 'SYSTEM_STRUCTURE' | 'TEXTURE_NARRATIVE'
choosePalette(rng) / chooseText(rng)        // sensibility-specific pools
isValidPlan(plan)

// Plan shape produced by DesignEngineV7.plan(sensibility)
{
  seed,
  sensibility,
  family,
  composition: {
    strategy,      // from STRATEGIES
    placement,     // from FIGURE_PLACEMENTS
    density,       // from DENSITIES
    anchoring,     // from TEXT_ANCHORINGS
    counts: { figures, accents },
    effect         // textual description of spatial effect
  },
  rendering: {
    palette,       // palette name
    colors: [],     // actual hex colors
    text,          // poetic text string
    materialNotes
  },
  meta: { engineVersion, stage }
}
```

### 2.3 Lexicon details

`lexicon-v7.1.js` exposes a `dispatchTable` object keyed by strategy and placement:

```js
const dispatchTable = {
  symmetric:   { center: [...], scattered: [...] },
  asymmetric:  { peripheral: [...], diagonal: [...], scattered: [...] },
  radial:      { center: [...], peripheral: [...] },
  void:        { peripheral: [...], marginal: [...] },
  organic:     { scattered: [...], peripheral: [...], center: [...] },
  flow:        { diagonal: [...], scattered: [...], peripheral: [...] },
  grid:        { center: [...], scattered: [...] },
  monumental:  { center: [...], peripheral: [...] }
};
```

Inside each cell is an array of **move descriptors** — objects with `move`, `family`, `technique`, `shape`, and `params`. The renderer uses these moves to place figures and accents.

Density maps to counts by family:

```js
const densityCountMap = {
  sparse:  { CODE_RULE: [2,3], SYSTEM_STRUCTURE: [2,4], TEXTURE_NARRATIVE: [2,3] },
  medium:  { CODE_RULE: [3,5], SYSTEM_STRUCTURE: [4,6], TEXTURE_NARRATIVE: [3,5] },
  dense:   { CODE_RULE: [5,8], SYSTEM_STRUCTURE: [6,10], TEXTURE_NARRATIVE: [5,8] }
};
```

### 2.4 Why it does not repeat

Because the plan is produced by **chained weighted random choices** (`strategy → placement → density → anchoring`), two slides with the same seed and sensibility produce the *same* plan (determinism), but **two different seeds** almost always produce different spatial layouts. The same is true even within the same sensibility because the strategy weights only *bias* the choice; they do not pin it.

---

## 3. The Gap Causing Same-Sensibility-Same-Layout Repetition

### 3.1 The Presentation Engine does not use the flyer vocabulary

1. `composition` is built from `slide.role`, not from a stochastic decision tree:

   ```js
   function roleToComposition(role) {
     const map = {
       title:     { strategy: 'monumental', placement: 'center', density: 'medium', balance: 'symmetric' },
       section:   { strategy: 'grid',         placement: 'center', density: 'medium', balance: 'symmetric' },
       body:      { strategy: 'grid',         placement: 'left',   density: 'medium', balance: 'asymmetric' },
       'image+text': { strategy: 'asymmetric', placement: 'left', density: 'medium', balance: 'asymmetric' },
       contrast:  { strategy: 'asymmetric', placement: 'split',  density: 'medium', balance: 'asymmetric' },
       closing:   { strategy: 'monumental', placement: 'center', density: 'medium', balance: 'symmetric' },
     };
     return map[role] || map.body;
   }
   ```

   This means every `body` slide has the exact same `strategy`, `placement`, `density`, and `balance`. The per-slide seed is only used inside the strategy implementation to nudge coordinates slightly — not to choose a fundamentally different layout.

2. The shared `CompositionEngine.resolveVocabulary()` currently returns `{ moves: [] }`. There is no integration with `lexicon-v7.1.js`.

3. `presentationStrategyResolver` only keys off `plan.composition.strategy`, so any two slides with the same role get the exact same strategy function and, because the strategy functions are deterministic (no RNG), the same zone tree.

4. The renderer (`slide-composition.js`) also keys off `slide.role` and uses fixed role templates, so the final visual output is highly repetitive across slides of the same role.

### 3.2 Manifest evidence

`AUDIT_EXISTING_ENGINE.md` calls this out explicitly:

> *“The current solver is a stub. Every strategy returns a single full-canvas zone or a hand-coded 2-zone split. There is no per-sensibility weighting, no density-driven count model, and no vocabulary of moves. This is the root cause of same-sensibility-same-layout.”*

> *“Presentation and flyer engines both produce plans, but they use different vocabulary, different strategy sets, and different zone layouts. The Presentation Engine never invokes the flyer decision tree.”*

### 3.3 Where variation currently lives

- Seed is consumed but not used to choose strategy/arrangement.
- The only per-seed variation is inside `slide-composition.js` random texture/color placement, which is cosmetic rather than compositional.
- Different roles give different templates, but the same role gives the same template.

---

## 4. Refactor Proposal

### 4.1 Principle

Keep the Presentation Engine’s role-to-content mapping (it is useful for slide narrative), but **seed the compositional vocabulary from the flyer decision tree**. The role should *constrain or weight* the tree, not replace it.

### 4.2 New / changed modules

#### A. New shared module: `design/system/shared/flyer-vocabulary/`

Create a small adapter that exposes the flyer decision functions without dragging in the renderer:

```
design/system/shared/flyer-vocabulary/
  index.js              → re-exports the public vocabulary API
  decision-tree.js      → wraps engine-v7.x decision functions
  lexicon.js            → wraps lexicon-v7.1 dispatchTable + densityCountMap
  strategy-weights.js   → wraps STRATEGY_WEIGHTS by sensibility
```

Contents (conceptual):

```js
// decision-tree.js
const {
  chooseStrategy, chooseFigurePlacement, chooseDensity,
  chooseTextAnchoring, deriveCounts, chooseFamily,
  STRATEGIES, FIGURE_PLACEMENTS, DENSITIES, TEXT_ANCHORINGS
} = require('../../../../sketches/engine-v7.1.js');

function buildCompositionPlan(seed, sensibility, roleConstraints = {}) {
  const rng = new SeededRandom(seed);          // shared rng or local
  const strategy = roleConstraints.strategy || chooseStrategy(rng, sensibility);
  const placement = roleConstraints.placement || chooseFigurePlacement(rng, strategy);
  const density = roleConstraints.density || chooseDensity(rng, strategy);
  const anchoring = roleConstraints.anchoring || chooseTextAnchoring(rng, strategy, placement);
  const family = chooseFamily(sensibility);
  const counts = deriveCounts(density, family, rng);
  return { strategy, placement, density, anchoring, family, counts };
}
```

> **Important:** Because Phase 1 forbids code changes in `sketches/`, this adapter assumes `engine-v7.1.js` already exports the needed functions (v7.0 does). If v7.1 does not export them, Phase 2 can either (a) add exports to v7.1 or (b) import from v7.0.

#### B. New presentation helper: `design/engines/presentation/lib/role-constraints.js`

Maps each `SlideRole` to allowed strategy / placement / density / anchoring **constraints or weights**, not fixed values:

```js
const ROLE_HINTS = {
  title:    { strategyWeights: { monumental: 4, symmetric: 2, radial: 1 }, placementWeights: { center: 5, scattered: 1 }, density: 'medium' },
  section:  { strategyWeights: { grid: 3, symmetric: 2, monumental: 1 }, placementWeights: { center: 3, scattered: 2 }, density: 'medium' },
  body:     { strategyWeights: { asymmetric: 3, grid: 3, flow: 2, organic: 1 }, placementWeights: { left: 1, scattered: 1, diagonal: 1 }, density: 'medium' },
  'image+text': { strategyWeights: { asymmetric: 4, monumental: 1 }, placementWeights: { left: 3, center: 1, peripheral: 1 }, density: 'medium' },
  contrast: { strategyWeights: { asymmetric: 4, void: 2, grid: 1 }, placementWeights: { split: 3, diagonal: 2 }, density: 'sparse' },
  closing:  { strategyWeights: { monumental: 4, radial: 2, symmetric: 1 }, placementWeights: { center: 5 }, density: 'medium' },
};
```

These hints are **weights**, not deterministic mappings. The decision tree still uses the per-slide seed to sample.

#### C. Replace `composition-strategies.js`

Current file is five hand-written functions that each return a fixed layout. Replace with a **strategy registry** that:

1. Receives the `plan` (now enriched with `composition.vocabulary` from the flyer lexicon).
2. Looks up the strategy name.
3. Picks a concrete arrangement from the lexicon dispatch table using the per-slide RNG.
4. Returns a zone tree that respects the arrangement, density counts, and anchoring.

Pseudocode:

```js
const { getMovesFor } = require('../../../system/shared/flyer-vocabulary');

const strategies = {
  grid:        (plan, ctx, rng) => layoutGrid(plan, ctx, rng),
  monumental:  (plan, ctx, rng) => layoutMonumental(plan, ctx, rng),
  asymmetric:  (plan, ctx, rng) => layoutAsymmetric(plan, ctx, rng),
  flow:        (plan, ctx, rng) => layoutFlow(plan, ctx, rng),
  void:        (plan, ctx, rng) => layoutVoid(plan, ctx, rng),
  symmetric:   (plan, ctx, rng) => layoutSymmetric(plan, ctx, rng),
  radial:      (plan, ctx, rng) => layoutRadial(plan, ctx, rng),
  organic:     (plan, ctx, rng) => layoutOrganic(plan, ctx, rng),
};

function composePlan(plan, target, rng) {
  const strategy = strategies[plan.composition.strategy] || strategies.grid;
  return strategy(plan, target, rng);
}
```

Each layout function can start as a **minimal stub that varies zone splits** by `placement` and `anchoring`. Over Phase 2 they grow to respect the full lexicon move list.

#### D. Update `layout-strategies.js`

The resolver should still pick a function by `plan.composition.strategy`, but it should also pass the per-slide RNG down to the strategy. The shared `LayoutSolver.solve()` currently does not accept or create an RNG. We can either:

- Change `LayoutSolver.solve(plan, target, rng)` to accept an optional RNG (preferred, non-breaking if optional).
- Or have the strategy function instantiate its own RNG from `plan.seed`.

Recommended: update `solver.js` so `solve(plan, target, rng)` forwards the RNG to the strategy. This makes the solver deterministic and testable.

#### E. Update `presentation-engine.js`

Replace the hard-coded `roleToComposition` with a call to the new vocabulary adapter:

```js
const { buildCompositionPlan } = require('../../system/shared/flyer-vocabulary');
const { getRoleHints } = require('./lib/role-constraints');

for (let i = 0; i < input.slides.length; i++) {
  const slide = input.slides[i];
  const slideSeed = deriveSlideSeed(deckSeed, i);
  const hints = getRoleHints(slide.role);
  const composition = buildCompositionPlan(slideSeed, slideSensibility, hints);

  const { plan, zones } = engine.compose({
    seed: slideSeed,
    sensibility: slideSensibility,
    palette: slidePalette,
    composition,
    target: { width, height, margin: ..., gutter: ... },
    overrides: {
      vocabulary: { role: slide.role, moves: composition.moves },
      meta: { slideRole: slide.role, slideIndex: i },
    },
  });
  // ... rest unchanged
}
```

#### F. Reconcile `slide-composition.js`

This is the largest integration surface. Two options:

1. **Short-term:** Keep `slide-composition.js` but feed it the zones from the new composition system as **strong hints** (e.g., the headline anchor, the art bounding box). `slide-composition.js` already accepts a `layout` option; we can extend it to accept a pre-computed zone tree.
2. **Long-term:** Replace the role templates with zone-driven rendering. The renderer already consumes `slideZones`; we only need to make those zones richer (priority, layer, anchor, safe text area) and teach `slide-renderer.js` to respect them directly.

Phase 2 should start with option 1 because it is lower risk and proves variation quickly.

---

## 5. Minimum Viable First Code Change

The smallest change that proves cross-seed variation works is:

1. Create `design/system/shared/flyer-vocabulary/index.js` that imports the decision functions from `sketches/engine-v7.0.js` (which already exports them) and exposes `buildCompositionPlan(seed, sensibility, hints)`.
2. Create `design/engines/presentation/lib/role-constraints.js` with weighted role hints.
3. Replace the body of `roleToComposition` in `presentation-engine.js` with:

   ```js
   function roleToComposition(role, seed, sensibility) {
     const hints = getRoleHints(role);
     return buildCompositionPlan(seed, sensibility, hints);
   }
   ```

4. Verify: generate two decks with the same content but different seeds, or the same deck with two different slide-order seeds. Compare the `strategy`/`placement`/`anchoring` in the manifest for slides of the same role. They should differ.

This change alone does **not** require touching `composition-strategies.js` or `slide-renderer.js`. It simply injects seed-driven strategy variation into the plan. However, to see *visual* variation, the strategy functions in `composition-strategies.js` must be updated to consume the new `strategy`/`placement`/`anchoring` values and produce different zone trees.

Therefore the **real MVP** is steps 1–3 **plus** a tiny rewrite of `composition-strategies.js` so that each strategy returns a *different* zone split depending on `placement` and `anchoring`.

---

## 6. Risks

| Risk | Mitigation |
|------|------------|
| **CLI output changes.** `bin/generate.js` consumes `PresentationEngine.generate()`. If zone trees change, SVG output changes. This is expected/desired, but existing snapshot tests (if any) will fail. | Treat as a major-version bump. Add a `--legacy` flag or version gate if regression tests must pass. |
| **Manifest schema changes.** The plan currently stores `composition: { strategy, placement, density, balance }`. The proposal adds `anchoring`, `family`, and `counts`. `DeckManifest` already stores per-slide `composition`; extra keys are backward-compatible for JSON consumers that ignore unknown keys. | Ensure manifest writer preserves existing keys and appends new ones. |
| **Circular dependencies.** `flyer-vocabulary` imports from `sketches/`. The presentation engine imports from `flyer-vocabulary`. The flyer renderer imports from presentation-adjacent shared modules. Keep the adapter renderer-free to avoid cycles. | Adapter only imports `engine-v7.0.js` / `lexicon-v7.1.js` decision/data exports, never `sensibility-renderer-v7.2.js`. |
| **`engine-v7.1.js` may not export the required functions.** If it does not, the adapter must fall back to `engine-v7.0.js` or we must add exports. | Phase 2 first task: verify exports and add a small compatibility re-export if needed. |
| **`slide-composition.js` ignores external zones.** If we feed it zones but it recomposes from role, the seed-driven changes may not reach the final SVG. | Phase 2 second task: extend `slide-composition.js` to accept an optional `zones` hint and use it to place headline/art/body. |
| **Performance.** Adding a decision tree per slide is cheap (a few RNG calls). No concern. | — |
| **Sensibility weights may not match slide roles.** A `title` slide sampled as `void` would be a poor fit. | Role hints should constrain the strategy distribution strongly enough to avoid nonsensical choices. |

---

## 7. Recommended Phase 2 Implementation Order

1. **Verify / fix exports** from `sketches/engine-v7.1.js` (or fall back to v7.0) and create the `design/system/shared/flyer-vocabulary/` adapter. Keep it data-only.
2. **Add `role-constraints.js`** with weighted hints per `SlideRole`.
3. **Replace `roleToComposition` in `presentation-engine.js`** to call the adapter. Pass the resulting composition object to `CompositionEngine.compose()`.
4. **Update `LayoutSolver`** to accept and forward an RNG, then update `composition-strategies.js` to a registry that uses `placement`/`anchoring` to vary zone splits. Start with only the five existing strategies; add `symmetric`, `radial`, `organic` in the next chunk.
5. **Wire `slide-composition.js` to accept external zones** as hints so the renderer actually uses the new layouts.
6. **Add CLI / manifest tests** that assert two decks with different seeds but same content produce at least one differing `strategy` or `placement` per role group.
7. **Expand vocabulary** to full flyer lexicon moves and density counts once variation is proven.
8. **Remove or deprecate** the unused `balance` field in `composition` if it is not adopted by the new system.

Each chunk should be a single, reviewable change with a small test. The first three chunks are the minimum viable proof.

---

## 8. Summary

The Presentation Engine repeats layouts because it maps each `SlideRole` to a **fixed** `{ strategy, placement, density, balance }` and never invokes the flyer engine’s weighted decision tree. The flyer engine’s core value is not its renderer but its **plan vocabulary**: `STRATEGIES`, `FIGURE_PLACEMENTS`, `DENSITIES`, `TEXT_ANCHORINGS`, `STRATEGY_WEIGHTS`, `deriveCounts`, and the `dispatchTable`. By creating a small shared adapter and replacing the presentation engine’s role-to-composition mapping with seed-driven weighted hints, we can introduce cross-seed variation with minimal risk to the existing CLI or manifest schema. The minimum viable proof is: adapter + role hints + replacement of `roleToComposition` + a placement-aware rewrite of the five strategy functions in `composition-strategies.js`.
