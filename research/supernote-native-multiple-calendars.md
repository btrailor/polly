# Getting multiple calendars into the Supernote **native** Calendar app

Date: 2026-11-04
Status: Resolved — answer below.

## The constraint (verified)

The native Calendar app displays **one connected account, and only that account's
*primary* calendar.** There is no client-side setting to change this.

Sources:
- Supernote support page (support.supernote.com/Tools-Features/1752821-supernote-calendar):
  documents adding Google *or* Microsoft Outlook via QR-code auth. No mention of a
  second account, no calendar picker.
- OneCal's Supernote guide (onecal.io/blog/how-to-connect-multiple-calendars-to-supernote):
  "you can only connect one calendar in the Supernote Calendar app and view that
  calendar's primary calendar events."
- Reddit r/Supernote `1c020rj` "Calendar: select a different google calendar?" and
  `1is2m7c` "Inability to add multiple calendar accounts" — community confirms the limit.
- Supernote staff have said on Reddit that multi-calendar + multi-account support is
  "in the works." **No timeline. Do not plan around it.**

Additional native-app behaviours confirmed:
- **Auto Sync fires only on changes made *on the device*.** External changes require
  tapping the sync button manually. (support page, explicit.)
- Auto Sync needs the device awake + on Wi-Fi.

## What actually works: aggregate INTO the primary calendar

If the native app will only ever render the primary calendar of the connected account,
then the only way to see N calendars in the native app is to make all N calendars
**be** that one primary calendar.

> ⚠️ **The aggregation target must be the PRIMARY calendar of the account that the
> native app is connected to.** Writing to a secondary calendar in the same account
> will *not* appear in the native app — this is the same failure mode as the
> "Subscribe in Google" trick, which was already ruled out.

Three implementations, by preference:

### 1. Task Hub (free, self-hosted) — recommended
Deployable on the NAS. Evidence gathered from source (github.com/Sparkinman/task-hub):
- `app/connectors/google.py` reads `GET {CALENDAR_API}/users/me/calendarList` (all
  calendars on the account, `maxResults: 250`).
- `GoogleConnector.create()` writes events:
  `POST {CALENDAR_API}/calendars/{remote_list_id}/events` — so it can push into a
  chosen **target** calendar.
- `app/sync/merge.py`: "pushes the 'change' to every other service", with per-field
  fingerprints (`baseline_fingerprints`) and tombstone handling
  (`tests/test_apple_tombstones.py`) — a real two-way aggregator, not a one-shot copy.
- `docs/apple.md`: iCloud Calendar + Apple Reminders over **CalDAV**; requires 2FA
  **and an app-specific password**. iCloud Calendar remains CalDAV-accessible (only
  Apple Reminders' *new* system-calendar route is CalDAV-invisible).

Deployment notes for this NAS:
- **Port 9090, not 8080** — `couchdb-web` already holds 8080 on 192.168.1.199.
- Google OAuth needs a Client ID/Secret from Google Console; **redirect URI must be
  `http://localhost:8080`** — Google rejects raw private IPs (192.168.1.x). Docs
  explicitly say to open the setup page on the Docker host itself.
- Publish the OAuth app (not "Testing") or the 7-day token expiry returns.

### 2. Google Apps Script (free, fragile)
A script copies events from other calendars into the account's primary calendar.
No dependency on the NAS; but recurring-event expansion, edits, and deletions are
fragile to maintain.

### 3. OneCal (paid, one-time, polished)
Vendor's own guide says aggregating is *the* supported route. Best UX, costs money.

## Two traps

1. **"Share all calendars to a dedicated Google account"** — this does **not** work with
   the native app. A shared calendar is still not that account's primary calendar.
   This advice only works with *third-party* apps (e.g. "One Calendar" by Code Spark),
   which bypass the primary-only restriction entirely.
2. **"Subscribe in Google"** — already ruled out. A subscribed external iCal URL is not
   the primary calendar, so the native app never displays it.

## The nuclear option: patch the app
Supernote A6X2 / Manta are rootable (Magisk-patched `boot.img`, fastboot). Sideloading
is supported (Settings → Security & Privacy → Sideloading). A patched native Calendar
APK could display non-primary calendars. Cost/risks:
- A firmware update wipes root and the patch (must redo).
- No custom ROM exists for Supernote.
- If the native app only requests primary-calendar OAuth scope, the patch must also
  widen the scope — an app-signing problem.
- High effort for a benefit that Task Hub already delivers.

## Recommended answer for Brett
Aggregate with Task Hub on the NAS into the **primary** calendar of the Google account
the native app already points at. Then use the native app as usual, accepting that
pulling external changes requires a manual sync tap (Auto Sync only reacts to on-device
edits). Keep CalSync/One Calendar in reserve if a planner-based workflow is preferred
over the native app — but note those *replace* the native app rather than feeding it.

## Sources
- support.supernote.com/Tools-Features/1752821-supernote-calendar
- onecal.io/blog/how-to-connect-multiple-calendars-to-supernote
- supernotetemplates.com/pages/calsync-for-supernote-calendar-sync-unlimited-planners ($49 lifetime, desktop app, replaces native app)
- github.com/Sparkinman/task-hub — app/connectors/google.py, app/sync/merge.py, docs/google.md, docs/apple.md
- reddit.com/r/Supernote — 1c020rj, 1is2m7c, 1m0matl, 1hd14mo, 1erbjno, 1jx0ug5
