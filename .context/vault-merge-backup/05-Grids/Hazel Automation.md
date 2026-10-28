---
title: Hazel Automation
created: 2025-12-01
updated: 2026-03-18
domain: grids
stage: knowledge
tags:
  - workflow
  - automation
  - hazel
  - macos
  - tools
aliases:
  - Hazel
  - File Automation
---
# Hazel Automation

*Rule-based file organization for macOS — the automated layer of the file system.*

---

## Core Rules

### Downloads Folder
- PDFs with "invoice" in name → `~/Documents/Finance/Invoices/`
- Images older than 30 days → `~/Pictures/Archive/`
- `.dmg` files after 7 days → Trash

### Obsidian Vault
- New files in `30-Ideas/` matching pattern → tag as `idea` automatically
- Files moved to `10-Archive/` → add `archived: YYYY-MM-DD` to frontmatter

### NAS Sync
- Designated folders → sync to [[UGREEN NAS Home Server]] WebDAV

---

## Rules to Build

- [ ] Route Supernote exports to Obsidian inbox — see [[Supernote WebDav Integration]]
- [ ] Auto-organize screenshots by project context
- [ ] Archive completed project folders after 30 days of inactivity

---

## Philosophy

Hazel handles the mechanical routing so attention stays on the work. Systems thinking applied at the file level — see [[the architecture of thought]].

---

## Related

- [[Alfred Workflows]] — launcher layer (Hazel is background, Alfred is on-demand)
- [[Apple Shortcuts and Automations]] — mobile automation complement
- [[UGREEN NAS Home Server]] — NAS as automation destination

*Domain: [[00_Grids Hub]]*
