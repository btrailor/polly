# Supernote Plugin + Calendar Feasibility — Verified Research

**Date:** 2026-11-03
**Question:** Can custom plugins for the latest Supernote firmware interact with the native Calendar app?
**Method:** Direct research against primary sources (official docs, official blog, official support KB, GitHub API, upstream schema dump). Two delegated research lanes failed and were discarded — see "Research Hygiene Note" at the end.

---

## VERDICT

**The native Calendar app is walled off from plugin development.** Not a soft wall — a structural one, enforced at three independent layers (host app, filesystem permissions, cloud backend). All three are verified below.

However, "walled off" ≠ "no calendar plugin is possible." A **parallel** calendar plugin that talks to Google Calendar over the network is fully viable, and there is direct precedent for exactly that shape (Ink2Task does it for tasks). Details in "What IS Possible."

---

## Layer 1 of the wall: the Calendar is not a plugin-enabled app

> **Source:** https://docs.supernote.com/en/principle.md (official developer docs, "Plugin Principles")

The plugin runtime model has three parts:

- **Plugin** — developer-built, extends NOTE/DOC capabilities. Does *not* run inside NOTE/DOC; PluginHost loads and schedules it.
- **PluginHost** — manages install/uninstall/lifecycle, provides the React Native runtime.
- **Plugin-enabled App** — host apps that support plugins. **"Currently NOTE and DOC."**

Plugins register buttons; NOTE/DOC read plugin metadata from PluginHost and render those buttons in the toolbar / lasso toolbar. Events flow NOTE/DOC → PluginHost (over Android AIDL) → plugin listener callback → plugin calls SDK APIs back against NOTE/DOC.

**Consequence:** a plugin can only be invoked *from within NOTE or DOC*. There is no calendar-plugin surface. The Calendar app never reads PluginHost metadata and never dispatches plugin events. Calendar is a peer app, not a host app.

**But:** `SuperDashboard` has an **"Apps" module that launches device apps** from inside a plugin (verified in its README), so a plugin *can* shell out to open the native Calendar. That is a one-way trip door — it opens the app, it does not give the plugin access to the app's data or let the plugin read/write events.

---

## Layer 2 of the wall: filesystem permissions exclude calendar data

> **Source:** https://docs.supernote.com/en/plugin-base/permission.md (official developer docs, "Plugin Permissions")

Permissions are enforced at the boundary of "the plugin process accessing the file system/network" — and the docs state the check catches `sn-plugin-lib` calls, direct Android file APIs, RN file APIs, and native C/C++ alike: *"This cannot be bypassed."*

Permission types (only four exist):

| Permission | Scope |
|---|---|
| `plugin.permission.FILE:READ` | Read `Document`, `EXPORT`, `INBOX`, `MyStyle`, `Note`, `SCREENSHOT` dirs under sdcard |
| `plugin.permission.FILE:WRITE` | Write/modify those 6 dirs |
| `plugin.permission.FILE:DELETE` | Delete within those 6 dirs |
| `plugin.permission.INTERNET` | Network requests |

**Default accessible scope — the critical line:**

> *"Any other path outside the scope above: **cannot be accessed by requesting a permission**."*

Scope is exactly two things:
1. The plugin's own private dir: `/data/data/com.ratta.supernote.pluginhost/files/plugins/<pluginID>` — the only path exempt by default.
2. The 6 named shared-storage directories under sdcard.

The Calendar app's private event storage lives under `/data/data/com.ratta.supernote.<calendarapp>/…`, which is **outside** both. A plugin cannot request access to it. There is no permission constant that would unlock it.

---

## Layer 3 of the wall: there is no calendar data in Supernote Cloud

This one I verified directly against the **upstream schema dump**:

> **Source:** `https://supernote-private-cloud.supernote.com/cloud/supernotedb.sql`
> (Official schema, Navicat MariaDB dump, `Date: 2025-07-09`, db `supernotedb`, 49 tables)

Parsed all 49 table names. **Zero** contain calendar/event/appointment/agenda semantics. Grep for `calendar` in the dump: **0 hits**. Grep for `VEVENT|ical|rrule`: **0 hits**.

The `schedule` tables that *do* exist are **To-Do only**, not calendar:

