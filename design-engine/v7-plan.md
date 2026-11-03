# Design Engine v7 Manifest

**Status:** v7.3 validated and in active refinement  
**Scope:** A generative SVG design engine where each seed produces a *structurally* unique composition, sensibility vocabulary is strictly isolated, and typography is design-aware.

---

## 1. What v6.1 Got Wrong

- Same compositional template repeated across seeds within a family; only counts, offsets, and colors changed.
- Cross-family contamination: e.g., Fidenza occasionally rendered dot-grid / line vocabulary that belongs to Reas.
- Albers was reduced to "boxes-with-labels" instead of color-interaction studies.
- No compositional intelligence layer: no spatial strategy before rendering, no reusable lexicon, no repetition detection.

---

## 2. v7 Architecture (as implemented)

### v7.0 Decision Tree (`engine-v7.0.js` / `engine-v7.1.js`)
Every output starts as a **plan**, not a render:

```
SEED
  → 1. Compositional strategy (symmetric / asymmetric / radial / void / flow / grid / monumental)
  → 2. Figure placement (center / peripheral / diagonal / scattered / marginal / topLeft)
  → 3. Density (sparse / medium / dense)
  → 4. Sensibility-specific move filter
  → 5. Layout zones (type, role, intensity, bounds)
  → PLAIN JS OBJECT
```

- Deterministic given `(seed, sensibility)`.
- Canonicalizes casing.
- Filters lexicon moves through `filterMovesForSensibility` and falls back to deterministic allowed moves when a strategy yields none.

### v7.1 Compositional Lexicon (`lexicon-v7.1.js`)
Concrete spatial moves used by the engine:

| Move | Visual fingerprint |
|---|---|
| Asymmetry | Heavy left/light right or heavy bottom/floating top |
| Triangulation | Three elements form an implicit triangle |
| Radial | Elements radiate from/off center |
| Columnar | Vertical bands with hierarchy |
| Modular | Grid of equal-weight zones |
| Void | Dominant negative space |
| Overlay | Elements interpenetrate |
| Inset | Frame within frame |
| Breakout | Element escapes bounding box |
| Convergent | Lines/paths flow to a focal point |
| Divergent | Energy radiates outward |
| Rhythmic | Repeated motif with variation |
| Tension | Near-touch, implied connection |

Each move emits typed layout zones consumed by the renderer.

### v7.2 Sensibility Isolation (`sensibility-renderer-v7.2.js`, `sensibility-v7.2.js`)
Each of the 7 sensibilities has a strict constraint validator and rendering vocabulary.

| Sensibility | Allowed primitives | Visual identity |
|---|---|---|
| Reas | rect, line, cell, column, mass, node, bridge, tension, stream-node, field, square, stripe, rule | Algorithmic / CA-like grids, rule-driven marks |
| Fidenza | path, circle, ribbon, field, orbit, nucleus, node, stream-node | Organic curves, flow fields, radial particles |
| Martens | rect, text, column, mass, inset, field, ground, triangle, cell | Bold typographic monument, strong hierarchy |
| Jetset | rect, text, column, cell, field, ground, stream-node, triangle, inset | Swiss grid, flush-left, minimal, rational |
| Albers | rect, inset, square, field, cell, column, triangle | Nested squares, color interaction studies |
| Ghost Box | rect, text, line, field, node, bridge, ground, overlay, void, column, mass | Archival layers, faded ephemera, institutional stamps |
| Riley | path, stripe, field, tension, node, line, bridge | Optical vibration, convergent/divergent line systems |

Structural layers are preserved:
- `<g class="art">` — only allowed shape types for the sensibility.
- `<g class="caption">` — typography / metadata.
- Debug zones optional via `DEBUG_ZONES=1`.

### v7.3 Plan-Driven Strategies + Design-Aware Typography
- Each sensibility renderer branches on `plan.composition.strategy` and dominant zone type so every seed produces a structurally distinct composition.
- `sensibility-assets-v7.3.js` supplies richer palettes and haikus per sensibility.
- `typography-v7.3.js` positions, sizes, and colors text in response to the plan:
  - Martens, Jetset, Ghost Box: text is allowed inside the art group and becomes part of the composition.
  - Reas, Fidenza, Albers, Riley: text stays in the caption group but position, alignment, font, and color respond to the composition.

---

## 3. Validation Status

