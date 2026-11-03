/**
 * LOCK-CHANGE AUTOMATION
 * Target: Brett's Mailbox Key Tracking
 * Sheet: https://docs.google.com/spreadsheets/d/1jV3WOZMVTxB04vBHkmQjwWXfTxxWkMbBwo6xYZ5ul3M/edit
 *
 * Required tabs:
 *   1. Master_Mailbox_Keys (A: Apartment, B: Mailbox_Hook, C: Mailbox_Key_Symbol, D: Area)
 *   2. Master_Door_Keys    (A: Hook, B: Door_Key_Symbol)
 *   3. Import_Dropzone     (paste mailbox-only export here, headers + data)
 *   4. Turnover_Log        (A: available, B: Neighborhood, C: Apartment, D: Old_Hook,
 *                         E: Old_Key (apartment door key), F: Manual_Count_DO_NOT_POPULATE,
 *                         G: New_Hook, H: New_Key, I-K: leave blank)
 *   5. Processed_Ids       (A: Message_ID) — auto-created by the script
 *
 * Setup:
 *   1. Open Sheet → Extensions → Apps Script
 *   2. Paste this entire file into the script editor, replacing any default code.
 *   3. Save (Ctrl/Cmd + S).
 *   4. Close and reopen the Sheet to see the "Polly" menu.
 *   5. Run Sync Mailbox Hooks once after dropping data into Import_Dropzone.
 *   6. Authorize Gmail/Sheets access when prompted.
 *   7. Create Gmail filter: from:sl-keyinventory-system@umich.edu has:"will be installed on door" → apply label LockChange.
 *   8. Add time-driven trigger: processLockChanges, Hour timer, Every hour.
 */

function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('Polly')
    .addItem('Sync Mailbox Hooks', 'syncMailboxHooks')
    .addItem('Process Lock Changes Now', 'processLockChanges')
    .addToUi();
}

/**
 * Reads mailbox-only export from Import_Dropzone and updates Master_Mailbox_Keys.
 * Master_Door_Keys is treated as static and is not modified here.
 *
 * Export columns (0-indexed):
 *   0: System ("mailbox")
 *   1: Key_Symbol
 *   2: Type
 *   3: Function
 *   4: Hook
 *   5-7: (unknown)
 *   8: Associated_Door (e.g., "1958-mailbox")
 */
function syncMailboxHooks() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const dropzone = ss.getSheetByName('Import_Dropzone');
  const masterMailbox = ss.getSheetByName('Master_Mailbox_Keys');

  if (!dropzone || !masterMailbox) {
    SpreadsheetApp.getUi().alert('Required tabs missing: Master_Mailbox_Keys and Import_Dropzone.');
    return;
  }

  const data = dropzone.getDataRange().getValues();
  if (data.length <= 1) {
    SpreadsheetApp.getUi().alert('No data found in Import_Dropzone.');
    return;
  }

  const rows = data.slice(1);
  const masterMailboxData = masterMailbox.getDataRange().getValues();
  const masterApts = masterMailboxData.map(row => row[0].toString());

  rows.forEach(row => {
    const system = row[0] ? row[0].toString().trim().toLowerCase() : '';
    if (system !== 'mailbox') return;

    const rawDoor = row[8] ? row[8].toString() : '';
    if (!rawDoor) return;

    const aptNum = rawDoor.replace(/-mailbox/i, '').trim();
    const hook = row[4] ? row[4].toString().trim() : '';
    const symbol = row[1] ? row[1].toString().trim() : '';

    const areaMatch = hook.match(/^(NW\d)/i);
    const area = areaMatch ? areaMatch[1].toUpperCase() : '';

    const existingIndex = masterApts.indexOf(aptNum);
    if (existingIndex !== -1) {
      masterMailbox.getRange(existingIndex + 1, 2, 1, 3).setValues([[hook, symbol, area]]);
    } else {
      masterMailbox.appendRow([aptNum, hook, symbol, area]);
      masterApts.push(aptNum);
    }
  });

  dropzone.clear();
  SpreadsheetApp.getUi().alert('Sync complete. Mailbox hooks updated.');
}

/**
 * Scans Gmail for LockChange label, parses apartment door changes,
 * looks up old mailbox hook and the door key on that hook, and writes to Turnover_Log.
 * Skips emails for doors ending in -Mailbox (mailbox core changes).
 * Processes every message in a labeled thread, not just the first.
 * Deduplicates by Gmail message ID and only processes messages from 2026-05-27 onward.
 */
