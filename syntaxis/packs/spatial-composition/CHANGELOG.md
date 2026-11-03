# Spatial Composition Pack Changelog

## 1.0.1 — 2026-08-10
- Renamed from `lexicon` to `spatial-composition`. `packId` changed from `lexicon` to `spatial-composition`, `name` from `Lexicon` to `Spatial Composition`.
- Lexicon is now the broad pattern-extraction category within Syntaxis, not a single pack. This pack is the flagship technique pack under the Lexicon umbrella.
- No changes to pack contents (moves, entries, scoring). This is a pure rename + docs refactor.

## 1.0.0 — 2026-07-28
- Initial release as the flagship Syntaxis pack.
- 13 canonical spatial composition moves ported from the legacy `lexicon-v7.1.js` design-engine module.
- Deterministic mutation (`pairwise-interleave`) and structural scoring implemented in the Syntaxis runtime.
- Human-gated promotion pipeline verified end-to-end.
- Promoted first derived entry: `C-007-003` — Convergent Composition (layered-overlay + modular-grid, seed 2979133387).

## Naming conventions
- Canonical entries use kebab-case ids: `asymmetric-balance`, `modular-grid`, etc.
- Derived entries use `C-<seed>-<index>` ids assigned at staging time.
