# Wisey Content Extraction — iMazing Method

Since the API path revealed only analytics and motivation quotes, the full lesson content is likely **pre-bundled** in the app. We'll extract it directly from the app's files on your iPhone.

---

## Tool: iMazing

iMazing is a macOS app that lets you browse iPhone app files — including app data, databases, and bundled content — without jailbreaking.

### Step 1: Download iMazing

**Website:** https://imazing.com/

1. Download the free trial (fully functional for our needs)
2. Install by dragging to Applications
3. Launch iMazing

---

## Step 2: Connect Your iPhone

1. Connect iPhone to Mac Studio via USB cable
2. In iMazing, click your device name
3. If prompted, **Trust This Computer** on your iPhone

---

## Step 3: Create/Refresh a Backup

The backup captures all app data including files you can't normally access.

1. In iMazing, click **Back Up** in the Quick Actions panel
2. Wait for the backup to complete (may take a few minutes)
3. This creates a full snapshot of your iPhone including all app containers

---

## Step 4: Access Wisey App Files

1. In iMazing, click **More** in the Data Shortcuts bar
2. Select **Apps**
3. Click the **cogwheel icon** above the app list
4. Change the filter to show **all apps** (not just File Sharing enabled ones)
5. Find **Wisey** in the list and select it

**Important:** Wisey probably doesn't have File Sharing enabled. If the Documents folder shows as empty/inaccessible, click on the **Backup folder** instead.

---

## Step 5: Browse the Backup Folder

The Backup folder contains the app's full container:

```
Wisey Backup/
├── Documents/
├── Library/
│   ├── Application Support/
│   ├── Caches/
│   ├── Preferences/
│   └── ...
└── ...
```

### What to Look For

| File Type | Likely Location | What It Contains |
|-----------|-----------------|----------------|
| `.db`, `.sqlite`, `.sqlite3` | `Library/Application Support/` | Lesson database |
| `.json` files | `Documents/` or `Library/` | Structured lesson content |
| `.plist` files | `Library/Preferences/` | App settings, metadata |
| `.realm` | `Documents/` or `Library/` | Realm database (common in React Native apps) |
| `.zip`, `.tar` | Anywhere | Bundled content archives |

---

## Step 6: Extract and Inspect

1. **Navigate** through the Wisey backup folder
2. **Look for database files** — especially `.sqlite3`, `.realm`, or `.db`
3. **Copy files to your Mac** — select files, click **Copy to Mac**
4. **Save to:** `~/Downloads/wisey-extract/` or similar

### How to Inspect Files

**SQLite databases:**
- Use **DB Browser for SQLite** (free, download from sqlitebrowser.org)
- Or **TablePlus** (free trial)
- Or command line: `sqlite3 filename.db .tables`

**JSON files:**
- Open in VS Code or any text editor
- Search for lesson titles you recognize

**Realm databases:**
- Use **Realm Studio** (free from MongoDB)
- Or convert to JSON with tools

---

## Step 7: Find the Lesson Content

Once you have files on your Mac:

1. **Search for known lesson text** — use `grep` or text search:
   ```bash
   cd ~/Downloads/wisey-extract/
   grep -r "overthinking wastes potential" .
   ```

2. **Look for tables named:**
   - `lessons`, `courses`, `modules`, `content`, `screens`
   - `steps`, `activities`, `exercises`

3. **Look for JSON structures with:**
   - `title`, `body`, `content`, `text`, `description`
   - `lesson_id`, `course_id`, `module_id`

---

## Expected Content Structure

Based on the Amplitude analytics we saw, lessons have:
- `lesson_id` (UUID)
- `lesson_name` (e.g., "How overthinking wastes potential")
- Multiple `screen_number` steps (e.g., 9–18+)
- `screen_type` (e.g., `interim_step`)

The database likely contains:
```json
{
  "lesson_id": "fb3f8f59-17f7-482a-8f11-fc1c87e21acd",
  "title": "How overthinking wastes potential",
  "screens": [
    {"number": 1, "type": "intro", "content": "..."},
    {"number": 2, "type": "interim_step", "content": "..."}
  ]
}
```

---

## If You Can't Find Database Files

Some apps bundle content in the binary itself (IPA). Alternative:

### Extract the IPA (App Package)

1. In iMazing, go to **Apps** view
2. Find Wisey
3. Right-click → **Extract IPA**
4. The IPA is a ZIP file — rename `.ipa` to `.zip` and extract
5. Look in `Payload/Wisey.app/` for bundled JSON/plist/sqlite files

---

## Next Steps After Extraction

Once you find the lesson content:
1. Export to JSON or Markdown
2. Structure using the vault design from the cartographer:
   - `40-Learning/Wisey/Lessons/`
   - `05-Grids/Mental_Models/Wisey/`
3. Run through the Bloom Pipeline
4. Update the project state file

---

## Quick Reference

| Tool | Purpose | Cost |
|------|---------|------|
| iMazing | Browse/backup iPhone | Free trial |
| DB Browser for SQLite | Inspect .db files | Free |
| TablePlus | Database GUI | Free trial |
| Realm Studio | Inspect .realm files | Free |
| VS Code | Edit JSON/text | Free |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Can't see app files | Make sure you're in the **Backup folder**, not Documents |
| Backup takes forever | Do an incremental backup (iMazing only backs up changes) |
| Files are binary/gibberish | Try a different file — look for `.json`, `.db`, `.sqlite` |
| No database found | Extract the IPA and check the app bundle |
| Encrypted backup | iMazing can handle encrypted backups if you know the password |

---

*Created: 2026-06-08*
*Phase: Path B — App Bundle Extraction*
