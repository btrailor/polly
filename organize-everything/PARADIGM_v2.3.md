# Organize Everything — Organizational Paradigm

## Version: 2.3
## Status: Implementation Ready

**Changelog v2.2 → v2.3:** Restructured from a modular list into a formal Six-Practice Hierarchy. Unified signals, rhythms, and tool roles into the practices. Consolidated tool roles into a reference section. Updated versioning.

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

## The Six Practices

### 1. Feeding the Family
**Purpose:** Ensure the household is nourished with minimal daily friction and waste.
**Signal:** Lunch is packed M-Th without morning scrambling.
**Rhythms:**
- **Daily:** Morning launch packing; evening freezer pull.
- **Weekly:** Sunday 2-hour food prep block; grocery list audit.
**Exercises:** 
- Inventory "Five Drawers" check.
- Lunch rotation mapping (M-Th).
**Routines:**
- **Evening Shutdown:** Freezer pull for tomorrow's lunch.
- **Sunday Prep:** Batch cook and pack.
**Tools Used:** Apple Notes (Master List), Apple Reminders (Grocery List).
**Anti-Failure Rules:** No "what's for dinner" conversations after 5 PM; if it's not on the list by Sunday, it's not in the house.

### 2. Household Stewardship
**Purpose:** Maintain the physical and digital environment so it serves the family rather than demanding their attention.
**Signal:** Sunday review takes <30 min and nothing on it surprises you.
**Rhythms:**
- **Daily:** Evening kitchen reset; phone on charger.
- **Weekly:** Sunday System Review (10-30 mins).
- **Monthly:** Offline resilience check.
**Exercises:**
- Digital debris sweep (Downloads/Desktop).
- Physical zone reset.
**Routines:**
- **Evening Shutdown:** Kitchen reset; lay out clothes; prep coffee.
- **Sunday Review:** Clear Reminders; sync Calendar; update Supernote planner.
**Tools Used:** Apple Reminders, Apple Calendar, Apollosign, OpenClaw.
**Anti-Failure Rules:** Never let a "Weekly Review" be skipped two weeks in a row.

### 3. Parenting / Kids' Development
**Purpose:** Foster independence in children through clear expectations and consistent verification.
**Signal:** Kids' chores verified daily without nagging.
**Rhythms:**
- **Daily:** Evening chore checkoff.
- **Weekly:** Reward/Allowance audit.
**Exercises:**
- Chore list refinement (age-appropriate).
- Accountability hand-off.
**Routines:**
- **Evening Shutdown:** Kids' chore verification before screen time/bed.
**Tools Used:** Apple Reminders (Shared Lists), Apollosign (Display).
**Anti-Failure Rules:** No nagging; the list is the authority. If it's not checked, the reward doesn't happen.

### 4. Financial Stewardship
**Purpose:** Complete visibility and control over family assets, liabilities, and spending.
**Signal:** No bill has ever been a surprise since the system started.
**Rhythms:**
- **Daily:** (Passive) PocketGuard monitoring.
- **Weekly:** Transaction review and categorization.
- **Monthly:** Budget vs. Actual analysis.
**Exercises:**
- Expense leak detection.
- Savings goal tracking.
**Routines:**
- **Weekly Review:** PocketGuard reconciliation.
**Tools Used:** PocketGuard.
**Anti-Failure Rules:** All bills must be automated or scheduled in Apple Calendar.

### 5. Physical Health / Kenpo
**Purpose:** Maintain peak physical and mental readiness through disciplined martial arts and movement.
**Signal:** You moved today without having to plan it.
**Rhythms:**
- **Daily:** 55-min Kenpo practice during Morning Launch.
- **Weekly:** Technique study (one number across all belt levels).
- **Throughout Day:** Trigger-based mobility movements.
**Exercises:**
- Hip mobility sequence.
- Form/Set drills by belt level (Yellow $\to$ 3rd Brown).
**Routines:**
- **Morning Launch:** 6:05-7:00 AM Kenpo session.
**Tools Used:** Supernote (Training logs), Apple Reminders (Study cues).
**Anti-Failure Rules:** Movement is non-negotiable; if time is tight, do the "minimum viable" mobility set.