| Table | Purpose |
|---|---|
| `t_schedule_task` | Tasks. Has `title`, `detail`, `due_time`, `completed_time`, `recurrence` (RFC5545 RRULE), `status` (`needsAction`/`completed`), `links` |
| `t_schedule_task_group` | Task lists / categories |
| `t_schedule_recur_task` | Recurring tasks |
| `t_schedule_sort` | Task sort ordering |
| `b_schedule_task` / `b_schedule_log` | Server-side cron scheduler + execution log (unrelated) |

**Consequence:** Brett's existing `supernote-apple-reminders-sync` project — which writes to `t_schedule_task` — has **no analogue for calendar**. The To-Do app is cloud-backed and scriptable. **The Calendar app is not in the cloud backend at all.** Calendar events live only on-device (local store) and in Google/Outlook's servers.

---

## Layer 4 (supporting): what the native Calendar actually is

> **Source:** https://support.supernote.com/Tools-Features/1752821-supernote-calendar (official support KB, updated July 14 2025)

- **Google + Microsoft Outlook only.** OAuth flow: scan QR code or open a URL on a browser, enter a random code, tap Authorize.
- **Single account / single calendar.** Auto Sync only fires on device-side changes (create/edit/delete on Supernote). External changes require a manual sync tap, because the device is often asleep or off Wi-Fi.
- Views: month / week / day. Start-of-week configurable.
- Events carry title + details + start/end time, or all-day.
- **"Link notes to the calendar"** — create a note from the calendar view; lasso handwriting and it becomes the title of a new calendar event. Notes display in the calendar by *creation* date, not modification date.
- Handwritten notes can be jotted onto calendar days in month/week view.

**Note linking uses the same `links` blob format as To-Do** — Base64-encoded JSON with `appName`, `fileId`, `filePath`, `page`, `pageId` (documented in `/Users/brettgershon/supernote-apple-reminders-sync/docs/supernote_schema.md`, which Brett already reverse-engineered). This is the one real interop seam between the note world and the calendar world.

---

## The Plugin API surface (verified, complete)

> **Source:** https://docs.supernote.com/_llms/en/api-reference.txt — 140 documented pages, enumerated below.

| Module | Pages | What it covers |
|---|---|---|
| `plugin-file-api` | 38 | Element CRUD on note files: `get-elements`, `insert-trails`, `modify-trails`, `replace-trails`, `delete-elements`, `create-note`, `insert-note-page`, `remove-note-page`, `get-key-words`, `insert-key-word`, `delete-key-word`, `search-five-stars`, `insert-layer`, `get-layers`, `generate-note-png`, `open-file`, `get-path-encryption-status` |
| `plugin-comm-api` | 38 | Session/page context + lasso: `get-current-file-path`, `get-current-page-num`, `get-page-size`, `get-lasso-data`, `lasso-elements`, `resize-lasso-rect`, `get-lasso-geometries`, `modify-lasso-geometry`, `recognize-elements` (OCR), `cancel-recognize`, `insert-five-star`, `insert-sticker`, `insert-geometry`, `jump-to-page`, `reload-file` |
| `plugin-manager` | 18 | Lifecycle: `init`, `register-button`, `register-config-button`, `register-event-listener`, `register-lang-listener`, `register-motion-listener`, `register-plugin-life-listener`, `has-permission`, `request-permission`, `get-device-type`, `get-plugin-dir-path`, `show-plugin-view`, `close-plugin-view`, `get-button-state` |
| `plugin-note-api` | 14 | NOTE-specific: `insert-text`, `insert-image`, `insert-text-link`, `get-lasso-text`, `get-lasso-title`, `get-lasso-link`, `modify-lasso-text/title/link`, `set-lasso-title`, `save-current-note` |
| `plugin-doc-api` | 5 | DOC-specific: `get-current-doc-text`, `get-last-selected-text`, `generate-current-doc-image`, `get-current-total-pages` |
| `types` | 25 | TS type defs (geometry, trail, rect, point, layer, link, title, text-box, etc.) |
| `utils` | 3 | Coordinate conversion helpers (Android↔EMR points) |

**Calendar APIs: zero.** A grep for `calendar` across the full 140-page API index returns **0 hits**. `todo`/`task` returns only one unrelated hit (`cancelRecognize` — "recognition task").

