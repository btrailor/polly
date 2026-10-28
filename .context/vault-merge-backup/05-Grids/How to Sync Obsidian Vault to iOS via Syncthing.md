---
title: "How to Sync Obsidian Vault to iOS via Syncthing"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - obsidian
  - syncthing
  - ios
  - nas
  - sync
  - sop
  - self-hosted
---

# How to Sync Obsidian Vault to iOS via Syncthing

*iOS Obsidian cannot "Open folder as vault" from network shares or WebDAV. The self-hosted solution: Syncthing on the NAS syncs the vault to iOS local storage, which Obsidian can then open directly.*

## Why not WebDAV

iOS Obsidian lacks "Open folder as vault" or equivalent WebDAV vault option. WebDAV is available on desktop, not iOS. Mounting via Files app SMB share is also unreliable as an Obsidian vault source on iOS.

## Setup: Syncthing approach

**On UGREEN NAS:**
1. Install Syncthing via Docker container
2. Open Syncthing web interface (typically port 8384)
3. Add your Obsidian vault folder as a shared folder
4. Note the device ID

**On iPhone:**
1. Install **Möbius Sync** (iOS Syncthing client, ~$4)
2. Open Möbius Sync → Add device using NAS's Syncthing device ID
3. Accept folder share from NAS
4. Choose local storage destination (iOS Files app local storage)

**In Obsidian iOS:**
1. Create vault
2. Select the folder Möbius Sync is maintaining
3. Obsidian opens the local copy and syncs via Syncthing

## How it works in practice

- Möbius Sync keeps the iOS local copy in sync with the NAS copy
- Obsidian reads/writes the local copy on iOS
- Changes propagate back to NAS when Möbius is active
- Works over WiFi and via Tailscale for remote access

## Conflict handling

Syncthing uses "last write wins" with conflict copies saved. Unlike native Obsidian Sync, you'll need to manually check for conflict files if editing from multiple devices simultaneously. For mostly-read-on-iOS / mostly-write-on-desktop workflows, conflicts are rare.

## Alternative approaches (trade-offs)

| Option | Cost | Notes |
|--------|------|-------|
| **Syncthing** (above) | ~$4 Möbius app | Self-hosted, infrastructure-aligned |
| Obsidian Sync | $8-10/month | Most reliable, end-to-end encrypted |
| iCloud | Free (with storage) | Apple ecosystem only, vault must live in iCloud Drive |
| Working Copy + Git | Free/paid | Version control bonus, more setup |

*Domain: [[00_Sigils Hub]]*
