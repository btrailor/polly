---
title: "Home Network Infrastructure Map"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
mutable: true
as-of: 2026-04-30
tags:
  - nas
  - ugreen
  - plex
  - immich
  - tailscale
  - docker
  - network
  - map
aliases:
  - "NAS setup"
  - "home server map"
---

# Home Network Infrastructure Map

*Current state of home network and NAS setup. Mutable — update when infrastructure changes.*

## Hardware

**UGREEN NAS**
- Drive 1: 4TB SSD — Ableton Live user library, active audio projects (low-latency requirement)
- Drives 2-4: 8TB HDD ×3 — Music library (Plexamp), photos, documents, media
- Configuration: RAID 5 equivalent for HDDs (~16TB usable with redundancy)

**2012 Mac mini** (TV-connected)
- Running: Plex Media Server + Debrid Media Bridge (for streaming content via Real-Debrid)
- Running: Kodi (backup/alternative viewing interface)
- OS: macOS Monterey via OpenCore Legacy Patcher (OCLP)
- Note: Silver Siri Remote has Bluetooth compatibility issues with OCLP — Logitech K400 is the reliable fallback

## Services

**Plex Media Server** — on Mac mini
- Scans both DMB symlinks (streaming content) AND real NAS media library
- Remote access for family viewing from any device
- Music via Plexamp

**Debrid Media Bridge (DMB)** — on Mac mini
- Runs as Docker container via Colima (or native Python)
- Monitors Real-Debrid account for cached torrents
- Creates symlinks in Plex library folders on Mac mini
- Plex scans symlinks; streams from Real-Debrid when played
- Critical: Plex and DMB must see the same symlink paths

**Immich** — on UGREEN NAS via Docker
- Auto-upload from iPhone
- AI-searchable photos (facial recognition, object detection)
- Replaces iCloud Photos / Google Photos

**Tailscale** — on all machines
- Remote access to NAS, Immich, file shares from anywhere
- More secure than exposing individual services to internet
- Plex handles its own remote access separately

## Network

- Primary machines: wired gigabit ethernet to NAS (required for Ableton workflow)
- File protocol: SMB3 or NFS (faster than AFP)
- Ableton workflow note: Active projects stay local; sample libraries and archive on NAS

## Remote access

- Tailscale VPN for files, Immich, NAS admin
- Plex native remote access for media streaming

## Backup strategy (planned)

NAS is NOT a backup. Need one or both of:
- Cloud backup for critical data (Backblaze B2 or Wasabi)
- Second local backup drive

## Obsidian vault sync (iOS)

iOS Obsidian cannot "Open folder as vault" from network shares. Options:
- **Syncthing** (preferred for infrastructure alignment): Docker container on NAS, Möbius Sync on iOS, syncs vault to iOS local storage
- iCloud (simpler, Apple ecosystem only)
- Working Copy + Git (version control bonus)

See [[How to Sync Obsidian Vault to iOS via Syncthing]]

## Ethernet to basement desk

Desk is freestanding (not against wall). Cleanest option: run ethernet along floor joists in unfinished ceiling, drop through floor at point above desk area using floor grommet. Alternative: wall drop + flat cable under area rug.

*Domain: [[00_Sigils Hub]]*