### v7.2 / v7.3 Contamination Test
- **21 / 21 outputs rendered** (3 seeds × 7 sensibilities).
- **3 / 3 MD5-distinct per sensibility**.
- **Zero forbidden shape tags** detected.
- Command: `node sketches/run-v7.2-contamination-test.js`

### v7.3 Review Set
- **35 / 35 outputs generated and globally distinct** (seeds 11/22/33/44/55).
- **Zero forbidden shape tags**.
- Command: `node sketches/generate-v7.2-review-set.js`

### v7.3 Shape vocabulary summary
| Sensibility | paths | rects | circles | lines | text |
|---|---|---|---|---|---|
| Reas | 0 | 198 | 0 | 0 | 0 |
| Fidenza | 41 | 0 | 61 | 0 | 0 |
| Martens | 0 | 152 | 0 | 0 | 10 |
| Jetset | 0 | 171 | 0 | 0 | 10 |
| Albers | 0 | 75 | 0 | 0 | 0 |
| GhostBox | 0 | 141 | 0 | 42 | 10 |
| Riley | 7 | 0 | 0 | 295 | 0 |

---

## 4. File Map

### Core engine
- `sketches/engine-v7.0.js` — hardened decision tree.
- `sketches/engine-v7.1.js` — canonicalization + sensibility move filter.
- `sketches/lexicon-v7.1.js` — spatial-move zone generators.

### v7.2 / v7.3 renderer
- `sketches/sensibility-renderer-v7.2.js` — isolated per-sensibility renderer with plan-driven strategies.
- `sketches/sensibility-v7.2.js` — vocabulary definitions and shape dispatch.
- `sketches/sensibility-assets-v7.3.js` — palettes + haikus.
- `sketches/typography-v7.3.js` — design-aware caption and art-integrated text.

### Validation
- `sketches/run-v7.2-contamination-test.js`
- `sketches/generate-v7.2-review-set.js`

### Outputs
- `sketches/v7.2-contamination-test/{sensibility}-v7.2-seed-{10,20,30}.svg`
- `sketches/v7.2-contamination-test/{sensibility}-v7.2-seed-{11,22,33,44,55}.svg`

### Historical v7.0 / v7.1 references (not primary)
- `sketches/Fidenza-v7.0.js`, `sketches/Fidenza-v7.1.js`
- `sketches/Martens-v7.1.js`
- `sketches/family-code-rule-v6.1.js`
- `sketches/family-system-structure-v6.1.js`
- `sketches/family-texture-narrative-v6.1.js`

---

## 5. Option C — Design Operations Layer / Technique Engine

**Status:** Deferred, but v7 is designed so it slots in later.

`DESIGN_TECHNIQUES.yaml` already exists in the workspace. The lexicon emits `techniqueIds` per move, so a future execution layer can replace the family-specific renderer branches with shared technique objects that accept family-specific parameterization.

Effort vs. benefit:
- **Effort:** High — requires a DSL/structured technique format and renderer dispatch.
- **Benefit:** Very high long-term — unifies moves across families, simplifies adding new sensibilities, supports self-improving catalog.
- **Timing:** Build only after the v7.0–v7.3 core is stable.

---

## 6. Next Steps

### Immediate refinements
1. **Typography polish** — text wrapping along generated paths, masking inside shapes, scaling with zone intensity.
2. **Visual balance** — review per-seed outputs and tune strategies that still feel repetitive or low-contrast.
3. **Color refinement** — ensure caption/art text colors always maintain contrast against both background and adjacent art.

### Mid-term
4. **Novelty pressure system** (`novelty-v7.4.js`) — hash recent outputs, detect structural repetition, mutate plan or force an unused move.
5. **Perceptual signature** (`signature-v7.4.js`) — perceptual hash for SVG composition so uniqueness can be measured without relying only on MD5.

### Long-term
6. **Self-improving repertoire** (`repertoire-v7.4.js`) — record plan/output/score history, promote successful plans to templates, archive failures.
7. **Option C execution layer** — refactor lexicon moves into a shared technique catalog with family-specific renderers.

---

## 7. Recent Work Log

- **2026-06-21** — v7.3 plan-driven strategies applied to all 7 sensibilities; each seed now produces structurally distinct compositions.
- **2026-06-21** — v7.3 typography engine added; captions and art-integrated text respond to composition and palette.
- **2026-06-21** — v7.2/v7.3 validation: contamination test PASS, review set PASS.
