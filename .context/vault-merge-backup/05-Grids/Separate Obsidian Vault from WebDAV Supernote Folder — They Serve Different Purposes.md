---
title: "Separate Obsidian Vault from WebDAV Supernote Folder — They Serve Different Purposes"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - nas
  - obsidian
  - webdav
  - supernote
  - decision
  - folder-structure
  - icloud
---

# Separate Obsidian Vault from WebDAV Supernote Folder — They Serve Different Purposes

*Resolved during NAS folder structure review. Keeping Obsidian vault on the WebDAV share was adding sync complexity without meaningful benefit — Supernote doesn't edit the vault. The correct architecture separates concerns clearly.*

## The problem with vault-on-WebDAV

- Sync conflicts (Obsidian expects fast local filesystem, not network WebDAV)
- Supernote clutter (irrelevant files in device interface)
- Slower vault performance
- No actual benefit: you don't edit the vault from Supernote

## Proposed architecture

**iCloud Documents/**
- `Obsidian/` — vault here: fast sync, local caching, works offline, iCloud handles cross-device
- `Active/` — current 20-Active project files needing device mobility

**NAS WebDAV (`personal_folder/`)**
- `Books/` — Supernote reading library
- `Briefings/` — export target from Obsidian (one-way: Obsidian → Supernote)
- `Capture/` — Supernote capture → processing pipeline (two-way)
- `Archive/` — reference material, completed projects

## Information flows

- Obsidian briefings → WebDAV Briefings (one-way export)
- Supernote captures → local processing (two-way)
- Everything else: NAS for bulk/archive, iCloud for active/vault

## Result

- Reduced iCloud footprint (vault + active work only, not entire library)
- Supernote WebDAV focused on device-specific needs
- Clear one-way flows prevent conflicts
- Vault performance fast and local

## WebDAV as data destination, not workspace

Key mental model: WebDAV folders are **data storage**, not **working directories**. Work happens in local project folders that may *export* to WebDAV. Never run npm installs, build processes, or active development in WebDAV folders.

*Domain: [[00_Sigils Hub]]*
