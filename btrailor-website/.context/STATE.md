# Btrailor Website — State

## Snapshot
- **Status**: active
- **Momentum**: unknown
- **Last worked**: 2026-06-25
- **Audit date**: 2026-06-25

## Migrated from PROJECT_STATE.md
# Project State: btrailor.github.io (digitalartifacts.media)
**Project:** Personal website / digital artifact garden
**Author:** Brett Gershon (GitHub: btrailor)
**Repo:** `~/Library/Mobile Documents/com~apple~CloudDocs/Documents/01_Projects/03_glyphs/Web_Projects/btrailor.github.io`
**Domain:** `digitalartifacts.media` (via CNAME → GitHub Pages)
**Date audited:** 2026-06-21
**Last redesign:** 2026-06-22
**Status:** Redesign + cleanup in progress; Hugo build passes.
---
## 1. Site Generator & Build Tooling
| Property | Value |
|----------|-------|
| **SSG** | Hugo |
| **Hugo version** | `0.152.2` (pinned in `hugo.yml`); `latest` extended in `ghost-sync.yml` |
| **Sass/SCSS** | Dart Sass via Hugo pipes (`assets/scss/main.scss` → `main.min.css`) |
| **Node.js** | v20 in CI; local scripts use `@tryghost/content-api`, `js-yaml`, `dotenv` |
| **JS runtime** | p5.js v1.7.0, Web Audio API (client-side generative visuals/audio) |
| **CSS framework** | Bootstrap 5.3.1 (in `hugo-site/package.json` as `fccbloom`) |
### Hugo configuration (`hugo-site/hugo.toml`)
- `baseURL = "/"`
- `relativeURLs = true`
- `uglyURLs = true` (deploy build uses `uglyURLs = false`; file-preview build overrides with `--baseURL=""` and the script toggles `uglyURLs`)
- `title = "digital artifacts"`
- `theme = "none"` (custom layouts, no theme dependency)
- `timeout = "120s"` (for SCSS compilation)
- `enableGitInfo = false`
- `[markup.goldmark.renderer]` → `unsafe = true` (allows raw HTML in Markdown)
- `[server]` → `port = 1314`, `bind = "127.0.0.1"`
### Local development
(code block)
**File-based local preview (no server):**
Because nav links like `./glyphs` open as folders in Finder when using the default deploy build, a dedicated file-preview build uses explicit `.html` filenames.
(code block)
This produces a self-contained `public-file-preview/` folder:
- Section links become `./glyphs/index.html`, `./sigils/index.html`, etc.
- Single pages become e.g. `glyphs/mycelial-network.html`.

## Current Priorities
- (fill in the next 1-3 priorities)

## Risks / Blockers
- (none recorded)
