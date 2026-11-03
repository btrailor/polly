# btrailor-website

Personal website / digital artifact garden for Brett Gershon.

## What this project is

- Hugo-based static site served at `digitalartifacts.media` (GitHub Pages + CNAME).
- Contains layouts, generative p5.js visuals/audio, SCSS, and Ghost-backed content sync.
- Repo lives in `~/Library/Mobile Documents/com~apple~CloudDocs/Documents/01_Projects/03_glyphs/Web_Projects/btrailor.github.io`.

## Key documents

- `.context/STATE.md` — active status, next steps, blockers.
- `.context/AGENTS.md` — collaborators and responsibilities.
- `.context/MEMORY.md` — decisions and constraints.

## Tech notes

- Hugo `0.152.2` pinned; Dart Sass via Hugo pipes.
- Client-side p5.js v1.7.0 and Web Audio API.
- Local preview script toggles `uglyURLs` and baseURL for file-based viewing.

## Next action

Finalize redesign + cleanup; confirm Hugo build and deploy to GitHub Pages.
