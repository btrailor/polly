# Apple Notes Plan — Organize Everything Project

**Date:** 2026-06-28  
**Paradigm version:** v2.3.1

## Current State (from JXA audit)

Apple Notes has 25 top-level folders and ~140 notes. The current structure is a mix of:

- A PARA skeleton (`01_Projects`, `02_Areas`, `03_Resources`, `04_Archives`) that is barely populated.
- A `Gershon Family HQ` folder that already functions as the family coordination hub.
- A large `Notes` catch-all bucket (41 notes) that needs triage.
- Many topical research/creative folders (`Education`, `Jesus Radicals`, `Lessons`, `Marxism`, `Memories`, `Self`) that are candidates for the Obsidian vault.
- A `Recovery` folder containing credentials and recovery codes that should not live in Notes.
- A `Recently Deleted` folder with 1 item.

### Folder inventory

| Folder | Notes | Notes |
|---|---|---|
| 01_Projects | 3 | Aleph Development, Wood finish, Rmr 86 anti microbial mold remover |
| 02_Areas | 0 | Empty |
| 03_Resources | 3 | Good Perennials, Handy Command Line Stuff, Problems associated with industrial monoculture |
| 04_Archives | 0 | Empty |
| Church | 5 | JoF, Worship for 11/22, JoF Tech, Church Growth, Cool Looking Disciples Churches |
| Code | 1 | // import functions |
| EdPol 740 | 7 | Course notes and quotes |
| Education | 23 | Research, memos, thesis-related |
| Gershon Family HQ | 5 | Spending Menu, Progress Bar Guide, Mom and Dad Quick Reference, Iver Dashboard, Alasdair Dashboard |
| Home | 2 | Ypsi, House |
| Issues in Organizing | 1 | Reflection 1 |
| Jesus Radicals | 13 | Writings and quotes |
| Lessons | 17 | Creative/learning notes |
| Marxism | 2 | Paper notes |
| Memories | 2 | Ashe, Alasdair song |
| Notes | 41 | Catch-all dump |
| Notes | 0 | Empty duplicate |
| Practicum | 1 | ESL workshop questions |
| Recently Deleted | 1 | Rev. 07/24/2018 |
| Recovery | 9 | Credentials, recovery codes, guarantees |
| Self | 9 | Foods, supplements, habits, strengths |
| Super Learner Course | 1 | Uses for Cassette Tape Cases |
| Survival & Such | 3 | Camping/bushcraft lists |
| UofM | 1 | UofM |
| Work | 2 | Podcast Idea Notes, Non Profit Idea |

## Design Principles

Apple Notes plays a specific role in the life-OS: **transient, family-facing, offline-accessible scratch paper**.

- **Apple Notes is for:** quick capture, shared family dashboards, shopping/Errands lists, anything the wife or kids need to read/edit, anything needed when offline.
- **Obsidian vault is for:** permanent knowledge, research synthesis, creative project archives, personal reference material.
- **Secure location (1Password / Apple Passwords / locked vault note) is for:** credentials, recovery codes, PINs.

The old PARA folders (`01_Projects`, etc.) are not working. They will be archived or removed.

## Proposed Final Apple Notes Structure

### Zone 1: Family Dashboard
Single shared folder, pinned to top:

- `🏠 Family Dashboard`
  - `Daily Agenda` — today’s schedule, dinner, chores, who has what.
  - `Dinner & Meal Board` — weekly meal plan, freezer inventory, dinner requests.
  - `Chore Board` — recurring kid/family chores and checkoffs.
  - `Grocery & Store List` — live shopping list (mirror of Reminders `Groceries` for store context).
  - `Weekend Plan` — Saturday/Sunday intentions.
  - `Mom and Dad Quick Reference` — existing note, kept here.
  - `Spending Menu` — existing note, kept here.

### Zone 2: Action & Capture
- `⚡ Today` — scratchpad for the current day.
- `✉️ Inbox` — quick capture before triage (replacing `Notes` bucket).
- `🛒 Stores` — Lowe’s, Costco, Target, etc. (current `Lowe’s List` in Reminders; Notes holds context/links).
- `🏡 Home` — home project notes, contractor info, paint colors, appliance manuals.

