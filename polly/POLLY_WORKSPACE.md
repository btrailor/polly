# POLLY_WORKSPACE.md — Setup Log

## 2026-04-12: Exec & Obsidian Configuration

### Exec Fix (capabilities=none)

**Root cause**: Two issues stacked on each other.

1. **Gateway config**: `agents.list[0]` (id: "main") had `tools.allow: ["web_search", "web_fetch"]` — a whitelist that excluded exec/process. **Fix**: Removed the `allow` list entirely from the main agent config.

2. **Node routing**: Two nodes both named "Brett's MacBook Pro" were connected:
   - CLI node-host (`6a098c60...`): client `node-host/node` — has `system.run`, `system.run.prepare`, `system.which`
   - macOS app (`71fa6f84...`): client `openclaw-macos/node` — has `system.run`, `system.which` but **not** `system.run.prepare`
   
   Gateway was routing exec to the macOS app node, which doesn't support `system.run.prepare`.
   
   **Fix**: Pinned exec to the CLI node-host:
   ```bash
   openclaw config set tools.exec.node "6a098c60c806987039ee1235074e6fa10369c9886f45ccf6345ddcbbec291681"
   ```

**Current exec config** (in `openclaw.json` → `agents.list[0].tools`):
```json
{
  "exec": {
    "host": "node",
    "security": "full",
    "ask": "off"
  }
}
```

### macOS App Config Page Blank

- As of v2026.4.11, the Settings/Config page in the macOS app shows "no config sections available."
- **Not caused by our changes** (config diff was trivial — a timestamp and a bluebubbles toggle).
- Likely an app bug. Monitor for updates.

### obsidian-cli

- **Installed via**: `brew install yakitrak/yakitrak/obsidian-cli` (v0.2.3, already present)
- **Default vault set**: `vault` → `/Users/brettgershon/mnt/polly-vault/vault`
- **Note**: The previous session referenced `nicholasgasior/tools/obsidian-cli` — that tap doesn't exist. Correct tap is `yakitrak/yakitrak`.

### Obsidian Vaults (from `~/Library/Application Support/obsidian/obsidian.json`)

| Name | Path | Notes |
|------|------|-------|
| 02_Organizer | `~/Documents/02_Organizer` | Local |
| Organizer | `~/Library/Mobile Documents/iCloud~md~obsidian/Documents/Organizer` | iCloud-synced |
| vault (active) | `~/mnt/polly-vault/vault` | NAS mount — primary vault |

### NAS Vault Sync (TODO)

- Goal: Use NAS as cloud for Obsidian vault, sync to iPhone without iCloud or Obsidian Sync.
- `~/mnt/polly-vault/vault` is a mount from Brett's NAS.
- Sync-to-phone solution still in progress (separate project).

### Vault Structure (post-reorg)

```
00-System/ (13 notes)  ← daily notes, templates, meta
01-Sigils/ (6 notes)   ← code, infrastructure, technical
02-Signals/ (20 notes) ← audio, norns, synthesis, performance
03-Scrolls/ (8 notes)  ← writing, essays, pedagogy
04-Glyphs/ (4 notes)   ← visual work
05-Grids/ (12 notes)   ← systems, tools, workflows
10-Archive/ (2 notes)  ← completed/dormant
20-Active/ (10 notes)  ← active projects
30-Ideas/ (7 notes)    ← seeds, concepts
40-Learning/ (2 notes) ← curricula
VAULT_CONVENTIONS.md   ← vault constitution (root)
```

85 total notes, 80 content notes with 100% frontmatter compliance.

### Vault Reorganization (2026-04-12)

**Phase 1 — Structural cleanup:**
- Removed duplicate `02-Signal/` folder (old hub was redundant with `02-Signals/`)
- Moved `Six Parts Seven Sound Design Guide` from `03-Scrolls/` → `02-Signals/` (it's a sound design recipe)
- Deleted empty `Untitled.canvas` and `Untitled.base`
- Removed root `state-of-play.md` duplicate (`00-System/` copy is canonical)

**Phase 2 — Naming fixes (7 files):**
- Renamed lowercase files to Title Case per convention
- `on error as instrument` → `On Error As Instrument`
- `teaching ai obsolescence guide` → `Teaching AI Obsolescence Guide`
- `the architecture of thought` → `The Architecture of Thought`
- `the garden I want to spend time in` → `The Garden I Want to Spend Time In`
- `diy-resistance-tech-guide` → `DIY Resistance Tech Guide`
- `flora` → `Flora`, `mlre` → `Mlre`

**Phase 3 — Frontmatter backfill (80 files):**
- Added/enriched YAML frontmatter per VAULT_CONVENTIONS.md schema
- Every note now has: `title`, `created`, `updated`, `domain`, `stage`, `tags`
- Project notes also have `maturity` and `status`
- Domain and tags inferred from folder location + content keywords
- 100% compliance achieved

**Pruning:**
- Moved `Two Tangles` to `10-Archive/` (released v0.1, status → complete)
- `state-of-play.md` is stale (Dec 2025) — noted for future refresh
- Manual index notes (`Active Projects.md`, `Ideas.md`, `Archive.md`) kept for now but hubs + Dataview should replace them

### Pruning Strategy (ongoing)

| Target | Action |
|---|---|
| Stale index notes | Replace with Dataview queries in hub notes, then archive |
| Dormant projects in 20-Active | Move to 10-Archive with `status: archived` when clearly dead |
| Overly long LLM-generated guides | Trim to essentials + personal annotations |
| Dead external links (claude.ai, etc.) | Strip URLs, preserve context as prose |
| Duplicate content across notes | Merge into canonical note |

**Never prune:** Ideas (even tiny), personal essays, anything with unique voice or decisions.
