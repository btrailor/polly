---

title: Infrastructure Hub
date: 2026-06-09
domain: grids
tags: [infrastructure, systems, ops, reference]
status: active
stage: human
---

# Infrastructure Hub

The canonical source of truth for all personal infrastructure. Every system, service, and network component lives here with [[wiki links]] to detail notes.

> **Last updated**: 2026-06-09  
> **Owner**: Brett Gershon  
> **Scope**: All Grid systems operating on home network and cloud

---

## Network Infrastructure

### NAS (UGREEN)
- **IP**: `192.168.1.199`
- **SSH**: `Brett.Gershon@192.168.1.199`
- **Volumes**:
  - `/volume1/documents/` — main documents
    - `icloud-restore/` — iCloud Drive archive
    - `icloud-drive/` — live iCloud mirror
    - `Documents/` — active inbox
  - `/volume1/polly-workspace/vault/` → Obsidian vault
  - `/volume1/@home/Brett.Gershon/Archive/` — personal archive
  - `/volume1/media/`, `/volume1/music/`, `/volume1/photos/` — media libraries
- **QMD index**: Lives on NAS at `/volume1/polly-workspace/`
- **Vault**: `/volume1/polly-workspace/vault/` (also mounted at `/Volumes/polly-workspace/vault` on Mac)

> **Gotchas**: No pandoc on NAS. No pdftotext. rsync fails with spaces in paths — use `ssh + tar pipe` instead.

### Mac Studio Node
- **Role**: Primary workstation, vault writes, pandoc conversions
- **OS**: macOS (Darwin 25.5.0, arm64)
- **Tools**: pandoc 3.6.4, pdftotext, obsidian-cli, markitdown v0.1.5, himalaya v1.2.0
- **Vault mount**: `/Volumes/polly-workspace/vault`

### Router / Network Topology
- Standard home network with UGREEN NAS and Mac Studio
- Custom domain: `digitalartifacts.studio`
- DNS managed via Cloudflare

---

## Polly / OpenClaw Infrastructure

### OpenClaw Gateway
- **URL**: https://claw.clarencebojangles.dev
- **Runtime**: Homebrew Node v25.9.0 (migrated 2026-05-21)
- **Host**: Brett-Mac-Studio (local)
- **Shell**: zsh

### Knowledge Skill API
- **Port**: `localhost:4201`
- **Engine**: FAISS + SQLite
- **Status**: 436 notes, 428 indexed, 15546 chunks
- **Replaces**: QMD for vault queries

### Polly Router
- **Model**: `polly-router/auto`
- **Previous**: `iblai-router/auto` (deprecated)
- **LaunchAgent**: Updated for Homebrew Node path
- **Health checks**: Running (see cron outputs)

### Agent Network
- **Count**: 61 agents
- **Default model**: Gemini 2.5 Flash / Qwen3 fallback
- **Orchestrator**: Kimi K2.6 (ollamapro/kimi-k2.6)
- **Teams**: 12 defined in `polly-teams.json`

### Crons / Scheduled Tasks

| Job | Schedule | Status |
|-----|----------|--------|
| Morning Brief | Daily 8:00 AM | Active |
| Vault Check | Daily 8:00 AM | Active |
| Wiki Lint | Tue–Sat 6:00 AM | Active |
| Wiki Deep Audit | Sunday 7:00 AM | Active |
| GBrain Pilot | Daily 2:00 AM | Phase 1–3 stable |

---

## Dashboard Infrastructure

### Polly Mission Control Dashboard
- **Detail page**: [[Mission Control Dashboard]] — full architecture, API routes, and operational docs
- **URL**: `http://localhost:3000` (Mac Studio, port 3000)
- **Platform**: Next.js 16 server mode on Mac Studio
- **Remote access**: Tailscale or Cloudflare Tunnel
- **Repo**: `~/.openclaw/workspace/projects/mission-control/`

### API Worker (Deprecated)
- **Note**: The Cloudflare Worker project (`polly-api-worker`) was an empty placeholder. The dashboard now runs as a Node server on Mac Studio with API routes that shell out to the OpenClaw CLI directly. See [[Mission Control Dashboard]] for details.

---

## Development Infrastructure

### Aleph Firmware Build
- **Docker builder**: `aleph-builder` (linux/amd64)
- **AVR32 toolchain**: `/root/avr32-toolchain-linux/bin/` (in container)
- **Docker CLI**: `/Applications/Docker.app/Contents/Resources/bin/docker`
- **Output**: `apps/bees/aleph-bees.hex`
- **Full build command**:
  ```bash
  export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
  cd ~/aleph-repo && docker run --rm --platform=linux/amd64 \
    -v "$(pwd):/aleph" -w /aleph/apps/bees \
    aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"
  ```

### MarkItDown
- **Version**: v0.1.5
- **Usage**: `python3 -m markitdown <file>`
- **Converts**: PDF, DOCX, PPTX, HTML, images → Markdown

---

## Vault Infrastructure

### Vault Core
- **Location**: `/Volumes/polly-workspace/vault`
- **Notes**: 436
- **Indexed**: 428
- **Errors**: 8
- **Chunks**: 15546

### Bloom Pipeline
```
raw-ingest → archived (with bloomed: YYYY-MM-DD)
```

### Domain Folders
| Domain | Path | Purpose |
|--------|------|---------|
| Sigils | `01-Sigils` | Core symbols, identities |
| Signals | `02-Signals` | Inputs, alerts, triggers |
| Scrolls | `03-Scrolls` | Documents, writings |
| Glyphs | `04-Glyphs` | Visual, design artifacts |
| Grids | `05-Grids` | Systems, frameworks, infrastructure |
| Archive | `10-Archive` | Completed, reference |
| Active | `20-Active` | Current projects |
| Ideas | `30-Ideas` | Incubating concepts |
| Learning | `40-Learning` | Courses, study |

### Conventions
- See `VAULT_CONVENTIONS.md` at vault root for full domain definitions
- Frontmatter schema documented there

---

## Related Notes

- [[Dashboard]] — Mission Control dashboard project state
- [[Aleph Firmware]] — Bees development notes
- [[Polly Router]] — Router configuration and provider mesh
- [[OpenClaw]] — Gateway setup and maintenance
- [[Knowledge Skill]] — FAISS/SQLite indexer documentation

---

## To-Do

- [ ] Link individual infrastructure component notes as they are created
- [ ] Add network topology diagram
- [ ] Document backup strategy for each system
- [ ] Add monitoring/alerting coverage matrix
- [ ] Document token rotation schedule
