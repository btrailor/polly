# Family Vault — Project State

## Scope

The **Family** Obsidian vault is the family's shared coordination space:
chores, meals, house care, kids' allowance, messages, and phone numbers.
It is separate from Brett's personal Kept GTD / Supernote workflow, which
stays in the main vault and is not displaced by this.

**Live vault:** `/Volumes/polly-workspace/Obsidian/Family` (NAS — source of truth)

> The copy at `projects/organize-everything/family-vault/` is a stale
> scratch copy, is not git-tracked, and is NOT the live vault. Do not edit it.

## Architecture (current)

| Piece | Location |
|---|---|
| Vault root | `/Volumes/polly-workspace/Obsidian/Family` |
| Phone / scroll dashboard | `00_Dashboard/Dashboard.md` |
| Wall display | `00_Dashboard/Family Dashboard.canvas` |
| Panel cards (one query each) | `00_Dashboard/Cards/*.md` |
| Per-person hubs | `People/<Name>.md` |
| Chores (source of truth) | `Chores/*.md` |
| House-care rhythm | `Chores/House Care.md` |
| Meals | `Meals/Days/<Day>.md`, `Meals/Weekly Plan.md` |
| Money (private ledger) | `Money/Family Ledger.md` |
| Messages | `Messages/*.md` |
| Static reference | `Reference/Phone Numbers.md` |
| Kiosk stylesheet | `.obsidian/snippets/family-display.css` |

**Sync:** self-hosted CouchDB LiveSync at `https://couchdb.clarencebojangles.dev`,
database `obsidian-family`. Brett's main vault (`obsidiannotes` db) is
separate. Credentials in
`~/.openclaw/workspace/scripts/.livesync-family-env`.

**Devices:** Mac Studio (source, editing, automation) · Brett's iPhone (done)
· wife's iPhone (pending) · Apollosign Android kiosk (pending).

## Status as of 2026-11-20

### Done
- LiveSync working; vault loads on Brett's iPhone; fresh-device pulls report
  `rep=true` with all files present.
- **Every dashboard panel repaired and render-verified.** Zero query errors,
  zero `null` cells, zero empty panels across Dashboard, all 8 Cards, both
  People hubs, and Weekly Plan.
- Canvas wall display built with 8 live cards (Today date band, Dinner, House
  Care, Messages, Balances, Kids Chores, This Week, Family Chores), all
  rendering embedded query content with nothing clipped.
- Per-person hubs built for Alasdair and Iver (chores, balance, messages,
  references) plus `People/Template_Person.md`.
- `Reference/Phone Numbers.md` restored.
- House-care focus now auto-selects from the weekly rhythm — no manual
  frontmatter edit.
- "Done Today" uses dynamic `done on today` instead of a hardcoded date.
- Weekly meals ordered Mon→Sun via a `sortorder` field.
- LiveSync debug log excluded from sync (`syncIgnoreRegEx`).
- **LiveSync conflict fixed:** `.obsidian/workspace.json` was being synced and
  every device overwrote the others. Restored LiveSync's default ignore list
  (includes `\/workspace.json$`, `\/workspace-mobile.json$`). Deliberately
  kept `community-plugins.json` / `core-plugins.json` in sync so Dataview and
  Tasks auto-enable on a newly-added device.
- Skill `~/.openclaw/workspace/skills/obsidian-dataview-tasks/` records the
  verified query syntax, the failure modes, and the CDP verification recipe.

### Content still provisional — needs Brett's real data
Everything below is sample content authored during setup. It renders
correctly but is not real:
- Meals (Tacos, Chicken and rice, Pasta, Sheet pan chicken, Pizza night,
  Burgers, Roast dinner)
- Ledger transactions and the `$10` / `$8` weekly allowance amounts
- Soccer sign-up message
- Chore lists (18 tasks across Alasdair, Iver, Family)

### Open items
1. Wife's iPhone: confirm LiveSync pull completes and the dashboard renders.
2. Apollosign: install Obsidian, load the vault, enable the `family-display`
   CSS snippet, apply Android screen pinning, confirm the canvas fits 1920x1080.
3. Replace provisional content above with Brett's real data.
4. Decide whether real family-calendar events stay in Apple Calendar or become
   Obsidian data. The dashboard currently has **no calendar/agenda section**.
5. Parent-only ledger isolation: Obsidian LiveSync has no per-note or
   per-device roles. The current protection is obscurity + unlinked note +
   kiosk lockdown. A true parent-only ledger needs a separate vault or
   credential.
6. `$-5 (Alasdair)` style slash commands for Obsidian were requested but not
   yet implemented.

## Non-negotiables
- One source of truth per domain. Chores live only in `Chores/`; transactions
  only in `Money/Family Ledger`; the dashboard is a **view**, never a source.
- The Apollosign is a household display: no general browsing, no YouTube, no
  editing controls, no private individual work.
- Zero-friction and glanceable; usable by the kids.
- Never link `Money/Family Ledger.md` from `00_Dashboard/`.

## Verification method
Render-verify by driving Obsidian over CDP
(`--remote-debugging-port=9222`) and reading the live preview DOM for
`.block-language-dataview` / `.block-language-tasks`. See the
`obsidian-dataview-tasks` skill for query syntax and the debugging checklist.
