# Slide Engine + Family Renderer Integration Plan

_Status: POC complete, 2026-06-23. All seven families are wired in `family-art.js`; the sample deck routes every sensibility through `family-renderers-v7.3.js` and passes `xmllint`. Only Reas has had focused visual/zone spot-checking so far._

## 1. Problem Summary

The Presentation Engine currently builds slide art through `slide-composition.js`, a hand-grown "Sensibility Moves" library. That library produces haphazard, overlapping shapes and a recurring circular vignette / focal point that does not match the cleaner, validated flyer-family renderers in `sketches/family-renderers-v7.3.js`. Brett is happy with the flyer engine output and wants the same family renderers to drive slide art.

The family renderers expose a uniform signature:

```js
(sensibility, rng, zones, palette, plan) => string[]
```

They draw in a nominal **900×1200** coordinate system. The slide target is **1920×1080**.

## 2. Goal

Replace the ad-hoc `slide-composition.js` art path with the existing family renderers for slide art, while preserving the existing high-contrast typography system and the CLI / manifest schema.

This is a planning + proof-of-concept task; full rollout can follow after validation.

## 3. Proposed Architecture

### 3.1 New adapter module

Create `design/engines/presentation/lib/family-art.js` responsible for:

1. Receiving slide-engine data: `sensibility`, `seed`, `palette`, `role`, and `zones` (normalized 0–1, from `CompositionEngine`).
2. Mapping slide zones to the renderer's nominal 900×1200 space. Unit zones are multiplied by `NOMINAL_W` / `NOMINAL_H` so the renderer receives absolute 900×1200 coordinates.
3. Instantiating `seededRandom` from `design/system/shared/engine-core/rng.js`.
4. Routing to the correct family renderer:
   - `reas` → `renderReas`
   - `fidenza` → `renderFidenza`
   - `martens` → `renderMartens`
   - `jetset` → `renderJetset`
   - `albers` → `renderAlbers`
   - `ghostbox` → `renderGhostBox`
   - `riley` → `renderRiley`
5. Wrapping the returned SVG fragments in a `<g transform="scale(...) translate(...)"/>` so the art fits the 1920×1080 slide with uniform scaling.
6. Returning a minimal composition object compatible with `slide-renderer.js`'s text layer:
   - `shapes`
   - `plan: { paper, ink, accent, palette }`
   - `textZone`
   - `textAnchor`, `textOnPaper`
   - `meta`

### 3.2 Changes to existing modules

- **`slide-renderer.js`**: import the adapter and route allowed sensibilities through `renderFamilyArt`; otherwise fall back to `buildSlideComposition`. Continue to call the existing typography layer with the returned composition.

- **`family-art.js`**: keep all adapter logic, lookup table, coordinate transform, and text-zone selection here. Do not modify `sketches/family-renderers-v7.3.js`.

- **`slide-composition.js`**:
  - Keep for now as a **fallback** for any sensibility not yet wired to a family renderer or for any zone-less legacy path.
  - Mark internal hand-grown moves as **deprecated** and route them through the fallback branch.
  - Longer term: once all sensibilities are validated through family renderers, `buildSlideComposition` can be removed entirely.

- **`presentation-engine.js`**: No schema or CLI changes. It already builds `plan` and `zones` and passes them to `renderSlide`.

### 3.3 Zone mapping

`CompositionEngine` returns zones with fields `u`, `v`, `w`, `h` in unit 0–1. The slide engine remaps these into `{ x, y, w, h }` unit objects before calling `renderSlide`. The adapter multiplies them by `NOMINAL_W` and `NOMINAL_H` (900×1200) so the renderer receives absolute coordinates in its native space.

### 3.4 Scaling the art to 1920×1080

Nominal renderer space: **900×1200** (portrait 3:4).  
Slide space: **1920×1080** (landscape 16:9).

For the POC we fit to slide **height**, center horizontally. This preserves the full vertical composition, pillarboxes left/right, and keeps the central band in the safe area:

```js
const scale = height / 1200;          // 1080/1200 = 0.9
const xOffset = (width - 900 * scale) / 2;
const g = `<g transform="translate(${xOffset.toFixed(1)}, 0) scale(${scale.toFixed(4)})">`;
```

This is simpler than fit-to-width (which crops the top/bottom off the 1200-tall art) and is easy to change later by switching the transform calculation.

### 3.5 Plan compatibility

