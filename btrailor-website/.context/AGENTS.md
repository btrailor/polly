# Btrailor Website — Agent Context

## Collaborators
- **devops-engineer** — Hugo build, GitHub Pages deploy, CI (`ghost-sync.yml`).
- **backend-arch** — Ghost CMS sync, content API integration.
- **infra-eng** — local preview tooling, asset pipeline.
- **design-engine** — generative p5.js visuals and SCSS theming.

## Responsibilities
- `devops-engineer` owns Hugo build reproducibility and deploy pipeline.
- `backend-arch` owns Ghost content sync and frontmatter normalization.
- `infra-eng` owns local dev scripts and file-preview build.
- `design-engine` owns generative visuals/audio and styling consistency.

## Communication Rules
- Prefer `.context/STATE.md` for current status and next actions.
- Prefer `.context/MEMORY.md` for durable decisions and domain vocabulary.
- Do not edit `PROJECT_STATE.md` directly; it is a legacy redirect.
