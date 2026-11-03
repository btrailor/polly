# Design Engine — Memory

## Decisions
- v7.3 is the current validated engine version.
- Seeded RNG makes the same seed + sensibility deterministic.
- Sensibilities are isolated per family (flyer vs. presentation) to avoid vocabulary contamination.
- Slide compositions now derive from the flyer vocabulary + role constraints, with sensibility-specific moves.
- Validation: `xmllint --noout` and exit 0 on generated SVGs.

## Constraints
- Output format is SVG; print pipeline may need PDF or raster conversion.
- Cross-family vocabulary sharing must be via adapters, not direct imports.

## Reusable Patterns
- Decision-tree vocabulary: `samplePlan`, `sampleStrategy`, `samplePlacement`, `sampleDensity`, `sampleAnchoring`.
- Role constraints map slide roles to allowed strategies/placements/densities/anchorings.
- `chooseMove(seed, sensibility)` selects one of 4 named moves deterministically.

## Tooling & Environment
- Workspace root: `~/.openclaw/workspace/projects/design-engine/`
- Active version: v7.3
- Output: 7 slide SVGs at 1920×1080 for presentation sensibility tests.

## Notes
- Phase 2 (presentation/flyer unification) completed 2026-06-23.
- Current focus: v7.3 refinement and vocabulary isolation.