The family renderers consume `plan.sensibility`, `plan.role`, `plan.palette`, and `plan.zones`. `presentation-engine.js` already provides all of these. The adapter adds a deterministic `rng` instance.

### 3.6 Background handling

Family renderers own their own background (paper fill + field fills). The adapter emits a base paper rect and skips the legacy `backgroundLayer` / `lightOverlay` vignette. The fallback `slide-composition.js` path keeps those for backward compatibility until it is removed.

## 4. POC Results

- Created `design/engines/presentation/lib/family-art.js` with a sensibility lookup table and a fit-to-height transform.
- Updated `design/engines/presentation/lib/slide-renderer.js` to route family sensibilities through `family-art.js` when a direct mapping exists; otherwise it falls back to the v7.2 adapter, then the legacy `slide-composition.js`.
- Generated `/tmp/pres-family-poc-reas.svg` from the sample deck (seed `1701`).
- `xmllint --noout /tmp/pres-family-poc-reas.svg` passes.
- All 7 sample-deck slides still pass `xmllint` with the adapter enabled and route to `family-renderers-v7.3.js` (`family-reas`, `family-fidenza`, `family-martens`, `family-jetset`, `family-ghostbox`, `family-riley`, `family-albers`).
- Visual difference: the old `slide-composition.js` output was a loose pile of overlapping shapes with a circular focal vignette; the new Reas output is a tight, deterministic grid of small rectangles driven by an elementary cellular automaton. The typography layer is unchanged. Text lands in the safe title zone (`x≈115, y≈86`) instead of drifting to the lower-right.

## 5. Risk List

| Risk | Mitigation |
|------|------------|
| **Text overlap / placement** | Use the same `CompositionEngine` zones for art and text; clamp text zones to the slide and keep them left-aligned for title/section slides so long headlines do not run off-screen. |
| **Aspect ratio / cropping** | POC uses fit-to-height. If composition feels too narrow, evaluate fit-to-width (letterbox) or crop-center. |
| **Sensibilities needing tweaking** | Reas is deterministic and grid-based → safe first candidate. Fidenza/Albers/GhostBox/Riley/Martens/Jetset need per-slide spot checks for cropping, text contrast, and mark density. |
| **Palette contrast for text** | Existing text layer already computes `pickReadableColor`; adapter exposes `paper`, `ink`, `accent`. |
| **RNG shape compatibility** | `seededRandom` exposes `.random()`, `.range()`, `.pick()`, etc.; verified with `renderReas`. |
| **CLI / manifest breakage** | `renderSlide` signature unchanged; fallback path keeps legacy decks rendering. |
| **Performance** | Family renderers can emit many paths; scaling does not increase element count. |

## 6. Recommended Rollout Order

1. **Reas POC** ✅ — done (all 7 family sensibilities are already wired in `family-art.js`; only Reas has been visually validated so far).
2. **Extract adapter and wire all sensibilities** — `family-art.js` already contains the lookup table; enable it in `slide-renderer.js` once per-sensibility validation is done.
3. **Per-sensibility validation batch** — generate one sample deck per family and run `xmllint` on every slide; capture text bounding boxes to detect overlap regressions.
4. **Background cleanup** — remove legacy `backgroundLayer` / `lightOverlay` from the family-art path after all sensibilities are validated.
5. **Deprecate `slide-composition.js`** — after a clean validation run, delete the legacy move library and the fallback branch.

## 7. Open Questions

- Should scaling policy (fit-height vs. fit-width vs. crop-center) be per-sensibility or global?
- Do any family renderers depend on `plan.composition` fields not currently produced by `buildCompositionForSlide`? Reas did not; a broader audit is recommended.

## 8. Key Files

- `/Users/brettgershon/.openclaw/workspace/sketches/family-renderers-v7.3.js`
- `/Users/brettgershon/.openclaw/workspace/design/engines/presentation/lib/family-art.js`
- `/Users/brettgershon/.openclaw/workspace/design/engines/presentation/lib/slide-renderer.js`
- `/Users/brettgershon/.openclaw/workspace/design/engines/presentation/lib/slide-composition.js`
- `/Users/brettgershon/.openclaw/workspace/design/engines/presentation/presentation-engine.js`
- `/Users/brettgershon/.openclaw/workspace/design/system/shared/engine-core/rng.js`
- `/tmp/pres-family-poc-reas.svg`