**Also available (not calendar-specific, but the general toolkit):**
- **UI:** `show-plugin-view` / `close-plugin-view` — a plugin can render its own full-screen React Native view. Proven on-device by SuperDashboard's draggable dashboard.
- **Network:** `plugin.permission.INTERNET` — full outbound HTTP from a plugin.
- **OCR:** `recognize-elements` — handwriting → text (this is what Ink2Task and sn-dictionary use).
- **Background work:** `register-motion-listener` + `register-plugin-life-listener` give lifecycle hooks, but there is no documented scheduler/cron API for plugins. Ink2Task does its syncing on an explicit tap, not on a timer.
- **Java interop:** plugins can call Java capabilities through React Native TurboModules, then underlying C/C++ from Java. Calling C/C++ directly from JS/TS is not supported.

---

## Toolchain facts

> **Sources:** https://docs.supernote.com/en (Introduction), https://docs.supernote.com/en/principle.md, https://supernote.com/blogs/supernote-blog/supercustompluginisticextendocious

- **React Native**, not Lua. SDK is `sn-plugin-lib`. Requires RN 0.79-ish + Android build env.
- **Plugins are `.snplg` packages** installed via *Settings → Apps → Plugins* (tap a package → "Install"). PluginHost parses a `PluginConfig.json` inside the package, copies code/assets to the plugin runtime dir, then runs the plugin's JS/TS entry.
- `PluginConfig.json` carries `uses-permissions` (string array) — must declare permissions before `requestPermission`, else error `1500`.
- **Firmware-version-specific.** SuperDashboard's README: *"A build made for one firmware does not run on the other, so pick the release that matches your device."* Current firmware per official blog: **CHAUVET 3.30.45** (Manta/Nomad, Oct 2026) and **CHAUVET 2.27.42** (A5 X/A6 X). SuperDashboard branches at 3.29.43 / 2.26.40.
- **Plugin signing:** no explicit signing requirement found in official docs. The official blog frames installation as *Settings → Apps → Plugins*, and points to **InkHub** as the browsable plugin store ("Browse plugins on Supernote. Tap to install."). Community dev releases ship via **r/Supernote_dev** with **manual install**. Treat "no signing barrier for custom dev" as community-reported, not officially documented.
- **PluginHost is a separate Android app** (`com.ratta.supernote.pluginhost`) — that's why it has its own permission model and its own private dir.

---

## Verified real plugins (all fetched live; HTTP status checked)

All confirmed to exist (GitHub API HTTP 200/301):

| Plugin | Repo | What it proves |
|---|---|---|
| **Ink2Task** | https://github.com/LVEVAN/ink2task | **The closest precedent.** Handwritten checklist → real tasks in Apple Reminders / Google Tasks / Todoist / TickTick, bidirectional. OCR, multi-list, per-page backend binding, due-date parsing ("12/25", "tomorrow", "2:30pm"), on-page SYNC button. This is a *calendar/task* plugin talking to **external cloud APIs over the network**, not to the native app. |
| **SuperDashboard** | https://github.com/AgP42/SuperDashboard | Custom full-screen plugin UI (drag/resize, 1–3 column masonry), 13 module types incl. **Apps** (launches device apps), To-do, Clock, Search, Keywords, Stars. Fully offline. Proves both custom UI *and* native-app launch are possible. |
| **sn-dictionary** | https://github.com/j-raghavan/sn-dictionary | Lasso → definition lookup, offline. |
| **sn-keyworder** | https://github.com/taoist22/sn-keyworder | Writes to the device's native keyword index. Proves plugins can mutate native indexes. |
| **sn-flashcards** | https://github.com/taoist22/sn-flashcards | Decks, OCR→cards, FSRS scheduling, Anki Desktop exchange. |
| **tables-supernote-plugin** | https://github.com/Sparkinman/tables-supernote-plugin | Draws ruled tables, keeps them editable. |
| **apclark31/supernote-plugin-research** | https://github.com/apclark31/supernote-plugin-research | 758-file repo incl. `sn-plugin-lib` Java source (51 pluginlib java files) + `SuperTask` plugin. Useful as a source of truth for the native lib internals. |

---

