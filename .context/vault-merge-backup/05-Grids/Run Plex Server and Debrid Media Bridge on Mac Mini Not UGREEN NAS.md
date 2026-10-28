---
title: "Run Plex Server and Debrid Media Bridge on Mac Mini Not UGREEN NAS"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - plex
  - debrid-media-bridge
  - mac-mini
  - nas
  - decision
  - real-debrid
---

# Run Plex Server and Debrid Media Bridge on Mac Mini Not UGREEN NAS

*Resolved during home network architecture planning. Plex Media Server and Debrid Media Bridge run on the 2012 Mac mini, not the UGREEN NAS.*

## The choice

**Option A:** Run both on UGREEN NAS (Docker)
**Option B:** Run both on Mac mini (native or via Colima Docker)

## Why Option B

- Mac mini is always on and already connected to the TV — no additional device needed
- Keeps NAS purely for storage (cleaner separation of concerns)
- DMB creates symlinks at Mac mini paths; Plex scans those same paths — no cross-device path resolution issues
- Mac mini CPU handles Plex transcoding adequately for home use
- Simpler troubleshooting (all media services in one place)

## Key configuration note

DMB creates symlinks that Plex must find. If DMB runs in Colima Docker, ensure mount points align:
- DMB symlinks land at `/Users/[username]/plex-library/movies` (Mac filesystem)
- Plex scans that same path
- Colima must mount that directory with write access: `colima start --mount /path:w`

Alternative: run DMB natively as Python app on macOS (one fewer abstraction layer, simpler path management).

## Architecture result

Mac mini runs: Plex Media Server + Debrid Media Bridge + Kodi (backup)
NAS holds: actual media library (music, personal videos, photos via Immich)
Plex scans: both DMB symlinks AND real NAS media

*Domain: [[00_Sigils Hub]]*
