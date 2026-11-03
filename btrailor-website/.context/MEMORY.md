# Btrailor Website — Memory

## Decisions
- Hugo `0.152.2` pinned in `hugo.yml`; GitHub Actions use `latest` extended.
- `relativeURLs = true` and `uglyURLs = true` in deploy config.
- File-based preview build toggles `uglyURLs` and sets `--baseURL=""` so section links work as `index.html` files.
- No theme dependency; custom layouts only.
- Client-side generative visuals/audio use p5.js v1.7.0 and Web Audio API.
- Goldmark renderer configured with `unsafe = true` for raw HTML in Markdown.

## Constraints
- Repo lives in iCloud Drive; git repo metadata may not sync cleanly across devices.
- GitHub Pages serves from `digitalartifacts.media` via CNAME.
- SCSS compilation has a 120s Hugo timeout.
- Bootstrap 5.3.1 is referenced in `package.json` as `fccbloom`.

## Reusable Patterns
- Two-build pattern: deploy build (clean URLs) vs. file-preview build (`.html` filenames).
- Ghost sync via `@tryghost/content-api`, `js-yaml`, `dotenv`.

## Tooling & Environment
- Workspace root: `~/.openclaw/workspace/projects/btrailor-website/`
- Live repo: `~/Library/Mobile Documents/com~apple~CloudDocs/Documents/01_Projects/03_glyphs/Web_Projects/btrailor.github.io`
- Local server: `hugo server -p 1314 --bind 127.0.0.1`

## Notes
- Last redesign: 2026-06-22.
- Status as of audit: redesign + cleanup in progress; Hugo build passes.