## What IS possible (the practical answer)

### Option A — Parallel calendar plugin (recommended; direct precedent)
Build a plugin that **is** the calendar surface on the device: read from / write to Google Calendar over the plugin's own HTTP client (`INTERNET` permission), render in a custom `show-plugin-view` React Native UI, OCR handwritten events into the page. The native Calendar app stays untouched and its Google OAuth token is never touched.

- **Precedent:** Ink2Task, structurally identical but for tasks. Swap Reminders/Todoist for Google Calendar API.
- **Needs:** your own Google OAuth token inside the plugin (device-code flow or an in-plugin webview), or a thin proxy on Brett's Mac Studio / NAS that holds the token.
- **Fits Brett's setup well:** the NAS already runs services; a small CalDAV/ICS proxy there is the token custodian, and the plugin just talks to it.

### Option B — One-way bridge via note links (cheapest)
The Calendar app already supports linking notes to events, and that link uses the Base64 `links` blob format (`appName`/`fileId`/`filePath`/`page`/`pageId`) that Brett already has documented. A plugin can **create a note carrying a link** to a calendar event. Direction is constrained: you can point a note at an event, but the API surface exposes no way to *read* an event's identifier back out of the calendar to construct that link programmatically.

### Option C — Launch the native calendar from a plugin
SuperDashboard's "Apps" module proves a plugin can open a native app. Useful as "open my calendar" UX, but grants no data access.

### Option D — Extend the To-Do app instead
To-Do **is** cloud-backed and scriptable — Brett already has that working (until the NAS port issue is fixed). If the underlying goal is "calendar-flavored task management on the device," the To-Do tables are the accessible surface and the calendar tables do not exist.

### Option E — Server-side aggregation (no plugin at all)
Brett's earlier Nov 2025 thread and the Aug 2026 unification report both converged on this: aggregate multiple calendars into one target calendar (OneCal, or self-hosted Radicale + merge script) and let the native Calendar app sync that one calendar. This works today with zero plugin work and solves the actual complaint (single-calendar limit). It does **not** solve "more native-calendar features."

---

## Recommendation

**Do not attempt to extend the native Calendar app** — the wall is structural at three layers and there is no supported hook to hook.

**Do:**
1. Fix the broken NAS MariaDB port publish (`ghost-db` publishes no host port → Supernote sync has failed every 15 min since Aug 13, 5,829 errors). That restores the To-Do sync that already exists and is the one cloud-side surface Brett controls.
2. If the goal is calendar capability *on the device*, build **Option A** — a standalone calendar plugin (Google Calendar API + custom UI + OCR), mirroring Ink2Task. This is the only path that puts a real, extensible calendar on the device.
3. If the goal is *multiple calendars*, do **Option E** now (already analyzed) and stop waiting on native support — it ships today.
4. Treat **Option B** as a bonus for linking, not a calendar engine.

---

## Research Hygiene Note

Two delegated research lanes were spawned for this task. Both failed and their output was **discarded**:

- **Lane A** (firmware/API lane) returned only a truncated `web_search` tool call and never wrote its report file.
- **Lane B** (ecosystem lane) returned a confident-looking report citing six GitHub repos — `SupernoteDev/SupermemoAnki`, `SupernoteDev/NoteTemplateCreator`, `SupernoteDev/TaskAutomation`, `SupernoteDev/ICSGenerator`, `supernote-devs/supermote`, `supernote-devs/python-for-supernote`. **All six return HTTP 404.** The repos do not exist. The report also asserted a **Lua**-based plugin system and a `/.supernote/plugins/` SD-card layout — both contradicted by official docs (React Native; `Settings → Apps → Plugins`).

Every factual claim in this document was re-verified against primary sources. Where a claim could not be verified, it is labeled as community-reported.

**Unverified / open:**
- Whether plugin packages carry any signature check (no official statement found; treated as community-reported that custom dev needs no signing).
- The exact on-device path of the Calendar app's private event store (not needed for the verdict — it is out of permission scope either way).
- Whether PluginHost exposes an undocumented app-launch API beyond SuperDashboard's demonstrated approach.
- Whether the native Calendar app's Google OAuth token could be reused by a plugin (almost certainly not — it lives in the Calendar app's private space).
