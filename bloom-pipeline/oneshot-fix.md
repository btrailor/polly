# LiveSync OneShot pullOnly Investigation

**Date:** 2026-08-17
**Problem:** iPhone LiveSync logs show every sync cycle as "OneShot Sync begin... (pullOnly)". Notes created on the phone never push to CouchDB. Sync mode is set to "LiveSync".

---

## TL;DR — Root Cause

**There is no setting that controls OneShot pullOnly direction. It is not a user-facing setting at all.** "OneShot (pullOnly)" is an internal pre-step that LiveSync runs before the real replication. The reason notes never push is almost certainly **iOS blocking HTTP push operations** while allowing HTTP pull. The fix is to switch the CouchDB URL from `http://` to `https://` on the iPhone.

---

## Key Finding: "OneShot" Is Internal, Not a Setting

The LiveSync settings UI has **no "OneShot" or "pullOnly" toggle**. The `syncMode` setting (found in Settings → Self-hosted LiveSync → 🔄 Sync Settings → Synchronisation Method → Sync Mode) has only three options:

| Mode | Setting key | Description |
|------|------------|-------------|
| **LiveSync** | `LIVESYNC` | Real-time, continuous, bidirectional sync (requires CouchDB or P2P) |
| **Periodic Sync** | `PERIODIC` | Sync at regular intervals |
| **On Events** | `ONEVENTS` | Sync triggered by save/open/startup events |

