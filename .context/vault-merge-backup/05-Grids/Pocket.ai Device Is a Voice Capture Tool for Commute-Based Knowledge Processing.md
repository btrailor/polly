---
title: "Pocket.ai Device Is a Voice Capture Tool for Commute-Based Knowledge Processing"
created: 2026-08-08
updated: 2026-08-17
domain: grids
stage: reference
tags:
  - pocket
  - voice-capture
  - workflow
  - tooling
aliases: []
pocket_source: pocket-ai
pocket_conversation_date: 2026-08-08
pocket_conversation_title: "Getting Started with Pocket"
pocket_fragment_source: summary.md
bloomed: 2026-08-17
---

# Pocket.ai Device Is a Voice Capture Tool for Commute-Based Knowledge Processing

*The Pocket.ai device captures calls, meetings, and voice notes via a wearable hardware button, exporting structured transcripts, summaries, and action items to an Obsidian vault through LiveSync.*

---

## Device Operation

- **Power:** Hold side button 5 seconds to turn on/off
- **Pairing:** Blinking blue = ready to pair; solid blue = paired
- **Recording:** Press side button once to start (solid amber), press again to stop
- **Modes:** Side switch up = Call Mode (phone calls via vibration mic), down = Conversation Mode (in-person)

## LED Reference

| Light | Meaning |
|-------|---------|
| Blinking Blue | Ready to pair |
| Solid Blue | Paired |
| Solid Amber | Recording |
| Green / Amber / Red (double-press) | Battery level |
| Blinking Purple | Firmware update |
| Blinking Green | Charging |
| Solid Green | Fully charged |

## Battery and Maintenance

- Double-press to check battery: Green = full, Amber = half, Red = low
- Charge via USB-C; blinks green while charging, solid green when full
- App notifies when firmware update available; LED blinks purple during update

## Integration with Vault

Pocket conversations export to `/pocket/Conversations/YYYY-MM-DD/<title>/` with four files:
- `transcript.md` — raw transcript
- `summary.md` — AI-generated summary
- `mindmap.md` — structured outline
- `action-items.md` — checklist of items

The [[Pocket Bloom Pipeline]] processes these into bloomed vault notes with proper frontmatter, archiving transcripts to `10-Archive/pocket-transcripts/`.

## Mindmap

- Getting Started with Pocket
  - Initial Setup: Turn On Device, Pair with App
  - Recording: From Device, From App
  - Recording Modes: Call Mode, Conversation Mode
  - Device Management: Battery Check, Power Control
  - LED Indicators: Status Lights
  - Maintenance: Charging, Firmware Updates

---

## Related

- [[Pocket Bloom Pipeline]] — the automation that files Pocket conversations into vault notes
- [[00_Grids Hub]] — systems and tooling domain

*Domain: [[00_Grids Hub]]*