# Organize Everything — Organizational Paradigm

## Version: 2.2
## Status: Draft for Review — Ready for Implementation

**Changelog v2.1 → v2.2:** Replaced success metrics with practice-level signals; fixed 4pm pull to evening freezer pull; clarified Supernote as analog focus tool with no auto-sync; added Email as a routine channel; confirmed no Kids calendar.

---

## What This Is

A life-routine operating system for Brett Gershon: a scattered brain who starts many things and finishes few. This document specifies the concepts, the tools, the list names, the calendar names, the recurring reminders, and the review rhythms that keep a household running without constant nagging.

It builds on v1.0 but adds what was missing: explicit anti-abandonment mechanics, kids' chores, shared family accountability, meal/cooking routines, maintenance that actually happens, and the Apollosign calendar as a household anchor.

---

## Core Principles

1. **One Source of Truth Per Domain** — Each tool has one clear job. No two tools hold the same information.
2. **Finish Is the Goal, Not Perfection** — The system is designed so completion is visible, satisfying, and easier than starting something new.
3. **Review Rhythms Beat Perfection** — A 10-minute weekly review prevents drift better than a perfect system that never gets touched.
4. **Automate the Mundane** — If it happens regularly, OpenClaw/Polly handles it or it lives in a recurring reminder.
5. **Analog as Intention** — Supernote and paper are for thinking first, not storing forever.
6. **Family Tools Must Be Zero-Friction** — Shared tools must work for Brett's wife and kids with no explanation. If they have to learn a new system, it fails.
7. **Visible Progress Keeps Momentum** — Streaks, checkmarks, completed lists, and public household displays are psychological fuel.
8. **Closed Loops, Not Open Lists** — Every task has an owner, a deadline, a verification step, and a done state. No orphaned to-dos.
9. **Maintenance Over Catchup** — Small recurring actions prevent big emergency cleanups.
10. **Self-Healing Systems** — OpenClaw keeps its own workspace, reminders, and vault clean without manual intervention.

---

## Tool Roles (What Each Tool Is For)

### iPhone — Intentional Interface
**Role:** Quick capture, communication, and context-aware access to today's work.
**Not for:** Deep work, long-form reading, idle browsing.

**Design:**
- **Dock (5 items):**
  1. Messages
  2. Phone
  3. OpenClaw Dashboard
  4. Obsidian
  5. Apple Reminders
- **Screen 1 — Daily:** Calendar widget, Reminders widget, 4-6 essential apps
- **Screen 2 — Tools:** Utilities, reference, secondary tools
- **App Library — Everything else:** No third+ screen
- **Focus Modes:** Sleep, Work, Personal, Deep Work — triggered by time/location

**Rule:** If you open the phone without intent, the first thing you see is your day, not distractions.

---

### Mac Studio / OpenClaw — Deep Work & Automation Hub
**Role:** Knowledge work, automation, long-term memory, household system orchestration.
**Not for:** Quick capture (phone/Supernote), ephemeral tasks (Reminders).

**Design:**
- **Workspace Structure:**
  ```
  ~/.openclaw/workspace/
  ├── active/              # Current projects only
  ├── archive/             # Completed projects (auto-moved after 30d stale)
  ├── memory/              # Daily logs, session notes
  ├── projects/            # Project state files
  └── agents/              # Agent workspaces (agents manage their own)
  ```
- **Hygiene Rules (Self-Enforcing):**
  - `active/` files untouched >30 days → `archive/`
  - `archive/` files untouched >90 days → compressed and stored to NAS
  - Daily: cron validates active project states, flags stale
  - Weekly: lint checks orphaned files, broken links, unused agents
  - Monthly: full audit of agent workspaces

**Rule:** The workspace cleans itself. You never manually delete anything.

---

### Apple Watch — Proactive Life Assistant
**Role:** Context-aware nudges, health tracking, quick capture.
**Not for:** Deep reading, complex tasks, browsing.

**Design:**
- **Complications:** Calendar (next event), Activity (rings), Weather, Reminders
- **Habits:**
  - Morning: Stand reminder + "Plan your day" tap
  - During work: Focus mode sync, Pomodoro vibration
  - Evening: "Close your rings" + "Log your day" prompt
- **Automation:** Auto-detect workouts, sleep tracking, hydration reminders

**Rule:** The Watch tells you what to do next, not just what happened.

---

### Supernote — Analog Focus Tool
**Role:** Analog focus tool for thinking, reflection, and first capture before Brett chooses whether to transcribe anything into the digital system.
**Not for:** Permanent storage, shared coordination, auto-sync into Notes, Reminders, or the vault.

**Design:**
- **Morning Ritual (5-10 min):**
  1. Open daily planner template
  2. Write 3 priorities for the day
  3. Check calendar (synced view)
  4. Note pre-digital thoughts
- **Evening Ritual (5 min):**
  1. What happened today?
  2. What needs to go to OpenClaw? (Brett initiates the transfer by hand if needed.)
  3. What needs to go to vault? (Brett initiates the transfer by hand if needed.)
  4. Tomorrow's prep
- **Sync Strategy:** Nothing auto-syncs. If something needs to enter the digital system, Brett initiates it by hand (conversation, note, or Reminders entry).
- **Templates:** Daily planner, weekly review, project notes, reading notes

**Rule:** Supernote is where thinking happens before it becomes digital. It is not itself a digital capture surface.

---

### Apple Calendar — Unified Time Authority
**Role:** Single source of truth for where time goes.
**Not for:** Task lists (Reminders), notes (Notes/vault).