### Zone 3: Personal Working Notes
- `🎧 Work` — podcast/nonprofit ideas, current active work notes.
- `🎨 Creative` — active music/art/project scratchpads.
- `⛪ Church` — current sermon/tech/growth notes.

### Zone 4: Archive
- `🗄️ Archive` — old notes kept for legal/reference, not active.

## Family Dashboard Design

| Note | Purpose | Update Frequency | Users | Shared |
|---|---|---|---|---|
| Daily Agenda | What’s happening today | Morning + evening | Brett + wife | Yes |
| Dinner & Meal Board | Weekly meals, requests, freezer | Sunday + daily | Brett + wife + kids | Yes |
| Chore Board | Recurring chore checkoffs | Daily | Brett + wife + kids | Yes |
| Grocery & Store List | Store context + large lists | As needed | Brett + wife | Yes |
| Weekend Plan | Saturday/Sunday intentions | Friday evening | Brett + wife | Yes |
| Mom and Dad Quick Reference | Existing reference | As needed | Brett + wife | Yes |
| Spending Menu | Existing budget reference | As needed | Brett + wife | Yes |

## Cleanup Decision Tree

For every existing note, ask:

1. **Is it a credential, recovery code, PIN, or password?** → Move to 1Password / Apple Passwords / locked vault. Delete from Notes.
2. **Is it long-term reference knowledge?** → Move to Obsidian vault under the correct domain folder.
3. **Is it an active family/household task or shared list?** → Move to Family Dashboard or Action folders.
4. **Is it a quick capture that needs triage?** → Move to `✉️ Inbox`.
5. **Is it a completed project or outdated record?** → Move to `🗄️ Archive`.
6. **Is it useless or duplicated?** → Delete.

## Safe Phased Migration Plan

### Phase 1: Create new structure (approval-gated)
Create the folders above. Do not delete old folders yet.

### Phase 2: Triage existing notes
Go folder by folder:
1. `Notes` (41 items) → triage into `✉️ Inbox`, `🗄️ Archive`, or move to vault.
2. `Recovery` → move credentials out of Notes immediately.
3. `Gershon Family HQ` → rename to `🏠 Family Dashboard`, keep existing notes, add missing dashboard notes.
4. Topical folders (`Education`, `Jesus Radicals`, `Lessons`, `Marxism`, `Self`, `Church`, `Memories`) → move to vault where appropriate; keep active notes only.
5. `Home`, `Work`, `01_Projects`, `03_Resources` → keep active items, archive or vault the rest.

### Phase 3: Archive old folders
Only after confirming all useful notes were moved:
- Move `01_Projects`, `02_Areas`, `03_Resources`, `04_Archives`, `Notes`, `Notes (empty)` into `🗄️ Archive`.
- Delete empty duplicate `Notes` folder.

## Privacy & Security Note

The `Recovery` folder contains:
- Tutamail Recovery Code
- Alasdair Apple
- Alasdair locker
- Glasses guarantee card
- Important
- `#doggiesrthebest15!`
- `Changes4life13?`
- Recover Code
- (1 more)

These should not be in Apple Notes. Move to a password manager or an encrypted locked note. This is the highest-priority cleanup item.

## Tool Notes

- The `memo` CLI can manage Apple Notes non-interactively, but requires macOS Automation permissions for Notes.app.
- Read-only JXA scripts work for listing folders and note titles once permissions are granted.
- Bulk moves are safest via the Apple Notes UI drag-and-drop, or via the `memo` CLI once it is permissioned.

## Open Items

- Approve the final folder structure.
- Decide the secure destination for `Recovery` folder credentials.
- Confirm which existing `Gershon Family HQ` notes to keep/merge/rename.
- Determine whether the wife should share the entire `🏠 Family Dashboard` folder or individual notes.
- Schedule the triage session(s) for the `Notes` catch-all.
