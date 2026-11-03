# Obsidian Self-hosted LiveSync — One-Directional Sync Research

**Date:** 2026-08-17
**Problem:** LiveSync syncs NAS vault → iPhone (fetch works), but notes created on iPhone do NOT sync back to CouchDB/NAS (push fails).

---

## TL;DR — Most Likely Causes & Recommended Fixes

Based on community reports and official docs, the top causes for one-directional sync (server→mobile works, mobile→server fails) are, in order of likelihood:

1. **Sync Mode is not set to "LiveSync"** — May be set to "On Events" or "Periodic" which may not trigger on mobile properly. **Fix: Set Sync Mode to "LiveSync" on ALL devices.**
2. **HTTP (not HTTPS) CouchDB URL on iOS** — iOS 17+ blocks plain HTTP requests from apps. Sync may appear to work for read/fetch but writes/pushes fail silently with "Failed to fetch". **Fix: Set up HTTPS reverse proxy with valid certificate.**
3. **CORS misconfiguration** — CouchDB CORS must allow `capacitor://localhost` (iOS) and `http://localhost` (Android) origins. **Fix: Configure CORS or use "Use Internal API" workaround.**
4. **iOS background app suspension** — iOS kills suspended apps within ~30 seconds. If Obsidian isn't in foreground when sync tries to push, it fails. **Fix: Keep Obsidian open during sync; enable Background App Refresh.**
5. **"Always overwrite with newer file" + timezone mismatch** — If enabled (BETA), timezone differences can make mobile edits appear "older" than server copies. **Fix: Disable this BETA setting; use default conflict resolution.**

---

## 1. Sync Mode Settings (Key Finding)

**Source:** [Official settings docs](https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/settings.md) — §4 Sync Settings

LiveSync has three sync modes controlled by `syncMode` setting:

| Mode | Key | Behavior |
|------|-----|----------|
| **LiveSync** | `LIVESYNC` | Real-time, continuous, bidirectional sync. Requires CouchDB or P2P. **NOT supported with S3/Object Storage.** |
| **Periodic Sync** | `PERIODIC` | Syncs at regular intervals (configurable via `periodicReplicationInterval`). |
| **On Events** | `ONEVENTS` | Syncs on specific events (save, file open, startup) configured via toggles. |

### Critical settings under Sync Mode:

- **`syncOnSave`** — Starts sync when a file is saved
- **`syncOnEditorSave`** — Sync when saving in editor
- **`syncOnFileOpen`** — Force sync when file opened
- **`syncOnStart`** — Auto sync all files on Obsidian launch
- **`keepReplicationActiveInBackground`** — Desktop only; keeps replication running when app is in background. **Not available on mobile.**
- **`allowSleepDuringSynchronisation`** — Allow OS to sleep during finite sync operations

### Sub-event toggles for "On Events" mode:
If using "On Events" mode, these must ALL be enabled for reliable push:
- Sync on Save
- Sync on Editor Save
- Sync on File Open
- Sync on Startup

**Key insight:** If Sync Mode is set to "On Events" but the event toggles are not all enabled, or if it's set to "Periodic" with a long interval, changes on mobile may not push back promptly. **"LiveSync" mode is the recommended setting for bidirectional real-time sync.**

### How to check/change:
1. Open Obsidian Settings → Self-hosted LiveSync
2. Go to **Sync Settings** → **Synchronisation Method** → **Sync Mode**
3. Ensure it's set to **"LiveSync"** on ALL devices (both NAS desktop and iPhone)
4. Click **Apply** after selecting the preset

---

## 2. iOS HTTP/HTTPS Restriction (Major Known Issue)