### 6. Knowledge / Creative Work
**Purpose:** Capture, synthesize, and retrieve information to support lifelong learning and professional growth.
**Signal:** The vault has at least one new synthesis note per week.
**Rhythms:**
- **Daily:** Capture to Supernote $\to$ Transfer to Vault.
- **Weekly:** Synthesis and linking session.
- **Quarterly:** Project archive/review.
**Exercises:**
- Zettelkasten linking.
- "Thinking Out Loud" drafting.
**Routines:**
- **Evening Shutdown:** Supernote reflection; transfer key insights to Obsidian.
- **Daily Work Start:** Set day priorities on Supernote.
**Tools Used:** Supernote, Obsidian (Polly Vault), OpenClaw.
**Anti-Failure Rules:** No "hoarding" notes; if it isn't linked or synthesized, it's just noise.

---

## Tool Roles

| Tool | Primary Role | Not For... |
|---|---|---|
| **iPhone** | Intentional Interface (Quick capture, communication, context-aware access) | Deep work, long-form reading, idle browsing |
| **Apple Reminders** | The Action Layer (All shared tasks, chores, recurring to-dos) | Long-term project planning, knowledge storage |
| **Apple Calendar** | The Unified Time Authority (Family events, deadlines, time-blocked work) | Task lists, granular to-dos |
| **Apple Notes** | The Reference Layer (Family master lists, cached critical info) | Active task management, complex knowledge graphs |
| **Supernote** | Analog Intention (Thinking first, daily planning, training logs) | Permanent storage, auto-syncing records |
| **Obsidian (Vault)** | The Knowledge Engine (Synthesis, lifelong learning, conceptual mapping) | Quick reminders, transient to-dos |
| **PocketGuard** | Financial Dashboard (Balance tracking, budgeting, bill monitoring) | Coordination, scheduling |
| **Apollosign** | The Household Display (Visual anchor for calendar and chores) | Task authority, data entry |
| **OpenClaw/Polly** | The System Administrator (Automation, briefing, vault maintenance) | Manual data entry for family members |

---

## Implementation Phases

### Phase 1: Core Infrastructure (Month 1)
- [ ] Setup Apple Reminders shared lists for Family/Kids.
- [ ] Configure Apple Calendar for unified family view.
- [ ] Establish Sunday Review rhythm.
- [ ] Deploy "Five Drawers" food prep model.

### Phase 2: Digital Refinement (Month 2)
- [ ] iPhone home screen reorganization (Daily vs. Tools).
- [ ] PocketGuard integration and weekly reconciliation flow.
- [ ] Vault synthesis workflow (Supernote $\to$ Obsidian).

### Phase 3: Display & Automation (Month 3+)
- [ ] Apollosign interim display configuration.
- [ ] Custom Apollosign web app design and deployment.
- [ ] Advanced OpenClaw automation for vault cleanup.

---

## Success Metrics (Signals)

- **Feeding:** Lunch packed M-Th $\to$ $\text{Pass/Fail}$
- **Stewardship:** Sunday review <30 min $\to$ $\text{Pass/Fail}$
- **Parenting:** Chores verified daily $\to$ $\text{Pass/Fail}$
- **Finance:** Zero surprise bills $\to$ $\text{Pass/Fail}$
- **Health:** Daily movement achieved $\to$ $\text{Pass/Fail}$
- **Knowledge:** $\ge 1$ synthesis note/week $\to$ $\text{Pass/Fail}$

---

## Offline Resilience

This system assumes internet connectivity. But Brett should know what breaks and what doesn't.

### What Breaks Without Internet
- **OpenClaw / Polly** — no agent access, no Morning Brief, no automation.
- **PocketGuard** — live balances and transaction updates stop.
- **Apollosign** — cloud calendar sync stops.
- **Apple Sync** — Reminders, Calendar, Notes won't sync between devices.

### What Still Works Locally
- **Apple Reminders/Calendar/Notes** — Cached versions are readable/editable.
- **Supernote** — Fully offline by design.
- **Phone/SMS** — Basic communication.

### Minimal Offline Plan
1. **Schedule:** Screenshot/print Apple Calendar week view once a week.
2. **Tasks:** Apple Reminders "Today" list (cached).
3. **Reference:** Apple Notes "Family Reference" folder (cached).
4. **Contacts:** Paper copy of emergency contacts.
5. **Passwords:** Cached Apple Notes.

**Enforcement:** Monthly reminder to verify offline access in airplane mode.

---

## Open Questions / Next Work

1. **Custom Apollosign app tech stack:** Web-only, or native integration with Apple APIs?
2. **Physical spaces:** Beyond digital, what about home organization systems?
3. **Social/relationships:** Beyond family sharing, how do friendships/community fit?
4. **Wife's onboarding:** Does she need a simplified one-page summary of shared tools?
5. **Finance App Integration:** Specifics on the finance app work Brett mentioned (integrating with existing flow).
