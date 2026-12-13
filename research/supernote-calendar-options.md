# Supernote Calendar — Verified Options (2026-11-04)

Research for Brett Gershon's question: the native Calendar app accepts only one
Google Calendar account, has no iCloud option, and no toggle to show/hide
calendars. What are the options?

> **Superseded in part (2026-11-04).** The Task Hub write-back (Option A2) was marked
> "inference" here; it is now **verified from source** — see the corrected A2 section.
> For the strictly-native-app answer, see
> `supernote-native-multiple-calendars.md` in this directory.

Every repo/URL below was curl-checked live. Evidence labels:
**(a) officially documented** · **(b) community-reported, unverified** · **(c) inference**

---

## 1. The native app's actual limits (confirmed)

**(a)** Supernote Calendar supports **Google Calendar and Outlook Calendar only**.
There is no iCloud, no CalDAV, no generic "other account" option.
Source: https://support.supernote.com/Tools-Features/1752821-supernote-calendar

**(a)** You can connect **one calendar only**. You cannot add a second account
(Google + Outlook) and switch between them.
Source: OneCal's Supernote guide (https://www.onecal.io/blog/how-to-connect-multiple-calendars-to-supernote),
quoting the official support page.

**(a)** Within the connected Google account, the app shows **the primary calendar
only** — you cannot select a secondary calendar, even if the account has many.
Same source. Multiple Reddit threads corroborate:
- https://www.reddit.com/r/Supernote/comments/1c020rj/calendar_select_a_different_google_calendar/
- https://www.reddit.com/r/Supernote/comments/1wecreu/manta_only_syncs_primary_google_calendar_any/
- https://www.reddit.com/r/Supernote/comments/1i1rh8h/multiple_calendar_accounts/
- https://www.reddit.com/r/Supernote/comments/1mezyfe/multiple_accounts_to_connect_to_calendar/

**(a)** There is **no visibility toggle** on the device for calendars.

**(a)** Auto Sync only fires for changes made *on the device*. External changes
require a manual tap of the sync button. Official support page.

**(b)** Multi-calendar support is on the official roadmap, unresolved:
https://trello.com/c/mJKZA8tL/5-f241-multiple-calendar-accounts-and-calendar-groups
(Trello board blocks plain fetches; card id `5-f241`.)

### Why the native app cannot be extended (verified against the private cloud)

**(c) but strongly evidenced:** the Supernote Private Cloud jar contains **no
calendar, OAuth, Google, or Outlook classes at all** (searched
`BOOT-INF/classes` for `*Calendar*`, `*CalDAV*`, `*Oauth*`, `*Google*`,
`*Outlook*` → zero hits), and the cloud schema has **no calendar tables**
(49 tables, zero matches for `calendar`/`VEVENT`/`ical`).

**Consequence:** the device's Calendar app talks **directly to Google/Outlook**,
bypassing the NAS entirely. The private cloud cannot proxy, aggregate, or
intercept calendar traffic. Any solution must work either (i) before Google
sees the events, or (ii) in a different app.

---

## 2. Option A — Keep the native app: aggregate into one Google calendar

**Mechanism:** merge every source calendar (iCloud, Outlook, other Google
calendars) into a single **primary** Google calendar, then point the Supernote
at that one account. The native app then shows everything, because it only
ever showed one calendar anyway.

**This is the only route that preserves the built-in Calendar app.**

### A1. OneCal (hosted)
**(a)** https://www.onecal.io/blog/how-to-connect-multiple-calendars-to-supernote
- Real-time sync between source calendars and the target calendar.
- Supports iCloud, Outlook, Google.
- Pricing (live): Starter **$5/user/mo** (2 calendars), Essential **$10/user/mo**
  (5 calendars), Premium **$25/user/mo** (50 calendars). Annual billing −20%.
  14-day free trial, no card.