**GitHub Issue #385:** [Not working on mobile](https://github.com/vrtmrz/obsidian-livesync/issues/385)
**Blog post:** [Trevor Elwell's HTTPS fix](https://trevorelwell.me/obsidian-livesync-self-hosted-https-issue/)

### The Problem:
- iOS 17+ increasingly enforces HTTPS for app network requests
- Obsidian mobile (built on Capacitor) is affected
- Plain HTTP connections to CouchDB may **partially work** (reads/fetch can succeed) but **writes/push fail** with "Failed to fetch" or "Load failed" errors
- Self-signed certificates are also not supported on mobile

### The Fix:
1. Set up a **reverse proxy** (Nginx, Apache, or Caddy) in front of CouchDB
2. Obtain a **valid SSL certificate** (Let's Encrypt or similar)
3. Configure a **domain name** pointing to your CouchDB server
4. Change the LiveSync remote URL on ALL devices to `https://your-domain.com:5984/yourdb`

**Apache example:**
```apache
<VirtualHost *:443>
    ServerName couchdb.yourdomain.com
    ProxyPreserveHost On
    ProxyPass /livesync http://192.168.1.100:5984/livesync/
    ProxyPassReverse /livesync http://192.168.1.100:5984/livesync/
</VirtualHost>
```

**Caddy example (handles TLS automatically):**
```
couchdb.yourdomain.com {
    reverse_proxy couchdb:5984
    tls {
        dns cloudflare {env.CLOUDFLARE_API_TOKEN}
    }
}
```

### Important note from the troubleshooting docs:
> "On mobile, use HTTPS with a certificate trusted by the operating system. Plain HTTP and self-signed certificates are not supported."

---

## 3. CORS Configuration (Common Mobile Blocker)

**Sources:** [Troubleshooting docs](https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/troubleshooting.md), [Kirillov blog followup](https://blog.kirillov.cc/posts/obsidian-livesync-followup/)

### The Problem:
CouchDB CORS must allow requests from Obsidian's mobile origins. The origins differ by platform:

| Platform | Origin Header |
|----------|---------------|
| Desktop | `app://obsidian.md` |
| iOS | `capacitor://localhost` |
| Android | `http://localhost` |

If CORS only allows `app://obsidian.md` (desktop), mobile devices will fail to connect/push.

### The Fix:

**Option A — Configure CouchDB CORS:**
```
cors:
  origins: app://obsidian.md, capacitor://localhost, http://localhost
  credentials: true
  methods: GET, POST, PUT, DELETE, OPTIONS
  headers: Content-Type, Authorization
```

**Option B — Use "Use Internal API" workaround:**
- In LiveSync settings → Remote Configuration → enable **"Use Internal API"** (labeled `useRequestAPI`)
- This routes requests through Obsidian's internal request API, bypassing CORS
- Only use with a trusted server (sends credentials through Obsidian's API)

**Option C — Reverse proxy handles CORS (recommended):**
Disable CORS in CouchDB and let the reverse proxy (Caddy/Nginx) handle all CORS headers. This avoids duplicate origin header issues.

---

## 4. iOS Background Sync Limitations

**Sources:** [Obsidian Forum discussion](https://forum.obsidian.md/t/make-obsidian-sync-work-in-background-on-mobile/25906), [Obsidian Forum — prevent closing while syncing](https://forum.obsidian.md/t/prevent-closing-obsidian-if-it-is-currently-syncing-or-keep-syncing-in-the-background/46589)

### The Problem:
- iOS suspends background apps within ~30 seconds
- Obsidian mobile is built on Capacitor (web-based), which Apple restricts further for background tasks
- If Obsidian is not in the foreground when LiveSync tries to push changes, the push may be interrupted or never start
- Force-quitting Obsidian from the app switcher prevents any background sync

### Mitigations:
1. **Enable Background App Refresh** for Obsidian: iOS Settings → General → Background App Refresh → enable for Obsidian
2. **Don't force-quit** Obsidian from app switcher
3. **Keep Obsidian open** in foreground when expecting sync to complete
4. **Open Obsidian regularly** — iOS learns your usage patterns and gives more background time to frequently-used apps
5. The `keepReplicationActiveInBackground` setting is **desktop only** and has no effect on iOS

### Key insight:
If notes created on iPhone aren't syncing back, try creating a note **while Obsidian is in the foreground** and wait for the sync indicator to complete before switching apps. If the sync works in foreground but not background, this is the cause.

---

## 5. "Always Overwrite with Newer File" — Timezone Conflict

**GitHub Issue #241:** [Sync only works in 1 direction](https://github.com/vrtmrz/obsidian-livesync/issues/241)
**Settings docs:** Setting key `resolveConflictsByNewerFile` — labeled "(BETA) Always overwrite with a newer file"

### The Problem:
- This BETA setting resolves conflicts by comparing file modification times
- If devices are in different timezones (or have incorrect system clocks), a newer mobile edit can be considered "older" than the server copy
- Result: mobile changes get silently overwritten by the server version — appears as one-way sync

### The Fix:
1. **Disable** "Always overwrite with a newer file" in LiveSync settings → Conflict Resolution
2. Use the **default conflict resolution** (automatic merge for Markdown, create conflict files for others)
3. Ensure all devices have **correct system time** (auto-sync from NTP)

---

## 6. Initial Setup / Rebuild Issues

**GitHub Issue #782:** [Self-hosted LiveSync stopped working, files not syncing after reset](https://github.com/vrtmrz/obsidian-livesync/issues/782)

### The Problem:
After resetting LiveSync, mobile devices may show "zero documents" and "zero update sequences" — no files transferred despite pending uploads on the primary device.

### The Fix:
- On the **primary/server device**: Run "Rebuild everything → **Send to remote**"
- On **secondary/mobile devices**: Run "Rebuild everything → **Fetch from remote**"
- LiveSync does NOT auto-pull on new/reset devices — you must explicitly initiate the fetch
- Sync devices **one at a time** — let each device complete before starting the next

---

## 7. Other Potential Causes

### Plugin Version Mismatch
- All devices must run the **same plugin version**
- After updating, disable LiveSync first, back up vaults, update all devices, then re-enable

### CouchDB System Databases Missing
- CouchDB requires `_users`, `_replicator`, `_global_changes` system databases
- If these don't exist, replication may fail silently
- Create them: `curl -X PUT https://user:pass@host:5984/_users` (repeat for each)

### E2EE Passphrase Mismatch
- If end-to-end encryption is enabled, the passphrase must be **identical** on all devices
- Changing the passphrase requires rebuilding databases

### Configuration Mismatch Dialogue
- LiveSync pauses sync when local and remote settings differ (encryption, path obfuscation, case handling)
- Check for and resolve any configuration mismatch dialogue in the plugin

### File Size / Extension Filters
- Check `syncMaxSizeInMB` setting — files over this limit are skipped
- Check Obsidian's "Detect all file extensions" setting
- Check LiveSync selector regex patterns and ignore files

---

## 8. Recommended Troubleshooting Steps for Brett's Specific Issue

Given the symptom: **NAS → iPhone sync works, but iPhone → NAS sync does not**:

### Step 1: Check Sync Mode
- On **both** Mac (NAS desktop) and iPhone, verify Sync Mode is set to **"LiveSync"** (not "Periodic" or "On Events")
- If it's "On Events", ensure `syncOnSave`, `syncOnEditorSave`, `syncOnStartup` are all enabled

### Step 2: Check HTTPS
- Is the CouchDB URL using `http://` or `https://`?
- If `http://`, this is likely the primary issue on iOS — set up HTTPS reverse proxy
- Even if fetch works over HTTP, push may fail due to iOS write restrictions

### Step 3: Check CORS
- Verify CouchDB CORS allows `capacitor://localhost` (iOS origin)
- If unsure, try enabling **"Use Internal API"** in LiveSync remote config as a workaround

### Step 4: Test with Foreground Sync
- Create a test note on iPhone while Obsidian is in the foreground
- Watch the sync status indicator — does it show "syncing"?
- Wait for it to complete before switching apps
- Check if the note appears on NAS

### Step 5: Check for "Always Overwrite with Newer File"
- Ensure this BETA setting is **disabled** in Conflict Resolution settings

### Step 6: Check Logs
- On iPhone: Open LiveSync settings → Show Log
- Look for "Failed to fetch", CORS errors, or "Could not connect" messages
- The **first error** is the most important (not the final summary)

### Step 7: Rebuild if Necessary
- On NAS: "Rebuild everything → Send to remote"
- On iPhone: "Rebuild everything → Fetch from remote"
- Let each complete fully before using the other device

---

## 9. GitHub Issues Reference

| Issue # | Title | Relevance |
|---------|-------|-----------|
| [#385](https://github.com/vrtmrz/obsidian-livesync/issues/385) | Not working on mobile | HTTPS requirement on iOS; CORS fixes |
| [#241](https://github.com/vrtmrz/obsidian-livesync/issues/241) | Sync only works in 1 direction | Timezone/conflict resolution causing one-way sync |
| [#472](https://github.com/vrtmrz/obsidian-livesync/issues/472) | Trouble actually syncing | Files disappearing, sync inconsistencies |
| [#578](https://github.com/vrtmrz/obsidian-livesync/issues/578) | Mobile sync issues | iOS-specific sync failures |
| [#660](https://github.com/vrtmrz/obsidian-livesync/issues/660) | Connectivity issues | Mobile can't connect even on same network |
| [#782](https://github.com/vrtmrz/obsidian-livesync/issues/782) | Stopped working after reset | Zero documents after reset; settings not persisted |
| [#752](https://github.com/vrtmrz/obsidian-livesync/issues/752) | Plugin fails to load on Android 15 | Platform-specific plugin loading failure |

---

## 10. Community Resources

- [Official troubleshooting docs](https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/troubleshooting.md)
- [Official settings docs](https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/settings.md)
- [Trevor Elwell — HTTPS fix blog post](https://trevorelwell.me/obsidian-livesync-self-hosted-https-issue/)
- [Kirillov — LiveSync followup with CORS/Caddy fixes](https://blog.kirillov.cc/posts/obsidian-livesync-followup/)
- [Reddit — LiveSync help thread](https://www.reddit.com/r/ObsidianMD/comments/1fihvvu/a_little_help_explanations_required_for_self/)
- [Obsidian Forum — Background sync on mobile](https://forum.obsidian.md/t/make-obsidian-sync-work-in-background-on-mobile/25906)
- [Obsidian Forum — vrtmrz debugging guide](https://forum.obsidian.md/t/self-hosted-livesync-ex-obsidian-livesync-released/26673/30)

---

## Summary of Key Answers

**What settings control sync direction?**
→ Sync Mode (`syncMode`): "LiveSync" is bidirectional. "Periodic" and "On Events" can also be bidirectional but depend on interval/event triggers. No setting makes sync explicitly one-directional — one-way sync is always a bug/misconfiguration.

**Is there a known issue with iOS not pushing changes back?**
→ Yes. iOS 17+ blocks HTTP (non-HTTPS) requests. Fetches may partially succeed but pushes fail. Also, iOS suspends background apps, killing in-progress syncs.

**Does "LiveSync" mode need to be explicitly enabled?**
→ Yes. It may not be the default. Check Sync Settings → Synchronisation Method → Sync Mode on ALL devices.

**Are there CouchDB settings that cause one-directional sync?**
→ CORS misconfiguration (missing mobile origins) and missing system databases (`_users`, `_replicator`). Also, HTTPS is effectively required for iOS.

**What's the recommended fix?**
→ (1) Set Sync Mode to "LiveSync" on all devices. (2) Set up HTTPS reverse proxy for CouchDB. (3) Configure CORS for mobile origins or use "Use Internal API". (4) Disable "Always overwrite with newer file" BETA. (5) Test with Obsidian in foreground on iOS.