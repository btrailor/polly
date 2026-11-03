# Btrailor Website

## Purpose
Bootstrapping context for Brett Gershon's personal website / digital artifact garden.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/btrailor-website/`
- Live repo: `~/Library/Mobile Documents/com~apple~CloudDocs/Documents/01_Projects/03_glyphs/Web_Projects/btrailor.github.io`
- Domain: `digitalartifacts.media` (CNAME → GitHub Pages)
- Status: active
- Build:
  - `cd <repo>/hugo-site && hugo` (deploy build)
  - `cd <repo> && ./preview.sh` (file-based preview, toggles `uglyURLs` and baseURL)
- Local server: `hugo server -p 1314 --bind 127.0.0.1`

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after each design/build/deploy session.
- Keep `.context/MEMORY.md` focused on Hugo config, theming vocabulary, and Ghost sync decisions.

## Open Questions
- Does the redesign stay in the iCloud repo or move to a dedicated git repo?
- Should the generative p5.js pieces be extracted into reusable components?
