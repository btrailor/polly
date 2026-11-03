# Apple Reminders Migration Plan — "Organize Everything"

**Date:** 2026-06-28 (revised)
**Priority:** Zero data loss
**Approach:** Create new lists alongside the old ones; leave all 9 existing lists untouched as a live archive. Brett approves each step before execution.
**Status:** Revised; no commands or scripts executed yet.

---

## Safer Migration Principle

To avoid any risk of losing reminders, lists, or sharing settings:

1. **Do not rename, merge, or delete** any of the 9 existing lists.
2. **Create the new list structure as brand-new lists** in Apple Reminders, alongside the old ones.
3. **Copy or manually re-create only the reminders that are active and relevant** in the new lists.
4. **Test the new system for a few weeks** before considering any cleanup of old lists.
5. Only after Brett confirms the new system works will old lists be reviewed and optionally deleted.

---

## Automation Audit Findings (summary)

- **Apple Shortcuts** can create/delete lists, create reminders (including recurring), and query reminders. It **cannot** rename lists in place or share lists.
- **AppleScript/JXA** can create lists and add reminders. Recurring reminders are awkward; Shortcuts is better for recurrence. No API for sharing.
- **CLI/Homebrew** has no robust tool for this task. `reminders-cli` is limited and largely read-only.
- **Siri** is not reliable for bulk creation. A loop-based Shortcut is the correct bulk method.
- **Sharing lists** has no programmatic API and must be done in the Reminders UI.

See section **Automation Reference** at the end for exact Shortcuts/AppleScript/JXA snippets.

---

## New List Structure

Create these lists by hand in Apple Reminders. Keep the names simple and consistent.

| New list | Purpose | Shared with wife? | Notes |
|---|---|---|---|
| `To Do` | Personal actionable tasks | No | Replaces `To Do!` with a calmer name. |
| `House` | Home maintenance and recurring chores | **Yes** | Replaces `House Work`. |
| `Aspirations` | Long-term goals, vision, bucket list | No | Replaces old `Aspirations`. |
| `Family` | Shared family coordination | **Yes** | Replaces old `Family`. |
| `Projects` | Active personal/home projects and their next actions | No | Absorbs the project-like items from `Lowe's List`, `Ah ha!`, `Work`. |
| `Groceries` | Shared household shopping | **Yes** | Replaces old `Groceries`. |
| `Polly` | AI/agent intake and action queue | No | Replaces old `Polly`. |
| `Work` | Professional tasks and projects | No | Replaces old `Work`. |
| `Capture` | Fleeting ideas before triage | No | New inbox for `Ah ha!`-style thoughts. |

### Recommended new list count: 9

This mirrors the current number of lists but gives each one a clearer role.

---

## Manual Procedure to Create the New Lists

This takes about 5 minutes on iPhone, iPad, or Mac.

### On iPhone/iPad

1. Open the **Reminders** app.
2. At the bottom of the lists sidebar, tap **Add List**.
3. Name the list exactly (e.g., `House`).
4. Pick a color/icon if desired.
5. Tap **Done**.
6. Repeat for each new list in the table above.

### On Mac

1. Open the **Reminders** app.
2. In the sidebar, click the **+** next to **My Lists** (or right-click and choose **New List**).
3. Name the list exactly.
4. Press **Return**.
5. Repeat for each new list.

### Share the shared lists

After creating the lists, share the ones marked **Yes**:

1. Tap or click the list name.
2. Tap the **Share** button (person icon with a +).
3. Choose **Messages** or **Mail** and send to Brett's wife.
4. Wait for her to accept. The list icon will show a small person badge when shared.

**Shared lists:** `House`, `Family`, `Groceries`.

---

## What to Do with the Old Lists

**Leave them alone.** Do not rename, merge, or delete them now.

- They remain visible in Reminders as a live archive.
- You can still check off items, add to them, or move items out of them during the transition.
- Nothing is lost if the new lists don't work out.
- After several weeks of successful use, Brett can review them and delete any that are truly empty or obsolete.

---

## Recommended Recurring Reminders to Add After Lists Exist

Add these only after the new lists are created and shared. Use the **"Bulk Add Recurring Reminders"** Shortcut below, or add them manually.

### `House` (shared)

| Reminder | Recurrence |
|---|---|
| Take out trash | Weekly on Thursday |
| Water plants | Weekly on Wednesday |
| Weekly house clean | Weekly on Saturday at 9:00 AM |
| Replace HVAC filter | Monthly on the 1st |

### `Family` (shared)

| Reminder | Recurrence |
|---|---|
| Family sync / weekly plan | Weekly on Sunday evening |
| Check kids' school bags | Weekly on Sunday |

### `Groceries` (shared)

| Reminder | Recurrence |
|---|---|
| Meal-planning time | Weekly on Sunday at 4:00 PM |
| Grocery run | Weekly on Monday at 5:30 PM |

### `To Do` (personal)

| Reminder | Recurrence |
|---|---|
| Review daily plan | Daily at 7:30 AM |
| Process Capture inbox | Weekly on Friday at 4:00 PM |

### `Projects` (personal)

| Reminder | Recurrence |
|---|---|
| Weekly project review | Weekly on Sunday at 10:00 AM |

---

## Reminder Review Guidance

When copying or re-creating active reminders from old lists into new lists, use these rules:

