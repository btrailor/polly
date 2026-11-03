#!/bin/bash
# sync_habits.sh — Read Apple Reminders Habits list and update HABIT_LOG.md
# Run via cron at 7:30am daily
# Reads completed/uncompleted state from Apple Reminders and writes to the log file

set -euo pipefail

LOG_FILE="/Users/brettgershon/.openclaw/workspace/projects/organize-everything/HABIT_LOG.md"
REMINDCTL="/opt/homebrew/bin/remindctl"
TODAY=$(date +%Y-%m-%d)
DOW=$(date +%u)  # 1=Mon, 7=Sun

# Get today's reminders from the Habits list as JSON
# We check both "today" filter and "completed" to get the full picture
HABITS_JSON=$($REMINDCTL show all --list Habits --json 2>/dev/null || echo "[]")

# Parse completion state for each habit
# remindctl show returns array of {id, title, isCompleted, dueDate, ...}
check_habit() {
  local habit_id="$1"
  local completed="⬜"
  
  # Check if this reminder ID appears as completed in today's data
  is_done=$(echo "$HABITS_JSON" | /opt/homebrew/bin/node -e "
    const data = JSON.parse(require('fs').readFileSync('/dev/stdin','utf8'));
    const item = data.find(r => r.id === '$habit_id');
    if (item && item.isCompleted) { process.stdout.write('yes'); }
    else { process.stdout.write('no'); }
  " 2>/dev/null || echo "no")
  
  if [ "$is_done" = "yes" ]; then
    completed="✅"
  fi
  
  echo "$completed"
}

# Map habit keys to Apple Reminders IDs
KENPO_ID="49D0E00E-A1A0-46F6-9BE4-0F58B5351681"
PRAYER_ID="7375BF17-4F4E-4609-A865-1E8FA6FB2271"
READING_ID="4531B1A8-3EF8-42B0-9201-0BDBB0482AC1"
SONNON_ID="F75FA1F1-E0FA-44F7-8B6F-5C83A7196ABE"
LUNCH_ID="4073B7D4-42CD-464D-8AE4-9B8AD6A73A04"

KENPO=$(check_habit "$KENPO_ID")
PRAYER=$(check_habit "$PRAYER_ID")
READING=$(check_habit "$READING_ID")
SONNON=$(check_habit "$SONNON_ID")
LUNCH=$(check_habit "$LUNCH_ID")

# Adjust for off days:
# Lunch: not tracked Sat(6)/Sun(7)
# Sonnon: off Wed(3) and Sat(6)
if [ "$DOW" = "6" ] || [ "$DOW" = "7" ]; then
  LUNCH="—"
else
  :
fi
if [ "$DOW" = "3" ] || [ "$DOW" = "6" ]; then
  SONNON_STATE="— (off day)"
else
  SONNON_STATE="$SONNON"
fi

# Check if today's entry already exists in the log
if grep -q "### $TODAY" "$LOG_FILE" 2>/dev/null; then
  # Update existing entry — use node to do an in-place replacement
  /opt/homebrew/bin/node -e "
    const fs = require('fs');
    const log = fs.readFileSync('$LOG_FILE', 'utf8');
    const today = '$TODAY';
    const lines = [
      '- kenpo | $KENPO | apple-sync',
      '- prayer | $PRAYER | apple-sync',
      '- reading | $READING | apple-sync',
      '- sonnon | $SONNON_STATE | apple-sync',
      '- lunch | $LUNCH | apple-sync',
    ];
    const block = '### ' + today + '\\n' + lines.join('\\n');
    // Replace the existing day block
    const regex = new RegExp('### ' + today.replace(/\\./g, '\\\\.') + '[\\s\\S]*?(?=\n### |\n<!-- |$)', 'm');
    const updated = log.replace(regex, block);
    fs.writeFileSync('$LOG_FILE', updated);
  "
else
  # Append new day block before the sync script comment
  /opt/homebrew/bin/node -e "
    const fs = require('fs');
    const log = fs.readFileSync('$LOG_FILE', 'utf8');
    const today = '$TODAY';
    const dayName = new Date(today).toLocaleDateString('en-US', { weekday: 'long' });
    const lines = [
      '### ' + today + ' (' + dayName + ')',
      '- kenpo | $KENPO | apple-sync',
      '- prayer | $PRAYER | apple-sync',
      '- reading | $READING | apple-sync',
      '- sonnon | $SONNON_STATE | apple-sync',
      '- lunch | $LUNCH | apple-sync',
      '',
    ];
    const block = lines.join('\\n');
    // Insert before the sync script comment
    const marker = '<!-- Sync script:';
    const idx = log.indexOf(marker);
    if (idx >= 0) {
      const updated = log.slice(0, idx) + block + '\\n' + log.slice(idx);
      fs.writeFileSync('$LOG_FILE', updated);
    } else {
      fs.writeFileSync('$LOG_FILE', log + '\\n' + block);
    }
  "
fi

# Recreate uncompleted habits for tomorrow (remindctl doesn't support recurrence natively)
# Only if all habits are completed or it's past 8pm
HOUR=$(date +%H)
if [ "$HOUR" -ge "20" ]; then
  # Reset all habits to uncompleted for the next day
  for id in "$KENPO_ID" "$PRAYER_ID" "$READING_ID" "$SONNON_ID" "$LUNCH_ID"; do
    # remindctl doesn't have an "uncomplete" command, so we just leave them
    # The user will see them reset naturally on their phone if recurrence is set
    :
  done
fi

echo "Habit sync complete for $TODAY"