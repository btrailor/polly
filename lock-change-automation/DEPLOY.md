# Lock-Change Automation — Deployment Guide

## What this does
Automates Brett's apartment turnover mailbox-key workflow:
- Imports key-management exports into a master lookup of apartment → current mailbox hook/key.
- Parses lock-change emails, looks up the old mailbox hook/key, and appends a turnover row.
- Ignores mailbox-core change emails (e.g., `door 2524-Mailbox`).

## Google Sheet tabs required

| Tab | Columns | Purpose |
|-----|---------|---------|
| `Master_Mailbox_Keys` | A: Apartment, B: Mailbox_Hook, C: Mailbox_Key_Symbol, D: Area | Source of truth for old hook/key |
| `Import_Dropzone` | A–I mirroring the raw export | Paste area exports here, then run sync |
| `Turnover_Log` | A: Date, B: Apartment, C: Old_Hook, D: Old_Key, E: New_Hook, F: New_Key, G: Status | Auto-generated turnover rows |

## Step 1 — Install Apps Script
1. Open the copy Google Sheet: https://docs.google.com/spreadsheets/d/1jV3WOZMVTxB04vBHkmQjwWXfTxxWkMbBwo6xYZ5ul3M/edit
2. Go to **Extensions → Apps Script**.
3. Replace the default `Code.gs` contents with the entire contents of `AppsScript.gs`.
4. Save (Ctrl/Cmd + S).
5. Close and reopen the Sheet. A **Polly** menu should appear.

## Step 2 — Authorize scopes
The first time you run a script function that touches Gmail or Sheets:
1. Click **Review Permissions**.
2. Select the Google account.
3. On the "Google hasn't verified this app" screen, click **Advanced → Go to [Project Name] (unsafe)**.
4. Allow Gmail and Sheets access.

## Step 3 — Create Gmail filter
1. In Gmail, click the **search options** icon in the search bar.
2. **From:** `sl-keyinventory-system@umich.edu`
3. **Has the words:** `"will be installed on door"`
4. Click **Create filter**.
5. Check **Apply the label:** and choose `LockChange` (create it if needed).
6. Check **Also apply filter to matching conversations** if you want to process existing emails.
7. Click **Create filter**.

## Step 4 — Add hourly trigger
1. In Apps Script, click the **Triggers** clock icon on the left.
2. Click **+ Add Trigger**.
3. Choose function: `processLockChanges`
4. Select event source: `Time-driven`
5. Select type: `Hour timer`
6. Select interval: `Every hour`
7. Save.

## Step 5 — Test the workflow
1. Paste one area export into `Import_Dropzone`.
2. Click **Polly → Sync Mailbox Hooks**. Verify `Master_Mailbox_Keys` populates and `-mailbox` is stripped from apartment numbers.
3. Make sure a lock-change email has the `LockChange` label.
4. Click **Polly → Process Lock Changes Now**. Verify a row appears in `Turnover_Log`.
5. Once verified, replicate the setup in the production sheet.

## Notes
- Export files are area-specific (NW1, NW2, NW4, NW5). Paste one at a time; the script merges/updates by apartment.
- If `Master_Mailbox_Keys` doesn't have an apartment when a lock-change email arrives, the log will show `NOT FOUND` for old hook/key.
- The script strips the label after processing, so emails are not processed twice.