| If the reminder is... | Move/create it in |
|---|---|
| A quick personal task | `To Do` |
| A recurring home chore | `House` |
| A long-term goal or dream | `Aspirations` |
| A shared family responsibility | `Family` |
| Food or household supplies | `Groceries` |
| An active personal/home project | `Projects` |
| Something for the AI/agent to handle | `Polly` |
| Work or professional | `Work` |
| A fleeting idea or insight | `Capture` |

Do **not** bulk-move everything. Only copy the items that are still relevant and active. Old, completed, or stale reminders can stay in the old lists.

---

## Step-by-Step Migration Procedure

Brett approves each phase before proceeding.

### Phase 1: Create new lists
1. Open Reminders on Mac or iPhone/iPad.
2. Create the 9 new lists listed above, one by one.
3. Verify all new lists appear and are named exactly.

### Phase 2: Share the shared lists
4. Share `House`, `Family`, and `Groceries` with Brett's wife.
5. Confirm she accepted the invitations.
6. Test by adding one item to a shared list and verifying it appears on her device.

### Phase 3: Copy active reminders (manual)
7. Open each old list.
8. Identify active reminders that belong in a new list.
9. Copy or re-create them in the appropriate new list.
10. Leave stale or completed reminders in the old lists.

### Phase 4: Add recurring reminders (automation)
11. Use the **"Bulk Add Recurring Reminders"** Shortcut below to populate the new lists with recurring reminders.
12. Verify recurrence and due dates are correct.

### Phase 5: Use the new system
13. Use only the new lists for new reminders for the next 2–4 weeks.
14. Keep old lists visible but do not add to them unless necessary.

### Phase 6: Optional cleanup (after confirmed success)
15. After several weeks, review the old lists.
16. If an old list is empty and its role is fully covered by a new list, delete it.
17. If anything valuable remains in an old list, move it to the correct new list first.

---

## Recovery Note

Because the old lists are left untouched, recovery is simple:

- If a new list is wrong, delete it and re-create it.
- If a reminder is lost from a new list, the original is still in the old list.
- If sharing breaks, the old shared lists (`Family`, `Groceries`, `House Work`) remain intact while the issue is fixed.
- No scripted backup is required for safety, though exporting a backup periodically is still good practice.

---

## "Bulk Add Recurring Reminders" Shortcut

**⚠️ Use only after Phase 2 (new lists exist and shared lists are confirmed working).**

Input format (one reminder per line):

```
Weekly house clean | Weekly on Saturday 9am
Take out trash | Weekly on Thursday 7pm
Water plants | Weekly on Wednesday 7pm
```

### Shortcut steps

1. **Receive** `Text` (from Clipboard, Share Sheet, or Quick Look).
2. **Split Text** by `New Lines`.
3. **Repeat with Each** line:
   - **Split Text** by `|` (limit 2).
   - Set variable `Title` to first item (trimmed).
   - Set variable `Schedule` to second item (trimmed), or default to `Weekly`.
   - **Add Reminder**
     - List: choose the target new list (e.g., `House`).
     - Title: `Title`.
     - Due Date: today or next desired occurrence.
     - Repeat: choose from the native repeat options (Daily / Weekly / Monthly / Yearly / Custom).
4. **Show Notification** — "X recurring reminders added to [List]."

Build the Shortcut once, then duplicate/parameterize for each list.

---

## Automation Reference

### Create empty lists via JXA

If Brett later wants to script list creation, use this snippet. **Not needed for the manual procedure above.**

```javascript
var app = Application("Reminders");
var desired = ["To Do", "House", "Aspirations", "Family", "Projects", "Groceries", "Polly", "Work", "Capture"];
var existing = app.lists.name();

desired.forEach(function(name) {
    if (existing.indexOf(name) === -1) {
        app.lists.push(app.List({ name: name }));
    }
});
```

### Create empty lists via AppleScript

```applescript
set listNames to {"To Do", "House", "Aspirations", "Family", "Projects", "Groceries", "Polly", "Work", "Capture"}

tell application "Reminders"
    set existingNames to name of every list
    repeat with listName in listNames
        if listName is not in existingNames then
            make new list with properties {name:listName}
        end if
    end repeat
end tell
```

### Add a single reminder via AppleScript

```applescript
tell application "Reminders"
    set targetList to list "House"
    tell targetList
        make new reminder with properties {name:"Test reminder", body:"Created by script", due date:(current date) + (1 * days)}
    end tell
end tell
```

### Add a single reminder via JXA

```javascript
var app = Application("Reminders");
var list = app.lists.byName("House");
var reminder = app.Reminder({
    name: "Test reminder",
    body: "Created by script",
    dueDate: new Date(Date.now() + 24 * 60 * 60 * 1000)
});
list.reminders.push(reminder);
```

---

## Decisions to Confirm with Brett

1. Are the 9 new list names acceptable? (especially `Projects` and `Capture`)
2. Should `House` be shared with Brett's wife? (Plan says yes.)
3. Are the suggested recurring reminders accurate?
4. How long should old lists remain untouched before review? (Default: 2–4 weeks.)

---

## State Update

Tracked in `.context/STATE.md`:
- Option A completed.
- Creative Work restored.
- Reminders migration plan revised to parallel-list approach.
- Awaiting Brett approval to create new lists.

---

*Prepared by ops-coordinator subagent. No commands or scripts executed.*
