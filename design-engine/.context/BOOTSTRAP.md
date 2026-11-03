# Design Engine

## Purpose
Generative SVG design engine — seeded, deterministic, sensibility-isolated compositions.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/design-engine/`
- Active version: v7.3
- Run flyer engine: check `package.json` scripts or `v7-plan.md` for CLI usage.
- Run presentation engine: generate 1920×1080 SVG slides with a seed and sensibility.

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after each design iteration.
- Keep `.context/MEMORY.md` focused on sensibility vocabulary, constraints, and validation rules.

## Open Questions
- Should v7.3 become the default/merged release branch?
- Are there downstream consumers (website, print pipeline) that need a stable API?
