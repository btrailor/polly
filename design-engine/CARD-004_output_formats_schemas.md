# CARD-004: Define Output Formats & Schemas

**Status:** done
**Completed:** 2026-06-23

---

## Summary

Defined all input and output schemas for the three approved Design Engine v1 engines (Flyer, Presentation, Website) using plain JS object shapes with runtime validators. Created a comprehensive schema guide documenting the shapes, validation API, examples, and v1 constraints.

### Decisions applied
- **Schema source of truth:** JS object shapes (not JSON Schema, not TypeScript)
- **Web stack:** vanilla HTML/CSS/JS in v1
- **No SVG animations in v1** — transitions are metadata-only
- **No PNG fallback in v1** — SVG-only output

## Files Created

| File | Purpose |
|------|---------|
| `design/system/schemas/shared-types.js` | Reusable shapes: SensibilityKey, Color, Palette, Zone, Plan, AssetRef + validators |
| `design/system/schemas/flyer-input.js` | FlyerInput content model + `isValidFlyerInput()` |
| `design/system/schemas/presentation-input.js` | PresentationInput, SlideNarrative, Transition + `isValidPresentationInput()` |
| `design/system/schemas/website-input.js` | WebsiteInput, PageSection, TextBlock, CTA + `isValidWebsiteInput()` |
| `design/system/schemas/output-manifests.js` | SVGOutput, DeckManifest, DeckSlideEntry, WebsiteBundle + validators |
| `design/system/schemas/index.js` | Barrel export for all schemas |
| `design/system/SCHEMAS_GUIDE.md` | Full schema documentation: rationale, API, reference, examples, v1 constraints |

## Schema Shapes

### Input schemas
- **FlyerInput** — title, date, venue, tagline, cta, sponsor, sensibility, seed, palette, dimensions
- **PresentationInput** — title, author, date, slides[] with roles (title, section, body, image+text, contrast, closing), transitions (metadata-only)
- **WebsiteInput** — title, description, baseUrl, sections[] with roles (hero, text, feature, gallery, quote, cta, closing), CTAs, text blocks

### Output manifests
- **SVGOutput** — full SVG string, dimensions, plan, stats
- **DeckManifest** — title, sensibility, seed, slideCount, slide entries with file paths and speaker notes
- **WebsiteBundle** — title, sensibility, seed, sectionCount, asset references, output directory

### Shared types
- **SensibilityKey** — enum of 7 canonical names (Reas, Fidenza, Ghost Box, Martens, Jetset, Riley, Albers)
- **Color** — hex + optional name/role
- **Palette** — named color array with optional sensibility link
- **Zone** — rectangular layout region from the layout solver
- **Plan** — composition plan from the decision tree (seed, strategy, arrangement, counts, zones, techniques)
- **AssetRef** — reference to a file in the output bundle (path, type, purpose, bytes)

## Validation API

Every schema has a `validateX(input) → { valid, errors }` function and a convenience `isValidX(input) → boolean` wrapper. Validators:
- Are strict on required fields
- Are permissive about extra keys (ignored, not rejected)
- Return descriptive error strings with field paths

All 6 example instances pass their validators (verified via `node -e`).

## Definition of Done
- [x] JS shape files created for all 3 engine inputs
- [x] Shared types module with 6 reusable shapes
- [x] Output manifest shapes for SVG, deck, and website bundles
- [x] Runtime validators with descriptive errors
- [x] Example instances that pass validation
- [x] Schema guide documenting rationale, API, reference, and examples
- [x] v1 constraints encoded (no animation fields, no PNG fallback fields, vanilla web stack)
- [x] Barrel export (`index.js`) for single-require usage

---
*Schema guide: `/Users/brettgershon/.openclaw/workspace/design/system/SCHEMAS_GUIDE.md`*