**Source:** `docs/settings.md` — [raw.githubusercontent.com/vrtmrz/obsidian-livesync/main/docs/settings.md](https://raw.githubusercontent.com/vrtmrz/obsidian-livesync/main/docs/settings.md)

"OneShot Sync begin... (pullOnly)" is an **internal log message** from the plugin's replication engine. It runs as a pre-step during startup/reconnection to quickly fetch remote changes before engaging the continuous LiveSync replication. It is not a mode you can configure.

**If the OneShot pre-step runs but the actual LiveSync (bidirectional) replication never engages**, that's the real problem — and on iPhone, the most common cause is HTTP being blocked for push by iOS.

---

## The Real Issue: iOS Requires HTTPS for Push

### Evidence

1. **Official troubleshooting doc** (`docs/troubleshooting.md`):
   > "On mobile, use HTTPS with a certificate trusted by the operating system. Plain HTTP and self-signed certificates are not supported."

2. **GitHub issue #385** — "not working on mobile":
   Users reported that mobile sync (especially push) stopped working over HTTP. The Obsidian dev confirmed iOS now blocks HTTP requests. Apple has been pushing apps toward HTTPS-only.
   URL: https://github.com/vrtmrz/obsidian-livesync/issues/385

3. **Blog post by Trevor Elwell** (March 2024):
   Documents the exact same symptom — notes not syncing from mobile to desktop. Fixed by setting up HTTPS reverse proxy for CouchDB.
   URL: https://trevorelwell.me/obsidian-livesync-self-hosted-https-issue/

4. **GitHub issue #847** — push not working:
   User reports: "writes to the local IndexedDB but fails to push documents to CouchDB, with 'Replication activated' appearing in the logs but no outgoing HTTP requests for pushing data." Pull works (↑ 0 ↓ 386), push stays at zero.
   URL: https://github.com/vrtmrz/obsidian-livesync/issues/847

### Why Pull Works but Push Fails on HTTP

iOS (since approximately iOS 17 / Obsidian 1.5.7) blocks outbound HTTP write requests in the Obsidian WebView (Capacitor). Read requests (GET) may still succeed because they're treated as safer, but PUT/POST operations (which CouchDB replication uses for push) are blocked by the OS-level App Transport Security (ATS) policy.

This means:
- **Pull (↓):** CouchDB replication _changes feed (GET request) works over HTTP → pull succeeds
- **Push (↑):** CouchDB replication bulk_docs (POST request) blocked by ATS → push silently fails
- The OneShot pre-step logs "pullOnly" because that's the only direction that actually works

---

## Step-by-Step Fix

### Step 1: Check your current CouchDB URL on the iPhone

In Obsidian on iPhone:
1. Open Settings → Community plugins → Self-hosted LiveSync
2. Go to 🛰️ Remote Configuration → Connection settings
3. Look at the Server URI

If it starts with `http://` — **this is the problem.** iOS blocks push over HTTP.

### Step 2: Set up HTTPS for CouchDB

You need a reverse proxy with a valid TLS certificate in front of CouchDB. Options:

**Option A: Reverse proxy with Let's Encrypt (recommended)**
1. Get a domain name (or subdomain) pointing to your CouchDB server
2. Set up Nginx or Apache as a reverse proxy:
   ```
   # Nginx example
   server {
       listen 443 ssl;
       server_name couchdb.yourdomain.com;
       ssl_certificate /path/to/cert.pem;
       ssl_certificate_key /path/to/key.pem;

       location / {
           proxy_pass http://127.0.0.1:5984;
           proxy_set_header Host $host;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto https;
       }
   }
   ```
3. Get a certificate with certbot: `sudo certbot --nginx -d couchdb.yourdomain.com`

**Option B: Tailscale + MagicDNS (if you don't want a public domain)**
Tailscale provides automatic HTTPS for internal services. See Tailscale Serve documentation.

**Option C: Self-signed certificate (NOT recommended for iOS)**
The troubleshooting doc explicitly says self-signed certificates are not supported on mobile. Use a proper CA-signed certificate.

### Step 3: Update the CouchDB URL on the iPhone

1. In LiveSync settings on iPhone → 🛰️ Remote Configuration → Connection settings → Configure
2. Change the URI from `http://YOUR_NAS_IP:5984` to `https://couchdb.yourdomain.com`
3. Tap "Test connection and save"
4. Restart Obsidian on iPhone (force-quit and reopen)

### Step 4: Verify push is working

1. Create a test note on the iPhone
2. Open LiveSync → Show log
3. Look for:
   - "Replication activated" (not just "OneShot Sync begin")
   - Push counter ↑ should be > 0
   - No "TypeError: Load failed" errors
4. Check that the test note appears on your desktop/Mac

### Step 5: Also verify on all other devices

Update the CouchDB URL to HTTPS on **every device** — desktop too. Even if desktop works over HTTP, keeping it on HTTP is fragile and can cause partial sync states.

---

## Other Possible Causes (if HTTPS is already in place)

If your CouchDB URL is already `https://` and push still doesn't work, check these in order:

### A. CORS Configuration

CouchDB CORS must include the Obsidian mobile origin:
```ini
[cors]
origins = app://obsidian.md,capacitor://localhost,http://localhost
credentials = true
headers = accept, authorization, content-type, origin, referer
methods = GET, PUT, POST, HEAD, DELETE
max_age = 3600
```

**Setting location:** CouchDB configuration (`local.ini`), NOT in the LiveSync plugin UI.
**Key:** `couchDB_CustomHeaders` in LiveSync settings if you need custom headers.

### B. "Use Internal API" setting

- **Setting name:** "Use Request API to avoid inevitable CORS problem"
- **Setting key:** `useRequestAPI`
- **Location:** Settings → 🛰️ Remote Configuration → CouchDB → Use Internal API
- This routes requests through Obsidian's internal request API to bypass CORS
- Enable ONLY if you trust the server (it sends credentials through Obsidian's API)
- This can sometimes fix push when CORS is misconfigured

### C. Configuration Mismatch Dialogue

LiveSync pauses synchronisation when local and remote settings differ (encryption, path obfuscation, etc.). Check for a persistent Notice about a configuration mismatch. If present, resolve it before sync will resume.

### D. Check for "Replication activated" in logs

If you see "OneShot Sync begin... (pullOnly)" followed by "Replication activated" — the OneShot is just the pre-step and real bidirectional sync IS running. If you never see "Replication activated", the continuous sync engine isn't starting, which points to a connection/ATS issue.

### E. Authentication / Passphrase issues

- **E2EE Passphrase** (`passphrase` setting): If wrong, pull may partially work (metadata) but push of encrypted chunks will fail. The passphrase must match across all devices.
- **CouchDB credentials** (`couchDB_USER`, `couchDB_PASSWORD`): If the user lacks write permissions, pull works but push fails. Check CouchDB's `_security` document for the database.

### F. Run "Detect and Fix CouchDB Issues"

In LiveSync settings → Hatch → or via the setup dialogue. This checks server requirements and can auto-fix CORS, authentication, and other server-side issues.

---

## Summary of Exact Setting Names

| What | Setting Key | UI Location |
|------|------------|-------------|
| Sync Mode | `syncMode` | 🔄 Sync Settings → Synchronisation Method → Sync Mode |
| CouchDB URL | `couchDB_URI` | 🛰️ Remote Configuration → Connection settings → Configure → Server URI |
| Use Internal API | `useRequestAPI` | 🛰️ Remote Configuration → CouchDB → Use Internal API |
| E2EE Passphrase | `passphrase` | 🛰️ Remote Configuration → Privacy & Encryption → Passphrase |
| Custom Headers | `couchDB_CustomHeaders` | 🛰️ Remote Configuration → CouchDB → Custom Headers |
| Verbose Log | `showVerboseLog` | ⚙️ General Settings → Logging → Verbose Log |
| Write Logs to File | `writeLogToTheFile` | 🧰 Hatch → Write logs into the file |

**There is no "OneShot direction" or "push mode" setting.** OneShot is internal behavior, not user-configurable.

---

## References

- LiveSync troubleshooting docs: https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/troubleshooting.md
- LiveSync settings docs: https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/settings.md
- LiveSync quick setup docs: https://github.com/vrtmrz/obsidian-livesync/blob/main/docs/quick_setup.md
- GitHub issue #385 (mobile HTTP not working): https://github.com/vrtmrz/obsidian-livesync/issues/385
- GitHub issue #847 (push not working, pull works): https://github.com/vrtmrz/obsidian-livesync/issues/847
- Trevor Elwell's blog post (HTTPS fix): https://trevorelwell.me/obsidian-livesync-self-hosted-https-issue/
- Obsidian forum discussion (iOS 17 HTTP blocking): https://forum.obsidian.md/t/bug-ios-17-and-obsidian-1-5-7-cannot-send-http-request-now/77508/11