function processLockChanges() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const masterMailbox = ss.getSheetByName('Master_Mailbox_Keys');
  const masterDoor = ss.getSheetByName('Master_Door_Keys');
  const logSheet = ss.getSheetByName('Turnover_Log');

  if (!masterMailbox || !masterDoor || !logSheet) {
    Logger.log('Required tabs missing: Master_Mailbox_Keys, Master_Door_Keys, and Turnover_Log.');
    return;
  }

  const labelName = 'LockChange';
  const label = GmailApp.getUserLabelByName(labelName);
  if (!label) {
    Logger.log('Label "LockChange" not found. Create it in Gmail first.');
    return;
  }

  // Deduplication sheet: tracks every Gmail message ID already processed.
  let processedSheet = ss.getSheetByName('Processed_Ids');
  if (!processedSheet) {
    processedSheet = ss.insertSheet('Processed_Ids');
    processedSheet.appendRow(['Message_ID']);
  }
  const processedIds = processedSheet.getDataRange().getValues()
    .slice(1)
    .map(row => String(row[0]).trim())
    .filter(id => id);

  // Only process messages received on or after this date.
  const cutoffDate = new Date('2026-05-27T00:00:00Z');

  const threads = GmailApp.search('label:' + labelName + ' after:2026/5/27');
  const mailboxData = masterMailbox.getDataRange().getValues();
  const doorData = masterDoor.getDataRange().getValues();

  threads.forEach(thread => {
    let processedAny = false;

    thread.getMessages().forEach(message => {
      // Skip messages older than cutoff and already-processed messages.
      if (message.getDate() < cutoffDate) return;

      const messageId = message.getId();
      if (processedIds.includes(messageId)) return;

      const body = message.getPlainBody();

      // Skip mailbox-core emails (e.g., door 2524-Mailbox)
      if (/door [\d-]+-Mailbox/i.test(body)) {
        processedIds.push(messageId);
        processedSheet.appendRow([messageId]);
        return;
      }

      const doorMatch = body.match(/installed on door ([\d-]+)/);
      const hookMatch = body.match(/Hook ([A-Z0-9\-/]+)/);
      const keyMatch = body.match(/Key ([A-Z0-9-]+) on Hook/);

      if (doorMatch && hookMatch && keyMatch) {
        const aptNum = doorMatch[1];
        const newHook = hookMatch[1];
        const newKey = keyMatch[1];

        // Derive neighborhood from new hook prefix, e.g., NW4-A-22 -> NW4
        const neighborhoodMatch = newHook.match(/^(NW\d)/i);
        const neighborhood = neighborhoodMatch ? neighborhoodMatch[1].toUpperCase() : '';

        let oldHook = 'NOT FOUND';
        let oldKey = 'NOT FOUND';

        // Find mailbox row for this apartment to get the Old Hook
        for (let i = 0; i < mailboxData.length; i++) {
          const masterApt = String(mailboxData[i][0] || '').trim();
          if (masterApt === aptNum) {
            oldHook = mailboxData[i][1];
            break;
          }
        }

        // Find the door key currently sharing that hook
        if (oldHook !== 'NOT FOUND') {
          for (let i = 0; i < doorData.length; i++) {
            if (String(doorData[i][0] || '').trim() === oldHook) {
              oldKey = doorData[i][1];
              break;
            }
          }
        }

        // Diagnostic logging
        Logger.log('Apt: ' + aptNum + ' | Neighborhood: ' + neighborhood + ' | OldHook: ' + oldHook + ' | OldKey: ' + oldKey);

        // Write to Turnover_Log using existing sheet schema:
        // A: (available), B: Neighborhood, C: Apartment, D: Old Hook,
        // E: Old Key, F: Manual count (do not populate),
        // G: New Hook, H: New Key, I-K: leave blank
        logSheet.appendRow([
          '',            // A
          neighborhood,  // B
          aptNum,        // C
          oldHook,       // D
          oldKey,        // E
          '',            // F: manual count - DO NOT populate
          newHook,       // G
          newKey,        // H
          '',            // I
          '',            // J
          ''             // K
        ]);

        processedAny = true;
      }

      // Always record the message ID so it is never re-processed.
      processedIds.push(messageId);
      processedSheet.appendRow([messageId]);
    });

    if (processedAny) {
      thread.removeLabel(label);
    }
  });
}