**Calendar Structure:**
- **UMich Work** (active sync — read-only, flows into unified view)
- **Personal** (iCloud — Brett's private scheduling)
- **Family** (shared with wife — appointments, trips, kid events)
- **Deep Work** (blocks Brett defends — mornings primarily)
- **Maintenance** (recurring life stuff — auto-populated by OpenClaw)

**Time Blocking:**
- **Morning:** Planning + deep work (protected)
- **Midday:** Meetings + shallow work
- **Afternoon:** Creative projects
- **Evening:** Family + maintenance + project energy (secondary productive window)

**Rule:** Every hour has an intent. Empty time is intentional rest.

---

### Apple Reminders — Action Layer
**Role:** Immediate tasks, shared coordination, recurring maintenance, kids' chore verification.
**Not for:** Project planning (OpenClaw), reference material (Notes/vault).

**List Structure:**
- **Inbox** (uncategorized quick capture — reviewed daily)
- **Today** (Siri: "Remind me today to...")
- **Family — Grocery** (shared with wife)
- **Family — Chores** (shared with wife — trash, recycling, house projects)
- **Family — Kids Chores** (shared with wife — verification and parent tasks)
- **Maintenance** (auto-populated by OpenClaw — furnace filter, car oil, etc.)
- **Projects** (active OpenClaw projects)
- **Someday** (not now, but don't forget)

**Rule:** A reminder without a review rhythm becomes noise.

---

### PocketGuard — Family Financial Control Center
**Role:** Real-time spending tracker, budget guardrails, bill reminders, and shared financial awareness.
**Not for:** Long-term reference documents (Apple Notes), shared task coordination (Apple Reminders), deep financial analysis or investment tracking.

**Why PocketGuard:** Brett already has a lifetime subscription. Use it as the primary finance tool rather than building a parallel system.

**What PocketGuard Owns:**
- **Account aggregation** — checking, savings, credit cards, loans (linked accounts)
- **Monthly budget categories** — groceries, dining out, kids, household, discretionary, etc.
- **Recurring bills and subscriptions** — tracked with due dates and projected impact on "safe-to-spend"
- **Savings goals** — emergency fund, vacation, home project, kid activities
- **Daily / weekly spending alerts** — notifications when categories run hot
- **Safe-to-spend number** — the one number Brett checks before discretionary purchases

**PocketGuard's Limits:**
- Not great for family collaboration or shared decision-making (wife can't easily see or act in it)
- Not a document store (insurance policies, tax docs, account numbers)
- Not ideal for irregular large decisions (car purchase, home renovation budget)
- No project-level planning beyond goals

**How the Family Uses It:**
- **Brett's domain:** Daily check, category setup, account linking, alerts, budget tuning
- **Shared awareness:** Key dates and decisions flow OUT of PocketGuard into Apple tools Brett's wife already uses
  - Bill due dates → Apple Calendar (Family calendar)
  - Shared financial tasks → Apple Reminders ("Family — Chores" or a dedicated "Family — Finance" list)
  - Reference info → Apple Notes ("Family Reference / Finances")

**Category Setup Recommendation:**
Start simple. Too many categories kills the system.

| Category | Type | Notes |
|----------|------|-------|
| Fixed Bills | Non-discretionary | Mortgage/rent, utilities, insurance, subscriptions |
| Groceries | Shared necessity | Tied to meal plan; reviewed weekly |
| Household | Shared necessity | Cleaning, maintenance, small repairs |
| Kids | Shared necessity | Activities, clothes, school, allowance |
| Dining Out | Shared/discretionary | Date nights, family meals out |
| Personal — Brett | Individual discretionary | His spending money |
| Personal — Wife | Individual discretionary | Her spending money |
| Savings Goals | Protected | Emergency fund, vacation, home projects |
| Buffer/Misc | Catch-all | Unexpected necessities |

**Bill Tracking Rhythm:**
- Monthly setup check (first weekend): confirm all recurring bills are in PocketGuard and matched to Calendar
- Weekly (Sunday review): glance at safe-to-spend and category burn rates
- Daily: Brett checks safe-to-spend before non-essential spending; takes <30 seconds

**Savings Goals in PocketGuard:**
- Emergency fund (target: 3-6 months expenses)
- Vacation / travel
- Home improvement / projects
- Kids' activities / school expenses
- New project fund (Brett's project starter tax — money for new hobbies)

**Rule:** PocketGuard is the financial dashboard. Apple tools handle the family coordination layer. Brett is the operator; the family sees what matters through shared Calendar, Reminders, and Notes.

---

### Email (iCloud / himalaya) — Action Channel and Capture Surface
**Role:** Triage action and reference from incoming email.
**Not for:** Long-term task storage, reference archive, project planning.

**Design:**
- Items that require action become Apple Reminders.
- Reference content becomes Apple Notes.
- Decisions or knowledge become vault entries.
- The routine is triage, route, clear — not inbox zero.

**Rule:** Email is a channel, not a practice. It routes into other practices. No email lives in the inbox as a to-do.

---

### Apple Notes — Shared Family Reference Only
**Role:** Quick shared reference that the whole family can read and update.
**Not for:** Long-term storage, project planning, task management.

**Folder Structure:**
- **Family Reference**
  - WiFi passwords
  - Emergency contacts
  - Medical info
  - Takeout / delivery favorites
  - Kid schedules and school info
- **Quick Capture Inbox** (temporary only — reviewed weekly)

**Rule:** Notes is for things the family needs to find fast, not for deep work.

---

### Vault / Wiki — Long-Term Memory
**Role:** Permanent knowledge, project archives, searchable reference.
**Not for:** Active tasks (Reminders/OpenClaw), ephemeral capture (Notes).

**Design:**
- **Anti-Drift Systems:**
  - Daily: Auto-index new/changed notes
  - Weekly: Lint job checks broken links, orphaned pages, stale projects
  - Monthly: Staleness report — projects untouched >60 days flagged
  - Quarterly: Archive completed projects to `10-Archive/` with `bloomed` date
- **Active Project Bridge:**
  - Each active project has a vault note + OpenClaw project state file
  - On completion: state file → archive, vault note → `10-Archive/`

**Rule:** The vault is alive. It tells you what's stale before you forget.

---

### Apollosign Calendar — Household Display Layer
**Role:** Family-visible schedule, daily rhythm anchor, kids' chore board.
**Not for:** Private tasks, deep work planning, long-term storage.

**Current State:** Apollosign displays the family calendar and runs a companion app for kids' chores.

**Design:**
- **Displays:**
  - Today + next 3 days from Apple Calendar (Family + Maintenance + kid events)
  - Current kids' chore status (via future web app or interim solution)
  - Weekly house-care theme
  - Trash/recycling day indicator
- **Future Vision:** Custom web app hosted on Apollosign that pulls from Apple Calendar + Reminders, shows chore status, sends notifications, and integrates with Brett and his wife's existing tools.

**Rule:** If it's on the wall, the whole family sees it and acts on it.

---

## Routines Architecture

### Daily Routines

#### Morning Launch (M-Th, 6:00–7:45)
**Goal:** Leave the house fed, practiced, packed, and oriented.
**Trigger:** 6:00 alarm.
**Duration:** 1 hour 45 minutes.

| Time | Action | Detail |
|------|--------|--------|
| 6:00 | Wake, make coffee | Coffee machine is prepped the night before during Evening Shutdown |
| 6:05 | Kenpo practice | Forms, sets, or technique study per current weekly technique number. 55 minutes. See Practice 5: Physical Health / Kenpo. |
| 7:00 | Dress and hygiene | Clothes laid out the night before. Shower happened in Evening Shutdown. |
| 7:20 | Pack lunch | From the five drawers in the fridge. Container, sauce separate, ice pack. If Evening Shutdown already packed it, skip. |
| 7:35 | Brief check | Apple Watch: today's Family calendar events, overdue Reminders. 60 seconds. |
| 7:45 | Depart for work | |

**At work (once seated):**
- Open Supernote, set 3 day priorities. This is the analog focus moment — not digital triage.

**Integration:**
- Relies on Practice 1 (food prep drawers stocked) for lunch packing.
- Relies on Evening Shutdown (clothes laid out, coffee prepped, shower done) for 6:00 start.
- Kenpo practice time is protected — if lunch is pre-packed from Evening Shutdown, the 7:20 slot is free for a longer Kenpo session or a buffer.

**Rule:** Tomorrow's first decision is already made. Morning is execution, not planning.

#### Morning Launch (Fri–Sun, flexible)
**Trigger:** Natural wake.
**Duration:** Variable.

No alarm. No departure deadline. Sequence:
1. Coffee.
2. Kenpo practice (optional, follow body).
3. Check Supernote for priorities if working.
4. Lunch from drawers if working from home; otherwise no packing needed.

#### Evening Shutdown (daily, post-dinner)
**Goal:** Reset the household for tomorrow with a low-energy ritual.
**Trigger:** Post-dinner, before relaxation.
**Duration:** 20–30 minutes.

| Step | Action | Detail |
|------|--------|--------|
| 1 | Shower | Move shower to evening so mornings are for practice and departure. |
| 2 | Pack tomorrow's lunch (M–Th) | From the five drawers. Container, sauce separate, ice pack in freezer. This is the anti-scramble move. |
| 3 | Lay out tomorrow's clothes | Including shoes and coat if leaving. |
| 4 | Prep coffee machine | Grinder loaded, water filled, ready to press start at 6:00. |
| 5 | 5-minute kitchen reset | Clear table, load dishwasher, wipe counters, return prep containers. |
| 6 | Evening freezer pull | If a dinner component is in the freezer for tomorrow, move it to the fridge now. |
| 7 | Supernote reflection | One line: what worked today, what needs attention tomorrow. Analog focus — no digital sync. |
| 8 | Kids' chore verification | Check Family — Kids Chores. Confirm completed items with kids. Note anything for tomorrow. |
| 9 | Phone on charger | Outside the bedroom. |

**Rule:** Everything that could cause morning friction is handled now. Tomorrow starts at 6:00 with coffee and Kenpo — not with decisions.

##### Email Triage

**Goal:** Keep email from becoming cognitive drag.

**Trigger:** Inbox >20 unread.

**Duration:** 10 minutes.

**Steps:**
1. Reply to anything that takes <2 minutes.
2. Forward action items to Apple Reminders (or retype as a task).
3. Archive reference content to Apple Notes if it belongs there.
4. Delete everything else.
5. Goal is triage, not inbox zero. If the inbox is under 20, you're done.

**Rule:** Email is a channel, not a practice. It routes into other practices. No email lives in the inbox as a to-do.

---

### Weekly Routines

#### Weekly Review (30 min, Sunday evening or Monday morning)
**Goal:** Reset for the week and prevent drift.

1. **OpenClaw:** Review active projects, archive stale, flag blockers
2. **Reminders:** Clean Inbox, review Someday, check Maintenance
3. **Notes:** Process Quick Capture Inbox, archive/delete old notes
4. **Calendar:** Review upcoming week, protect deep work blocks
5. **Supernote:** Weekly review template (analog only; if anything moves to the vault or a reminder, Brett transcribes it by hand) (analog only; if anything moves to the vault or a reminder, Brett transcribes it by hand)
6. **Vault:** Review lint output, address flags
7. **Family:** Confirm shared calendar events, grocery needs, chore assignments

#### Weekly House-Care Rhythm
**Goal:** Spread household work across the week so nothing piles up.

| Day | Focus | Typical Tasks | Owner |
|-----|-------|---------------|-------|
| Monday | Kitchen + Trash | Empty weekend fridge, wipe counters, trash out | Brett / shared |
| Tuesday | Floors | Vacuum main living areas | Shared / kids |
| Wednesday | Bathrooms | Quick wipe, restock toilet paper | Shared |
| Thursday | Laundry Catchup | Fold/put away any backlog | Brett / wife |
| Friday | Entry + Mail | Sort mail, tidy mudroom/entry | Shared |
| Saturday | Projects / Yard | House projects, outdoor tasks | Brett |
| Sunday | Rest + Prep | Meal plan, grocery list, weekly review | Wife / Brett |

**How it's enforced:**
- Each day's focus is a recurring all-day event in Apple Calendar named "House Care — [Focus]"
- The Apollosign displays today's house-care focus
- Specific tasks live in Family — Chores or Family — Kids Chores

---

### Monthly / Seasonal Routines

#### Monthly Maintenance (first Saturday, ~1 hour)
**Goal:** Prevent emergencies by doing small maintenance on schedule.

**Recurring Reminders in Maintenance list:**
- Replace HVAC filter — 1st of every month
- Check smoke/CO detectors — 1st Saturday of month
- Clean dishwasher filter — 1st of month
- Vacuum dryer lint trap and duct — 1st of month
- Check car tire pressure and washer fluid — 1st Saturday
- Review subscriptions / recurring charges — 1st of month
- Water houseplants — 1st and 15th
- Clean coffee maker / descale — 1st of month

#### Seasonal Maintenance (quarterly, ~2-3 hours)
**Goal:** Seasonal tasks that don't fit in monthly rhythm.

| Season | Tasks |
|--------|-------|
| Spring | Gutter check, window screens, lawn equipment prep, deep clean pantry |
| Summer | Deck/patio check, exterior paint touchups, garage organization pass |
| Fall | Furnace filter stockpile, weatherstripping, winterize hoses, deep clean closets |
| Winter | Check emergency kit, humidifier maintenance, indoor project catchup |

**Enforcement:**
- Each seasonal block is a calendar event at the start of the season
- Tasks are pre-populated in the Maintenance list with seasonal recurrence
- Apollosign shows the current seasonal focus for the month

---

### Cooking / Meal Planning Routine

**Goal:** Reduce daily decision fatigue and keep the household fed without last-minute scrambling.

#### Tools
- **Apple Notes — Family Reference / Meal Ideas** — master list of meals the family likes, with links to recipes
- **Apple Reminders — Family — Grocery** — shared grocery list
- **Apple Calendar — Family** — meal plan for the week as lightweight all-day events or notes
- **Apollosign** — displays tonight's planned meal

#### Weekly Rhythm (Sunday, 20 min)
1. Review calendar for the week — note busy nights
2. Choose 4-5 dinners from the master meal list
3. Add needed groceries to Family — Grocery
4. Write meal plan on Apollosign or in a shared note
5. Assign a cook for each night (Brett, wife, or kid helper)

#### Daily Rhythm
- **Morning:** Check tonight's meal plan
- **Afternoon (3pm):** Reminder to start prep if needed
- **Evening:** Cook, clean as you go

**Rule:** The meal plan lives in one shared note. The grocery list is always shared. The Apollosign shows what's for dinner so nobody has to ask.

### Food Prep Rhythms

**Goal:** Make daily cooking mostly assembly, not improvisation from scratch. Build a rotating stock of reliable components so the household can eat well with low activation energy.

**Core principle:** One person owns the prep cadence. Prep happens at fixed times; the rest of the week, the family eats from the prep stash. The system is the structure; willpower is only required during the small number of prep windows.

#### Why This Matters

Daily decision fatigue about dinner is a major household friction point. The existing weekly meal-planning routine (Sunday plan, shared grocery list, Apollosign display) solves the *planning* problem but still leaves a daily *execution* problem. Food prep rhythms solve the execution problem by front-loading the slow, messy work.

#### The Base Rhythm Table

| Prep | Cadence | Equipment | Storage | Fridge Life | Freezer Life |
|---|---|---|---|---|---|
| Brown/white rice | Every 2–3 days | Rice cooker | Airtight container | 4 days | 3 months |
| Pasta / whole-grain noodles | As needed, 2x/week | Stock pot | Airtight container | 4 days | Not ideal |
| Dried beans (black, pinto, chickpeas) | Weekly (Sunday) | Instant Pot | Airtight + bean broth | 5 days | 3 months |
| Lentils | 2x/week | Saucepan / Instant Pot | Airtight container | 5 days | 3 months |
| Stock (chicken or vegetable) | Every 2 weeks | Stock pot / Instant Pot | Freezer containers or ice-cube trays | — | 3 months |
| Roasted mixed vegetables | 2x/week | Sheet pan + oven | Airtight container | 4 days | Not recommended |
| Steamed/washed greens | 2x/week | Sheet pan / steamer | Airtight with paper towel | 3 days | Not recommended |
| Chopped onions / mirepoix | Weekly | Knife + container | Airtight | 5 days | 3 months (raw) |
| Sliced peppers, carrots, celery | 2x/week | Knife + container | Airtight | 4 days | Not ideal |
| Hard-cooked eggs | Weekly | Saucepan / Instant Pot | Original carton or bowl | 7 days | Not recommended |
| Cooked chicken thighs / breast | Weekly + as needed | Oven / Instant Pot | Airtight container | 4 days | 3 months |
| Cooked ground meat (beef, turkey, pork) | Weekly | Skillet | Airtight container | 4 days | 3 months |
| Marinated tofu / tempeh | Weekly | Baking dish | Airtight container | 5 days | Not recommended |
| Tomato sauce / marinara | Bi-weekly | Saucepan | Airtight container | 5 days | 3 months |
| Simple vinaigrette | Weekly | Jar | Refrigerator | 7 days | Not recommended |
| Romesco / tahini / peanut sauce | Weekly | Blender / food processor | Airtight container | 5 days | 3 months |
| Spice blend / seasoned salt | Monthly | Small jar | Pantry | — | 6 months |

**Rotation rule:** Prep containers get a date label. Anything not used by its fridge-life date moves to the freezer (if freezable) or becomes a soup/egg scramble/compost. Nothing gets quietly pushed to the back of the fridge.

#### Component Drawers

Think of dinner as four drawers. The weekly prep routine restocks the drawers; dinner is choosing one item from each.

| Drawer | Examples | Notes |
|---|---|---|
| Grain | Rice, pasta, farro, quinoa, tortillas, bread | At least one cooked grain always available |
| Protein | Chicken, ground beef, beans, lentils, eggs, tofu, cheese | At least one meat and one plant option |
| Vegetable | Roasted veg, steamed greens, raw cut veg, salad base | One cooked + one raw option minimum |
| Sauce/Flavor | Vinaigrette, marinara, romesco, salsa, pesto, soy-ginger | Sauces turn the same components into different cuisines |

#### Equipment Ownership

| Equipment | Owned Rhythms | Notes |
|---|---|---|
| Rice cooker | Rice, occasionally quinoa | Set-and-forget; start a batch any evening |
| Instant Pot | Beans, lentils, stock, eggs, pulled chicken | Sunday workhorse; run multiple cycles |
| Sheet pan (oven) | Roasted vegetables, roasted chicken thighs | 2x/week; roast while doing something else |
| Slow cooker | Stock, pulled pork, beans | Overnight or all-day; good for weekends |
| Skillet | Ground meat, quick sautéed veg | 15-minute task; weeknight fallback |
| Blender / food processor | Sauces (romesco, pesto, tahini) | 10 minutes; Sunday or midweek |

#### Weekly Prep Calendar

| Day | Prep Tasks | Duration |
|---|---|---|
| **Sunday** | Plan meals; shop; cook beans; make stock; roast vegetables; prep vinaigrette and one bold sauce; buy bread. | 2–3 hours, spread through day |
| **Monday** | Cook rice/grain for next 2–3 days; chop onions and mirepoix. | 30 min |
| **Wednesday** | Refresh vegetables; refresh protein if needed; make second sauce. | 45 min |
| **Friday** | Check fridge inventory; plan uses for aging items; refresh grains/proteins for weekend. | 30 min |
| **Daily** | Pull components from fridge as needed; assemble dinner; clean as you go. | 15–30 min |

#### Combinatorial Meal Assembly

With the drawers stocked, a meal is not a recipe; it is a combination. This is the key to variety without decision fatigue.

**Assembly formula:** Grain + Protein + Vegetable + Sauce + Crunch/Cream

The sauce is the magic. The same rice, chicken, and broccoli become:

- **Teriyaki bowl** — rice + chicken + broccoli + soy-ginger glaze + sesame seeds
- **Mediterranean bowl** — rice + chicken + roasted veg + tahini + pickled onion
- **Mexican bowl** — rice + black beans + peppers + salsa + cheese
- **Italian plate** — pasta + chicken + broccoli + marinara + parmesan
- **Thai bowl** — rice + tofu + steamed greens + peanut sauce + crushed peanuts

**Kid-friendly guardrails:**
- Always keep one "plain" component available: plain rice, pasta, chicken, or raw vegetables.
- Serve sauces on the side when possible.
- One assembled option plus a build-your-own option covers both adults and kids.
- Keep tortillas and cheese on hand — leftovers become tacos or quesadillas.

#### Grocery Alignment

The Sunday planning routine expands slightly. Build the meal plan and grocery list around replenishing the component drawers, not around buying ingredients for five separate recipes.

1. Review fridge first — what components are already prepped?
2. Plan dinners as assemblies — choose 4–5 combinations from stocked drawers.
3. Add only what is missing to the shared grocery list.
4. Buy for prep, not just meals — beans, grains, vegetables, sauce ingredients.
5. Put prep on the calendar — Sunday prep block and midweek refresh.

Add these to a recurring template in Apple Reminders / Family — Grocery:
- Grain restock: rice, pasta, tortillas, bread
- Protein restock: chicken thighs, ground beef/turkey, tofu, eggs, dried beans
- Vegetable restock: onions, carrots, celery, peppers, broccoli, greens, potatoes
- Sauce restock: olive oil, vinegar, soy sauce, canned tomatoes, tahini, peanut butter, salsa, parmesan

#### Integration with Existing Routine

**Updated weekly routine:**
1. Review calendar — note busy nights and "assembly only" nights.
2. Check the component drawer inventory (quick visual fridge check).
3. Choose 4–5 dinner assemblies and the prep needed to support them.
4. Add groceries to Family — Grocery.
5. Add prep tasks to the calendar (Sunday block + Wednesday refresh).
6. Write dinner assemblies on Apollosign (e.g., "Burrito bowls — rice + beans + salsa").
7. Assign a cook for each night; prep-day cook is the heavy-lift day.

**Daily routine change:**
- Morning: Check tonight's assembly and confirm components are ready. If missing, flag a 15-minute catch-up after lunch.
- **Evening freezer pull:** If a dinner component is in the freezer, move it to the fridge during Evening Shutdown the night before. Do not rely on a same-day 4 p.m. pull — Brett is at the office M-Th and nobody may be home to do it.
- Evening: Assemble and heat.
- After dinner: note what component is running low for the next grocery run.

#### Storage and Freshness Rules

| Component | Storage Tip | Spoilage Signal |
|---|---|---|
| Rice | Cool quickly; airtight; don't leave warm >1 hour | Hard, dry, off smell |
| Beans | Keep in some cooking liquid | Mold, sour smell, slimy film |
| Cooked meat | Shallow container; refrigerate within 2 hours | Gray color, sour smell |
| Roasted vegetables | Dry before storing; paper towel in container | Sogginess, dark spots |
| Washed greens | Dry thoroughly; container with towel | Slimy leaves |
| Hard-cooked eggs | Unpeeled until use; original carton | Sulfur smell, chalky yolk |
| Sauces | Small jar; label date | Separation, mold, off smell |
| Stock | Freeze in 1-cup or 2-cup portions | Ice crystals OK; off smell bad |

**The Sunday reset:** every Sunday, before new prep begins, spend 10 minutes clearing old containers. Either use them, freeze them, or discard them.

#### Practical Startup Steps (This Week)

Do not try to implement the full table at once. Start with three components.

1. **Keep rice always cooked.** Whenever the rice cooker is empty, make another batch. Do not let a dinner happen without cooked rice in the fridge.
2. **Add one weekly bean cook.** Pick one bean (black or chickpeas). On Sunday, cook a pound in the Instant Pot. Use them in two dinners.
3. **Add one weekly roasted-vegetable session.** On Sunday or Monday, fill one sheet pan with vegetables and roast them.
4. **Add one sauce.** Make a jar of vinaigrette or salsa on Sunday and put it on the table.

Once those four rhythms are automatic (usually 2–3 weeks), add:
5. Weekly pre-cooked protein (chicken thighs or ground beef).
6. Bi-weekly stock.
7. Monthly spice blend / seasoned salt.

**First-week shopping list:**
- Rice (large bag)
- Dried black beans or chickpeas (1 lb)
- Mixed vegetables for roasting
- Olive oil, salt, vinegar or salsa ingredients
- One protein the family already likes

**Success metric:** By next Sunday, three dinners were mostly assembly from prepped components. If so, expand. If not, troubleshoot which rhythm failed (timing, storage, or family acceptance) before adding more.

---

## Finances

### Philosophy
Money is a source of friction in most households. The goal is not perfect budgeting — it's shared awareness, predictable bills, and guilt-free personal spending. Brett operates the system; his wife participates through the Apple tools she already uses.

### PocketGuard as the Primary Tool
PocketGuard is the dashboard. Everything financial flows through it first.

**Brett's weekly 5-minute money check:**
1. Open PocketGuard
2. Confirm safe-to-spend is reasonable
3. Check which categories are burning fast
4. Confirm no bills due this week were missed
5. Done

**Monthly money review (first weekend, 30 min):**
1. Review last month's spending by category
2. Adjust category limits if consistently off
3. Confirm all recurring bills still accurate
4. Review savings goals progress
5. Add any large upcoming expenses to Apple Calendar + Family Reminders
6. Note one financial decision to discuss with wife

### What Stays in Apple Tools

**Apple Calendar — Family:**
- Bill due dates (as all-day events with reminder 2 days before)
- Paycheck dates
- Large purchase / renewal decisions (insurance, car registration, tax deadlines)
- Monthly budget review block

**Apple Reminders — Family — Chores (or new Family — Finance list):**
- "Review credit card statement"
- "Renew car insurance — shop quotes"
- "Transfer money to savings goal"
- "Tax docs to accountant"
- "Discuss vacation budget with wife"

Use one shared list to keep it simple. If finances generate a lot of reminders, split to a dedicated "Family — Finance" list later.

**Apple Notes — Family Reference / Finances:**
- Account list (bank, credit cards, loans) with last-4 digits and phone numbers
- Insurance policy numbers + agent contact
- Tax preparer contact
- Recurring bill list (name, amount, due date, autopay status)
- Annual subscription list (renewal dates, costs)
- Net-worth snapshot template (updated quarterly)
- Shared financial goals (one-page summary)

**Rule:** PocketGuard has the live numbers. Notes has the static reference. Calendar has the deadlines. Reminders has the action items.

### Shared vs. Individual Money

| Area | Tool | Visibility |
|------|------|------------|
| Joint bills and necessities | PocketGuard + Calendar | Both see due dates; Brett manages categories |
| Groceries / household | PocketGuard category + shared Grocery list | Both spend; Brett monitors budget |
| Personal discretionary | PocketGuard sub-categories | Each person sees their own by default; total household visible to both |
| Savings goals | PocketGuard goals | Brett tracks; wife sees summary in Notes / monthly check-in |
| Large decisions | Calendar event + Notes one-pager | Both discuss before spending |

**Decision:** Brett and wife each get a personal discretionary category in PocketGuard. No questions asked on personal spending up to the budget. Joint spending above a threshold (e.g., $100) goes on the calendar for visibility.

### OpenClaw / Polly Role in Finances
- Morning Brief includes: any bills due this week, category overruns from PocketGuard, savings goal progress
- Monthly: generate a one-page spending summary from PocketGuard data (manually exported or via API if available)
- Quarterly: flag subscriptions that haven't been reviewed in a year
- Yearly: produce tax-prep checklist and archive financial docs to NAS

**Rule:** Brett is still the human who checks PocketGuard. OpenClaw handles reminders and summaries, not judgment.

---

## Kids' Chore System

### Philosophy
Kids' chores exist to build competence and shared responsibility, not to create a second job for parents. The system must be visible, age-appropriate, reward-linked, and low-nag.

### Current State
- Apollosign calendar and companion app manage kids' chores today
- Brett doesn't love it: likely rigid, hard to customize, poor notifications
- Transition plan below replaces the companion app function with Apple Reminders + Apollosign display, with a future custom web app as the end state

### Age Brackets

| Age | Chore Type | Examples | Tracking |
|-----|------------|----------|----------|
| 4-6 | Helper tasks | Put toys away, feed pet, set napkins, dirty clothes in hamper | Picture cards + parent checkoff |
| 7-10 | Daily responsibilities | Make bed, clear dishes, sort laundry, empty small trash, wipe table | Reminders list + evening verification |
| 11-13 | Household contributions | Load/unload dishwasher, vacuum a room, take out trash, help with laundry | Reminders list + self-check + parent spot-check |
| 14+ | Full family member | Cook simple meal, mow lawn, manage own zone, deeper cleaning | Reminders + calendar blocks |

### Tooling

**Primary: Apple Reminders — "Family — Kids Chores" list (shared with wife)**
- Each kid has a section or tag within the list
- Recurring daily reminders:
  - "[Kid name] — Make bed"
  - "[Kid name] — Clear dishes after dinner"
  - "[Kid name] — Take out trash (Tue/Fri)"
- Parent verification reminders:
  - "Verify kids' chores"
  - "Kids chore payout / allowance check"

**Display: Apollosign**
- Shows each kid's 3 daily chores with status
- Shows weekly progress bar or streak
- Future web app will pull from Reminders and Calendar

**Accountability Mechanism:**
1. **Morning:** Apollosign shows today's chores
2. **Daytime:** Kids complete chores and mark them done (or parent marks for younger kids)
3. **Evening (7:30pm):** Parent verification reminder
4. **Weekend:** Allowance / reward tied to verified completion, not just intent

### Reward Structure
- **Daily:** Immediate praise + visible checkmark/streak
- **Weekly:** Small privilege (screen time, choice of movie, dessert)
- **Monthly / Allowance:** Payout based on verified completion percentage (e.g., 80% = full allowance, 50-79% = half, below 50% = no payout)

**Rule:** Rewards follow verification. Nagging is replaced by a clear deadline and a known consequence.

### Transition from Apollosign Companion App

| Phase | Action | Timeline |
|-------|--------|----------|
| 1 | Audit current chores in Apollosign app; list them in Family — Kids Chores | Week 1 |
| 2 | Set up Apple Reminders recurring items for each kid; evening verification reminder | Week 1 |
| 3 | Apollosign displays a simple daily chore board (static image or calendar view) | Week 2 |
| 4 | Family meets to explain new system: same chores, new place, same rewards | Week 2 |
| 5 | Run for 2 weeks, adjust frequencies and assignments | Weeks 2-4 |
| 6 | Begin scoping custom web app on Apollosign | Month 2+ |

---

## Apollosign Integration

### Current Role
The Apollosign is a physical smart calendar/display. It currently shows the family calendar and runs a companion app for kids' chores.

### Desired Role in This System
The Apollosign becomes the household's shared context board:
- **Today + next 3 days** from Apple Calendar (Family, Maintenance, kid events)
- **Tonight's dinner**
- **Current house-care focus**
- **Kids' chore status**
- **Trash/recycling indicator**
- **Weekly theme or priority**

### Interim Implementation (Today)
- Sync Apple Calendar (Family, Maintenance) to Apollosign
- Use all-day events to communicate daily themes: "House Care — Floors", "Trash Night", "Meal: Tacos"
- Kids' chores displayed as a static daily board image or simple webpage updated weekly

### Future Vision: Custom Web App
- Hosted/pinned on Apollosign display
- Reads from:
  - Apple Calendar (Family + Maintenance)
  - Apple Reminders (Family — Grocery, Family — Chores, Family — Kids Chores)
- Sends notifications to Brett and his wife's devices via Apple Reminders or native notifications
- Shows:
  - Family calendar today + week
  - Kids' chore completion progress
  - Grocery list quick-add
  - House-care focus
  - Dinner plan
- Kid-friendly interface for marking chores done

**Rule:** The Apollosign is the single place where the family sees what's happening today.

---

### Practice 5: Physical Health / Kenpo

**Why:** Maintain the body so it supports everything else. Kenpo is the primary practice framework — it provides structure, progression, and a reason to move daily.

#### Rhythms

##### Daily Kenpo Practice (M-Th, 6:05–7:00)
**Goal:** Daily technique study and forms practice.
**Trigger:** 6:05, after coffee. Part of Morning Launch.
**Duration:** 55 minutes.

**Structure:**
- 10 min: Warm-up — hip mobility (see Exercises) + light stretching
- 25 min: Technique study — the current week's technique number across all belt levels up to 3rd Brown
- 20 min: Forms/sets practice — the form or set for Brett's current belt level

**Weekly technique method:** Brett studies one technique number per week, across all belt levels up to 3rd Brown. So on a "technique #18" week, he studies the 18th technique at Yellow, Orange, Purple, Blue, Green, and 3rd Brown. This builds layered understanding of how the same technique evolves across the curriculum.

##### Trigger-Based Movement (throughout day)
**Goal:** Break sedentary periods.
**Trigger:** Haven't moved in 2 hours (Apple Watch stand reminder, timer, or noticed stiffness).
**Duration:** 10 minutes.
**Steps:** Stand, pick one movement block (walk outside, stairs, stretch, a few kata moves), return to work.

**Rule:** The trigger is the schedule. No elaborate planning required.

#### Exercises

##### Forms Practice
**Goal:** Refine Kenpo technique through forms.
**Trigger:** Daily during Morning Launch Kenpo block.
**Duration:** 20 minutes (within the 55-min block).

**Current belt level:** Brett is working back to 3rd Brown. Practice the form for his current study level.

**Curriculum (forms and sets by belt level):**

| Belt | Forms & Sets |
|------|------------|
| Yellow | Blocking Set 1, Short Form 1 |
| Orange | Kicking Set, Long Form 1 |
| Purple | Coordination Set 1, Stance Set 1, Short Form 2 |
| Blue | Finger Set 1, Striking Set 1, Long Form 2 |
| Green | Coordination Set 2, Short Form 3 |
| 3rd Brown | Blocking Set 2, Stance Set 2, Long Form 3 |

**Steps:**
1. Pick the form for the current belt level.
2. Run it 3 times slowly, focusing on stance and hip position.
3. Run it 3 times at normal speed, focusing on flow.
4. Note one correction in Supernote.

##### Hip Mobility
**Goal:** Build the physical base for Kenpo and daily movement.
**Trigger:** Daily, as warm-up during Morning Launch Kenpo block.
**Duration:** 10 minutes.

**Steps:**
1. 90/90 hip switch: 1 minute per side.
2. Frog stretch: 2 minutes.
3. Couch stretch: 1 minute per side.
4. Hip CARs (controlled articular rotations): 5 each direction.

**Rule:** Done is better than comprehensive. A partial session counts.

#### Routines

(None — this practice is all rhythm and exercise. No maintenance routines.)

---

## Anti-Drift / Anti-Abandonment Mechanisms

Brett's pattern: starts projects, doesn't finish. The system must make completion more rewarding than starting.

### 1. Project Starter Tax
Before adding a new active project, Brett must either:
- Complete one existing active project, or
- Archive one with a clear reason

**Tool:** OpenClaw active projects list enforces this during project creation.

### 2. Done List, Not Just To-Do List
Every day, the Morning Brief includes "Yesterday's wins" — completed reminders, chores, project milestones. The brain needs to see progress.

### 3. Visibility Streaks
- Kids' chores show streaks on Apollosign
- Maintenance reminders show completion streak in OpenClaw logs
- Weekly review notes "longest unbroken habit"

### 4. Small-Finish Culture
Break every project into the smallest completable unit. A project isn't "build shelves" — it's "buy lumber", "cut shelves", "install first bracket". Each unit has a single owner and deadline.

### 5. Weekly Abandonment Review
In the weekly review, explicitly ask:
- What did I finish this week?
- What did I start and abandon?
- What active project is closest to done?
- What can I finish in the next 7 days?

### 6. Closed Loops for Chores
Every chore has:
- Owner
- Due time
- Verification step
- Consequence/reward tied to completion
No "just do it whenever."

### 7. The 48-Hour Rule
Any task added to Reminders Inbox must be triaged within 48 hours. After 48 hours, OpenClaw flags it. After 7 days, it auto-moves to Someday or is deleted.

### 8. Accountability Partners
- Brett and wife share Family — Chores and Family — Kids Chores
- Weekly 5-minute sync on shared tasks
- OpenClaw sends a Sunday evening summary to both

---

## Information Flow (How Work Moves Between Tools)

```
Capture → Process → Store → Archive

1. CAPTURE (Fast, any tool)
   ├── iPhone: Quick thought → Reminders Inbox or Notes Quick Capture
   ├── Supernote: Morning/evening reflection → handwritten
   ├── Apple Watch: Voice memo or quick reminder
   ├── Apollosign: Chore checkoff, dinner plan view
   └── OpenClaw: Direct agent input

2. PROCESS (Daily/Weekly review)
   ├── Reminders Inbox → Today / Project / Someday / delegated
   ├── Notes Quick Capture → Reference or Vault or Delete
   ├── Supernote pages → Brett decides by hand whether to transcribe → Notes → Vault or OpenClaw
   └── OpenClaw: Agent processes, auto-routes, auto-files

3. STORE (Permanent, searchable)
   ├── Vault: Knowledge, projects, archives
   ├── Calendar: Time blocks, events, recurring maintenance
   ├── Reminders: Active tasks with deadlines
   └── Notes: Shared family reference

4. ARCHIVE (Completed, stale, or reference)
   ├── OpenClaw workspace: active/ → archive/ → NAS compressed
   ├── Vault: 10-Archive/ with bloomed date
   └── Notes: Auto-delete or archive after 60 days
```

**Rule:** Every piece of information has a path. Nothing gets stuck.

---

## Review Rhythms (The Anti-Drift Engine)

### Daily (5-10 min total)
- **Morning:** OpenClaw Morning Brief — calendar, reminders, projects, kids' chores
- **Midday:** Apple Watch stand reminder + quick priority check
- **Evening:** Analog reflection on Supernote + Reminders cleanup + kids' chore verification

### Weekly (30 min, Sunday evening or Monday morning)
- OpenClaw: active project review, archive stale, flag blockers
- Reminders: clean Inbox, review Someday, check Maintenance
- Notes: process Quick Capture Inbox
- Calendar: review upcoming week, protect deep work blocks
- Family: confirm shared events, grocery needs, chore assignments
- Vault: review lint output

### Monthly (1 hour, first weekend)
- OpenClaw workspace full audit
- Vault staleness report
- Calendar recurring event review
- Tool health check — what's working, what's not
- Kids' chore system check — adjust assignments/rewards
- **PocketGuard monthly review** — spending by category, bill accuracy, savings progress, large upcoming expenses

### Quarterly (2 hours)
- Full system review
- Archive completed projects to vault + NAS
- Update this paradigm document
- Family check-in: shared tools still working?

---

## Self-Enforcing OpenClaw Rules

### Workspace Hygiene (Automated)
```
Rule 1: active/ files untouched >30 days → archive/
Rule 2: archive/ files untouched >90 days → compress → NAS
Rule 3: Daily cron validates active project states
Rule 4: Weekly lint checks orphaned files, broken links, unused agents
Rule 5: Monthly agent workspace audit
```

### Vault Hygiene (Automated)
```
Rule 6: Daily auto-index new/changed notes
Rule 7: Weekly lint checks broken links, orphaned pages
Rule 8: Monthly staleness report — projects untouched >60 days
Rule 9: Quarterly archive completed projects with bloomed date
```

### Reminders Hygiene (Automated)
```
Rule 10: Auto-add recurring maintenance items
Rule 11: Auto-archive completed reminders >7 days
Rule 12: Morning Brief includes overdue + today's reminders
Rule 13: Reminders Inbox items >48 hours old → flagged
Rule 14: Reminders Inbox items >7 days old → auto-move to Someday or delete
Rule 23: Auto-add recurring financial tasks (monthly review, subscription audit)
Rule 24: Auto-add bill due dates to Calendar and Reminders from PocketGuard export
```

### Calendar Hygiene (Automated)
```
Rule 15: Auto-block recurring maintenance events
Rule 16: Morning Brief includes calendar summary
Rule 17: Weekly review flags unprotected deep work time
Rule 18: House-care theme events auto-created weekly
```

### Kids' Chore Hygiene (Automated)
```
Rule 19: Daily reminder for each kid's recurring chores
Rule 20: Evening parent verification reminder
Rule 21: Weekly chore completion summary
Rule 22: Monthly allowance/payout calculation prompt
```

---

## Implementation Checklist

### Phase 1: Foundation (This Week)
- [ ] Update this PARADIGM.md to v2.2 in vault and projects folder
- [ ] Create Apple Reminders lists:
  - [ ] Inbox
  - [ ] Today
  - [ ] Family — Grocery (share with wife)
  - [ ] Family — Chores (share with wife)
  - [ ] Family — Kids Chores (share with wife)
  - [ ] Maintenance
  - [ ] Projects
  - [ ] Someday
- [ ] Create Apple Calendar calendars:
  - [ ] Personal
  - [ ] Family (share with wife)
  - [ ] Deep Work
  - [ ] Maintenance
- [ ] Add recurring maintenance reminders to Maintenance list (monthly + seasonal)
- [ ] Add house-care theme events to Maintenance calendar (Monday-Sunday)
- [ ] Reorganize iPhone dock and screens
- [ ] Create Apple Notes family reference folder with starter pages
  - [ ] WiFi / emergency contacts / medical
  - [ ] Finances: account list, insurance, subscriptions, bill list

### Phase 1b: PocketGuard Setup (This Week or Next)
- [ ] Link all accounts to PocketGuard
- [ ] Verify transactions categorize correctly for 1 week
- [ ] Set up categories: Fixed Bills, Groceries, Household, Kids, Dining Out, Personal — Brett, Personal — Wife, Savings Goals, Buffer/Misc
- [ ] Add recurring bills to PocketGuard
- [ ] Create savings goals: emergency fund, vacation, home projects, kid expenses, new project fund
- [ ] Export bill due dates to Apple Calendar (Family)
- [ ] Add shared finance reminders to Family — Chores (or create Family — Finance list)
- [ ] Create Apple Notes "Family Reference / Finances" page with account/insurance/subscription list

### Phase 2: Family Coordination (Week 2)
- [ ] Audit current Apollosign chore app — list all kid chores
- [ ] Migrate kid chores to Family — Kids Chores in Apple Reminders
- [ ] Set up evening parent verification reminder
- [ ] Create Apollosign daily display (interim: static image or calendar view)
- [ ] Family meeting to explain new system
- [ ] Set up shared grocery list ritual with wife
- [ ] Meal plan master list in Apple Notes
- [ ] Run first PocketGuard monthly review
- [ ] Identify one financial decision to discuss with wife

### Phase 3: Kids' Chore Accountability (Weeks 2-4)
- [ ] Run kid chore system for 2 weeks
- [ ] Adjust frequencies and assignments based on reality
- [ ] Define reward/allowance structure
- [ ] Add streak tracking to Apollosign display
- [ ] Weekly 5-minute parent sync on shared tasks

### Phase 4: Automation & Refinement (Month 2)
- [ ] OpenClaw Morning Brief includes kids' chore status
- [ ] OpenClaw auto-adds recurring maintenance reminders
- [ ] OpenClaw sends Sunday evening family summary
- [ ] Apollosign shows dinner plan + house-care focus
- [ ] Begin scoping custom web app for Apollosign

### Phase 5: Custom Apollosign App (Month 3+)
- [ ] Design web app interface
- [ ] Integrate Apple Calendar + Reminders read access
- [ ] Add notifications for Brett and wife
- [ ] Kid-friendly chore checkoff
- [ ] Deploy to Apollosign display

---

## Decisions Made / Pushed

**Decided:**
1. Apple Reminders is the action layer for all shared family tasks, including kids' chores.
2. Apple Calendar is the unified family time authority.
3. Apollosign is the household display layer, not the task authority.
4. Kids' chores transition from Apollosign companion app to Apple Reminders + Apollosign display.
5. Meal planning lives in Apple Notes master list + Apple Reminders grocery list.
6. Anti-abandonment mechanics are built into the system, not left as willpower exercises.
7. **PocketGuard is the family financial dashboard.** Apple Calendar, Reminders, and Notes handle the shared coordination layer. Brett operates; wife participates through tools she already uses.

**Pushed:**
1. Custom Apollosign web app — scoped for Month 3+, not immediate.
2. Supernote sync details — revisit after daily ritual is established.
3. Social/relationships outside nuclear family — separate design session.

---

## Practice Signals

Each practice has a signal that tells you whether the system is working. These are pass/fail, not metrics. You either are or you aren't.

| Practice | Signal |
|---|---|
| Feeding the Family | Lunch is packed M-Th without morning scrambling |
| Household Stewardship | Sunday review takes <30 min and nothing on it surprises you |
| Parenting / Kids' Development | Kids' chores verified daily without nagging |
| Financial Stewardship | No bill has ever been a surprise since the system started |
| Physical Health / Kenpo | You moved today without having to plan it |
| Knowledge / Creative Work | The vault has at least one new synthesis note per week |

---

## Offline Resilience

This system assumes internet connectivity. That's acceptable for normal life. But Brett should know what breaks and what doesn't, and have a minimal offline plan.

### What Breaks Without Internet
- **OpenClaw / Polly** — no agent access, no Morning Brief, no automation
- **PocketGuard** — live balances and transaction updates stop (cached data may be stale)
- **Apollosign** — cloud calendar sync stops; display may freeze or show stale info
- **Cross-device Apple sync** — Reminders, Calendar, Notes won't sync between devices until reconnected

### What Still Works Locally
- **Apple Reminders** — cached on device; today's list and recurring items visible
- **Apple Calendar** — cached events visible
- **Apple Notes** — cached notes readable and editable locally (syncs later)
- **Supernote** — fully offline by design
- **Phone/SMS** — basic communication still works

### Minimal Offline Plan
Brett should be able to access the following without internet:
1. **Today's schedule** — screenshot or print the Apple Calendar week view once a week
2. **Today's tasks** — Apple Reminders "Today" list is cached
3. **Critical reference** — Apple Notes "Family Reference" folder is cached; keep it small
4. **Critical contacts** — keep a paper copy of emergency contacts and key phone numbers
5. **Key passwords / account numbers** — already in Apple Notes; ensure Notes app has been opened recently so it's cached

**Enforcement:**
- Add a monthly reminder: "Verify offline access — open Notes/Reminders/Calendar in airplane mode for 30 seconds"
- Supernote weekly planner serves as the paper-of-last-resort for the current week
- Apollosign should have a fallback static image or message if sync fails for >24 hours

**Rule:** Don't build for apocalypse. Build for "the internet is down for a day and the household still runs."

---

## Open Questions for Future Conversation

1. **Custom Apollosign app tech stack:** Web-only, or native integration with Apple APIs?
2. **Physical spaces:** Beyond digital, what about home organization systems?
3. **Social/relationships:** Beyond family sharing, how do friendships/community fit?
4. **Wife's onboarding:** Does she need a simplified one-page summary of shared tools?
