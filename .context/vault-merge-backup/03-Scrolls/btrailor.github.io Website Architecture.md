---
title: btrailor.github.io Website Architecture
created: 2026-06-21
updated: 2026-06-21
domain: scrolls
stage: documentation
tags:
  - website
  - hugo
  - ghost
  - pose
  - publishing-pipeline
  - architecture
  - github-pages
  - docker
  - nas
aliases:
  - Brett Website Architecture
  - btrailor.github.io
  - POSE Ghost Pipeline
---

# btrailor.github.io: Website + POSE Publishing Architecture

A living reference for the personal website at `btrailor.github.io` and the POSE (Publish Once, Syndicate Everywhere) publishing pipeline that feeds its `scrolls/` section from a self-hosted Ghost CMS running on the Synology NAS.

## Purpose

The site is a multi-taxonomy "artifact garden" — a public-facing container for Brett’s long-form writing, code projects, media signals, and portfolio glyphs. It is built as a static Hugo site and deployed to GitHub Pages. The `scrolls/` section is kept in sync with Ghost so longer writing can be drafted, edited, and published in a comfortable CMS while still living inside the static site.

## Repository Location

`/Users/brettgershon/Library/Mobile Documents/com~apple~CloudDocs/Documents/01_Projects/03_glyphs/Web_Projects/btrailor.github.io`

Hosted on GitHub Pages as `btrailor.github.io`.

## 1. Static Site Architecture

### Site generator

- **Generator:** Hugo
- **Hugo version in CI:** `0.152.2` (`hugo.yml`); `latest` extended in `ghost-sync.yml`
- **Sass:** Dart Sass via npm (`assets/scss`)
- **Node tooling:** Node 20 in CI and local scripts
- **Hugo config:** `hugo-site/hugo.toml`
- **Build output:** `hugo-site/public/`

### Repository layout

| Path | Purpose |
|------|---------|
| `.github/workflows/ghost-sync.yml` | Hourly Ghost→Hugo sync, build, and deploy to GitHub Pages |
| `.github/workflows/hugo.yml` | Standard Hugo deploy workflow |
| `hugo-site/` | Main Hugo source tree |
| `hugo-site/archetypes/` | Content templates |
| `hugo-site/assets/scss/` | Theme styles |
| `hugo-site/content/` | All Markdown content |
| `hugo-site/layouts/` | Custom HTML layouts and partials |
| `hugo-site/static/` | Static assets (images, JS, favicons, CNAME) |
| `hugo-site/themes/` | Hugo theme dependencies |
| `scripts/` | Node tooling, including `ghost-to-hugo.js` |
| `.env` | Local Ghost API URL and key (not committed) |

### Content sections

The site is organized around five domain metaphors:

| Section | Path | Meaning | Layout |
|---------|------|---------|--------|
| Home | `_index.md` | Entry point | `home` |
| Glyphs | `glyphs/` | Long-form / portfolio pieces (things that “grow”) | Default |
| Sigils | `sigils/` | Code / systems / projects (things that “compost”) | Default |
| Scrolls | `scrolls/` | Writing & pedagogy (synced from Ghost) | Custom scrolls list/single |
| Signals | `signals/` | Media / music / events (things that “wait”) | Default |
| Info | `info/` | About / contact | Custom info list |

### Content counts (as of audit)

- `glyphs`: 1 item + index
- `sigils`: 7 items + index
- `scrolls`: 1 item + index (populated from Ghost)
- `signals`: 3 items + index

### Frontmatter conventions

Observed keys include:

- `title`
- `date`
- `type` / `tech` / `status` for sigils (projects)
- `layout` for special pages

The site does not currently share the same frontmatter schema as the vault, but the content semantics overlap with vault domains (`01-Sigils`, `02-Signals`, `03-Scrolls`, `04-Glyphs`).

### Assets and effects

- Post images: `static/images/`
- Scroll cover images: `static/images/scrolls/`
- Custom JavaScript:
  - `mycelial_network.js`
  - `ambient_audio.js`
  - `glitch_effects.js`
  - `script.js`

## 2. Build & Deployment Pipelines

### `ghost-sync.yml`

