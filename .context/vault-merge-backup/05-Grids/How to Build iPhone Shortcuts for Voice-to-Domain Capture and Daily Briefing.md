---
title: "How to Build iPhone Shortcuts for Voice-to-Domain Capture and Daily Briefing"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - ios
  - shortcuts
  - obsidian
  - capture
  - workflow
  - sop
  - automation
aliases:
  - "iOS shortcuts build guide"
  - "voice to Obsidian shortcut"
  - "domain launcher shortcut"
---

# How to Build iPhone Shortcuts for Voice-to-Domain Capture and Daily Briefing

*Step-by-step build instructions using actual Shortcuts app action names. Prioritize: Voice-to-Domain Router first (bridges fleeting thoughts to structured system), Domain Launcher second (reduces context-switch friction). Build the others only when you notice yourself repeatedly doing the manual equivalent.*

## Prerequisite

Obsidian Mobile installed with vault synced. Know your vault name and folder paths.

---

## 1. Voice-to-Domain Router

Records voice, transcribes it, lets you pick a domain, creates a note in the right Obsidian inbox.

**Action 1:** `Record Audio` — Start Recording Immediately, Finish on Tap

**Action 2:** `Get Text from Input` — auto-connects to audio output (transcription)

**Action 3:** `Choose from Menu` — Prompt: "Which domain?" — Items: Sigils, Signals, Scrolls, Glyphs, Grids

**Under each menu item**, add:

**Action 4:** `Set Variable` — Variable Name: `FolderPath` — Value: e.g. `01-Sigils/30-Ideas` (adjust to your actual paths)

**Action 5:** `Text` — Content:
```
---
created: [tap Magic Variable → Current Date]
type: voice-capture
domain: [domain name]
---

[tap Magic Variable → Transcribed Text from Action 2]
```

**Action 6:** `Set Variable` — Variable Name: `NoteContent` — Value: Text from Action 5

**Action 7:** `Text` — Content: `Voice Note - ` + Current Date (Short format) + `.md`

**Action 8:** `Set Variable` — Variable Name: `FileName` — Value: Text from Action 7

**Action 9:** `Open URLs` — URL:
```
obsidian://new?vault=[YourVaultName]&file=[FolderPath]/[FileName]&content=[NoteContent]
```
Replace `[YourVaultName]` with literal vault name; use Magic Variables for `FolderPath`, `FileName`, `NoteContent`.

**Action 10:** `Show Notification` — Text: "Note created in [FolderPath]"

**Name:** "Voice to Domain" | Add to home screen or lock screen widget.

---

## 2. Domain Launcher

Presents domain menu, opens relevant app stack for the chosen domain.

**Action 1:** `Choose from Menu` — Prompt: "Launch Domain" — Items: Sigils, Signals, Scrolls, Glyphs, Grids

**Under "Sigils":**
- `Open App` → VS Code (or Textastic/Kodex on mobile)
- `Wait` → 2 seconds
- `Open URLs` → `obsidian://open?vault=[VaultName]&file=01-Sigils`

**Under "Signals":**
- `Open URLs` → Safari with norns maiden URL (`http://norns.local`) or norns docs
- `Wait` → 1 second
- `Open URLs` → `obsidian://open?vault=[VaultName]&file=02-Signals`

**Under "Scrolls":**
- `Open App` → Obsidian (or iA Writer if drafting there)
- `Open URLs` → `obsidian://open?vault=[VaultName]&file=03-Scrolls`

**Under "Glyphs":**
- `Open App` → Affinity Designer (iOS) if installed
- `Open URLs` → `obsidian://open?vault=[VaultName]&file=04-Glyphs`

**Under "Grids":**
- `Open URLs` → `obsidian://open?vault=[VaultName]&file=05-Grids`

**Name:** "Domain Launcher" | Add to home screen.

---

## 3. Daily Briefing Generator

Pulls calendar, weather, reminders — formats for Obsidian daily note.

**Action 1:** `Current Date` — save as Magic Variable

**Action 2:** `Format Date` — Custom format: `YYYY-MM-DD`

**Action 3:** `Get Upcoming Events` — From: All Calendars, Duration: 1 day

**Action 4:** `Get Items from Reminders` — List: All, Status: Incomplete, Due: Today

**Action 5:** `Weather Conditions` — at Current Location

**Action 6:** `Text` — build the briefing block:
```
## [[Date formatted]] Daily Briefing

**Weather**: [Magic Variable → Weather Conditions]

**Today's Events**:
[Magic Variable → Calendar Events]

**Today's Reminders**:
[Magic Variable → Reminders]

**Focus**:

**Notes**:
```

**Action 7:** `Open URLs` →
`obsidian://new?vault=[VaultName]&file=00-System/Daily/[FormattedDate]&content=[BriefingText]`

**Name:** "Daily Briefing" | Set as automation on morning alarm dismiss.

---

## Key Obsidian URL scheme reference

```
obsidian://new?vault=VAULT&file=PATH/FILENAME&content=CONTENT
obsidian://open?vault=VAULT&file=PATH/FILENAME
```

- `vault`: exact vault name (case-sensitive)
- `file`: path relative to vault root, no `.md` extension
- `content`: URL-encoded text (Shortcuts handles encoding automatically when using Magic Variables)

## Build order priority

1. Voice-to-Domain Router (highest leverage — bridges capture gap)
2. Domain Launcher (second — reduces context-switch friction)
3. Daily Briefing Generator (third — only if current Supernote briefing isn't covering this)

*Domain: [[00_Sigils Hub]]*