- **(a) Pricing re-checked live 2026-11-04** (https://www.onecal.io/pricing):
  Starter **$5/user/month** billed annually ($60/yr) — 2 calendars;
  Essential **$10/user/month** billed annually ($120/yr) — 5 calendars;
  Premium **$25/user/month** billed annually ($300/yr) — 50 calendars.
  **It is a subscription, not a one-time purchase.**
- **(a) NEW — "OneCal on Premise":** the vendor also offers a **self-hosted** tier
  ("Run OneCal on your own servers and keep full control over your calendar data"),
  pricing **on request** ("Contact us"). This is the one option that is both
  vendor-supported *and* runs on Brett's NAS without sending calendar data to a
  third party. Worth a pricing inquiry before committing to Task Hub.
- **(a)** Feature notes relevant to Brett: "one-way & multi-way calendar sync",
  "include or exclude events by color/category", "clone"/hide-clone controls
  (synced clones can be told not to be written back),
  scheduling links (not needed for the native app).
- **(c)** Brett likely needs the $10 tier (Google + Outlook + iCloud + shared).

### A2. Task Hub server as self-hosted aggregator — **VERIFIED FROM SOURCE 2026-11-04**
**(a)** https://github.com/Sparkinman/task-hub (HTTP 200)
- Docker, one command, self-hosted. Connects Google, Microsoft, Todoist,
  TickTick, Apple, Radicale, and the Supernote To-Do app.
- **(a) VERIFIED (was inference on 2026-11-04 — now confirmed by reading source):**
  - `app/connectors/google.py` reads `GET {CALENDAR_API}/users/me/calendarList`
    (`maxResults: 250`) → **all** calendars on the account, not just one.
  - `GoogleConnector.create()` → `POST {CALENDAR_API}/calendars/{remote_list_id}/events`
    → it **writes events into a chosen target calendar**.
  - `app/sync/merge.py`: two-way — "pushes the 'change' to every other service",
    with per-field baseline fingerprints (`baseline_fingerprints`) and tombstone
    handling (`tests/test_apple_tombstones.py`).
  - **Conclusion:** connecting iCloud/Outlook as a source service *does* write those
    events back into a Google calendar of your choosing. That Google calendar must
    be the **primary** one for the native app to display it.
  - **Still unverified:** an end-to-end run on the actual NAS with real accounts.
- **(a)** `docs/apple.md`: iCloud Calendar + Apple Reminders over **CalDAV**; requires 2FA
  **and an app-specific password**. iCloud *Calendar* remains CalDAV-accessible even on
  upgraded accounts (only Apple *Reminders*' new system-calendar format is not).

### A3. The "subscribe in Google" trick — why it does NOT work
**(a)** Google Calendar can subscribe to an external iCal URL ("From URL"),
which makes it appear inside the Google account.
**(a)** But the Supernote app shows **the primary calendar only**. A subscribed
calendar is **not** primary, so it would not be displayed. This is why
aggregation must *write into* the primary calendar rather than merely subscribe
to it inside Google.

---

## 3. Option B — Replace the native app with a plugin (real multi-calendar + toggle)

Both plugins below are **verified to exist** and are actively maintained
(Sept–Oct 2026). The plugin system's own docs confirm the host constraints:
only NOTE and DOC are plugin-enabled apps, so plugins live in the note toolbar,
not in the sidebar.

### B1. Task Hub — plugin + self-hosted server (strongest match)

| | |
|---|---|
| Plugin | https://github.com/Sparkinman/task-hub-supernote-plugin — HTTP **200** |
| Server | https://github.com/Sparkinman/task-hub — HTTP **200** |
| Licence | GPL-3.0-or-later (both) |
| Plugin version | **v0.82.0**, published 2026-09-21, asset `TaskHub-0.82.0.snplg` (7.3 MB) |
| Maturity | 626 tests across 38 suites; **confirmed on hardware** 2026-09-21 (HANDOFF.md) |
| Plugin ID | `vfmnvjq0i1hxf8gu` |

**(a) It directly targets exactly Brett's complaint.** Its own README:
> "Ratta's own calendar subscribes to **exactly one** calendar… Its planner has
> no year view, no quarter view, and no way to attach a note to a week, a month
> or a meeting."

Feature comparison from its README:

| | Built-in | Task Hub plugin |
|---|---|---|
| Calendars shown at once | 1 | **as many as you watch** |
| Views | month, agenda | **year, quarter, month, week, day** |
| Create/edit events on device | ✓ | ✓ incl. repeat rules |
| Notes tied to a date | daily | day/week/month/quarter/year, each with own folder + template |
| Sub tasks | — | ✓ nested, folded, ordered by soonest step |
| Task priority | — | ✓ high/medium/low |

**(a) The visibility toggle Brett wants exists**: Settings → Task and calendar
server → **tick** which task lists and which calendars feed the tabs.
"Tick as many CalDAV collections as you like and they appear in one calendar,
each event badged with the collection it came from."

**(a) Three connection routes:**
1. **Task Hub server** — two-way, everything (Google, Outlook, Todoist,
   TickTick, Apple, Supernote To-Do).
2. **Any CalDAV server** — two-way (iCloud included; needs an app-specific
   password).
3. **`.ics` subscription** — read-only, no server, no account.

**(a) `.ics` is the only way to see Google/Outlook without a server**, because
Google withdrew CalDAV password access in March 2025 (now full OAuth) and
Microsoft retired CalDAV for Outlook.com/M365 entirely (now Graph).
Private addresses to use:
- Google: Calendar → Settings → pick calendar → Integrate calendar → **Secret
  address in iCal format**
- Outlook: Calendar → Settings → Shared calendars → Publish → **Can view all
  details**
- Apple: iCloud Calendar → share icon → Public Calendar → copy link
- **Treat these as passwords** — anyone with the URL can read that calendar.

**(a) Server requirements:** Docker; 64-bit x86_64/ARM; ~140 MB RAM idle,
~230 MB peak; ~20 MB disk; one command to install; web-UI configuration only.
**(c) Brett's NAS qualifies** — UGREEN DXP4800 is `x86_64` (verified) with
3.5 TB free. **Port 8080 is taken on that NAS by `couchdb-web`**, so use
`TASKHUB_HTTP_PORT=9090` in `.env` beside the compose file.

**(a) Install on device:** copy the `.snplg` over USB/ADB → **Settings → Apps →
Plugins → Add Plugin**. Use **Add Plugin, not Reinstall** (Reinstall runs the
host's stored copy, so updates silently don't apply).
Permissions requested: `INTERNET`, `FILE:READ`, `FILE:WRITE`.

**(a) Apple/iCloud setup:** 2FA required, then an app-specific password from
https://account.apple.com → Sign-In and Security → App-Specific Passwords.
**Include the dashes.** ~5 minutes.
**(a) Microsoft:** personal accounts work free; a work account may need
administrator approval (Entra ID). ~15 minutes.
**(a) Caveat — Apple Reminders:** if the Apple account was "upgraded" to the new
private Reminders format (iOS 13+/macOS Catalina), reminders are no longer
CalDAV and cannot be read by any third-party client. **Calendars are
unaffected**; only Reminders lists are lost. (This is a separate concern from
Brett's Supernote To-Do sync, which talks to Ratta's API, not Apple.)

**(a) Supernote To-Do connector:** Task Hub is the only thing outside
Supernote's own apps that reads/writes the tablet's built-in To-Do app and
Digest, both directions — endpoints reverse-engineered from the Partner app.
It works **alongside** Ratta's service or a private cloud; nothing is migrated.

### B2. SNFolio — broader planner
| | |
|---|---|
| Repo | https://github.com/Taoist22-Supernote/SNFolio — HTTP **200**, 15★ |
| Last push | 2026-10-14 |
| Language | TypeScript |

**(a)** iCal/`.ics` feeds (Google, Outlook, Apple, Fastmail, Proton), **iCloud
CalDAV**, custom CalDAV, and two-way CalDAV sync (with VTODO tasks, priorities,
conflict-protected edits via ETags). Plus PARA workspace, daily notes, Weekly
Review, auto-filing of calendar items into Projects, and converting deadlines
into tickable tasks.
**(a) Firmware:** requires **Chauvet 3.29.43 Beta** (Manta/Nomad) or **2.26.40
Beta** (A5X/A6X); "will not open on earlier system versions." Brett is on
3.30.45 / 2.27.42 → **newer, so compatible**.
**(c)** Heavier than Task Hub; overlaps with Brett's existing PARA/Obsidian
setup.

---

## 4. Option C — Paid desktop planner generator

**CalSync** — https://supernotetemplates.com/pages/calsync-for-supernote-calendar-sync-unlimited-planners
**(a)** **$49 lifetime**, macOS + Windows desktop app. Connects Google, Apple
iCloud, Outlook; renders events onto **planner pages** (yearly/monthly/custom)
imported to the device. Handwriting is preserved across re-syncs.
**(a)** Does **not** populate the native Calendar app — it generates note pages.
**(a)** No server to run; but it is a paid closed-source desktop tool and the
calendar is a snapshot, not live-synced.

---

## 5. Ranked options

| # | Option | Keeps native app? | Multi-calendar | Toggle | iCloud | Cost | Effort |
|---|---|---|---|---|---|---|---|
| 1 | **Task Hub plugin + server on NAS** | No (replaces it) | Yes | **Yes** | Yes (2-way) | Free | ~1–2 h |
| 2 | **OneCal → native app** | **Yes** | Yes (one merged) | No | Yes | $5–10/mo | ~30 min |
| 3 | **Task Hub server → aggregate into Google** | **Yes** | Yes (one merged) | No | Yes | Free | ~1–2 h + testing |
| 4 | **SNFolio plugin** | No | Yes | Yes | Yes | Free | ~1 h |
| 5 | **CalSync** | No (note pages) | Yes | n/a | Yes | $49 once | ~30 min |

**(c) Recommendation:** If "must use the *built-in* Calendar app" is a hard
requirement, **Option 2 or 3**. If what actually matters is "see and toggle all
my calendars on the tablet, and keep writing on the page", **Option 1** is
strictly better and free — it also adds iCloud two-way, year/quarter views,
dated notes, and handwriting→task capture.

**(c) Note:** Option 1 and Option 2 are complementary, not exclusive — Task
Hub can *also* be the aggregator that feeds the native app (Option 3), so one
deployment could serve both.

---

## 6. Could not verify

- Whether Google Calendar's "From URL" subscription makes a non-primary
  calendar appear on the Supernote device (evidence says it will not, because
  only the primary is shown — but no one has posted a direct test).
- An **end-to-end run** of the Task Hub aggregator on the NAS with real Google +
  iCloud accounts (the write-back mechanism itself is now source-verified).
- The current Trello status of roadmap card `5-f241` (Trello blocks fetches).
- Whether the TaskHub plugin requires a specific *preview* firmware on Manta
  (SNFolio explicitly does; TaskHub's HANDOFF confirms hardware use but names
  no minimum version).
- Whether Brett's iCloud reminders are the new non-CalDAV format (affects the
  Task Hub Apple Reminders connector only, not calendars).
- Real-world reliability of Task Hub's Google OAuth path over long periods.

---

## 10. RESOLVED 2026-11-06 — the aggregation is live

The end-to-end run that could not be verified earlier has now been done and measured.

- **Target:** the Google **primary** calendar of `brett.gershon@gmail.com`. The old
  "Gershon Shared Calendar" was only its *label*; renaming it to "calendar" and removing
  sharing made the primary itself private (ACL: only the owner). So the requirement
  "my main calendar shows events from all my calendars" is satisfied natively — the
  Supernote app renders the primary, and Task Hub fills the primary.
- **Sources:** iCloud (Family 270, Personal 13, Project Time 4, Focus Blocks 0), read-only.
- **Result:** primary 1751 → 2030 events; 279 added, 0 removed, 0 changed; no new duplicates;
  no deletions; repeat sync writes nothing.
- **Two design constraints that are not obvious** (both verified in Task Hub's source):
  1. The target must be **write-only**. Task Hub merges a remote event into an existing
     group item when exactly one item shares its title, so a readable primary would let
     iCloud events merge into real personal events and then rewrite their dates.
  2. The **Apple connector loses recurring rules** — Apple returns a recurring event as
     master + occurrences sharing one UID, and an occurrence (no RRULE) clears the master's
     rule, pinning the series to one date. Fixed by a bind-mounted override on the NAS.