- **Triggers:** hourly cron, push to `main`, manual `workflow_dispatch`
- **Steps:**
  1. Checkout repository
  2. Install Node dependencies in `scripts/`
  3. Run `scripts/ghost-to-hugo.js` using `GHOST_URL` + `GHOST_CONTENT_API_KEY`
  4. Build the Hugo site with `hugo --minify`
  5. Commit updated `hugo-site/content/scrolls/` back to `main`
  6. Deploy `public/` to GitHub Pages

This is the primary automation that keeps the website scrolls in sync with Ghost.

### `hugo.yml`

- Standard GitHub Pages build pipeline
- Builds from `hugo-site/`
- Deploys via `actions/deploy-pages@v4`

### Local development context

- `.env` points to `GHOST_URL=http://192.168.1.199:2368`
- Uses `GHOST_CONTENT_API_KEY` for read-only content fetch from Ghost

## 3. POSE (Ghost) Publishing Pipeline

POSE = **P**ublish **O**nce, **S**yndicate **E**verywhere. The current implementation focuses on Ghost → Hugo syndication. The broader vision (cross-posting to Instagram, Mastodon, Bluesky, LLM summarization, etc.) is documented as a research project in `content/sigils/pose-system.md` and is not yet implemented as additional containers.

### Ghost CMS host

- **Host:** Synology NAS at `192.168.1.199`
- **Ghost URL:** `http://192.168.1.199:2368`
- **Compose file:** `/volume1/docker/ghost/docker-compose.yml`
- **Docker network:** `ghost_ghost-network` (bridge, `172.28.0.0/16`)

### Containers

| Container | Image | Ports | Volumes | Notes |
|-----------|-------|-------|---------|-------|
| `ghost` | `ghost:5-alpine` (v5.130.5) | `0.0.0.0:2368→2368/tcp` | `/volume1/docker/ghost/content:/var/lib/ghost/content` | `NODE_ENV=development`, `url=http://192.168.1.199:2368` |
| `ghost-db` | `mysql:8.0` (v8.0.44) | `3306/tcp`, `33060/tcp` | `/volume1/docker/ghost/mysql:/var/lib/mysql` | Database for Ghost |

### Persistent storage

- Ghost content: `/volume1/docker/ghost/content/`
  - Subdirs: `apps`, `data`, `files`, `images`, `logs`, `media`, `public`, `settings`, `themes`
  - Custom routes: `content/settings/routes.yaml`
- MySQL data: `/volume1/docker/ghost/mysql/`

### Content flow: Ghost → Website

```text
Ghost CMS (http://192.168.1.199:2368)
    ↑ authors create/edit posts/pages
    |
    ↓ Ghost Content API (read-only key from .env)

scripts/ghost-to-hugo.js
    |
    ↓ fetches Ghost posts, transforms to Markdown front-matter
    ↓ writes into hugo-site/content/scrolls/

Hugo build → hugo-site/public/
    |
    ↓ GitHub Pages deploy → btrailor.github.io
```

The sync is currently one-directional: Ghost is the source of truth for scrolls, and the website reflects those posts after each hourly run.

## 4. Operational Notes & Security Observations

- Ghost is running in `NODE_ENV=development`. Production hardening has not been applied.
- The Ghost container is exposed on all interfaces (`0.0.0.0:2368`).
- MySQL credentials are stored in plaintext inside `/volume1/docker/ghost/docker-compose.yml`.
- The `.env` file containing the Ghost Content API key exists in the local working tree. Ensure it is listed in `.gitignore` and never committed.
- No n8n, webhook middleware, or additional syndication containers were observed in `docker ps` output at audit time.

## 5. Open Questions / Next Work

- Confirm whether `hugo.toml` defines additional taxonomies, menu config, or theme references.
- Inspect `scripts/ghost-to-hugo.js` more deeply to understand transformation rules, media download behavior, and pagination handling.
- Decide whether `scrolls/` content is expected to be hand-edited or purely machine-generated from Ghost.
- POSE future work: implement/document the n8n/Node middleware and cross-posting flow (Bluesky, Mastodon, Instagram, LLM summarization).
- Consider switching Ghost to `NODE_ENV=production` and reviewing network exposure.
