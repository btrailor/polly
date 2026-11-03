# Charles Proxy Setup Guide — iOS HTTPS Traffic Interception

For extracting content from the Wisey iOS app by intercepting API traffic.

---

## Prerequisites

- Mac Studio with Charles Proxy installed
- iPhone with Wisey app and active subscription
- Both devices on the same Wi-Fi network

---

## Phase 1: Install Charles Proxy on macOS

1. **Download** from https://www.charlesproxy.com/download/
2. **Install** by dragging Charles to Applications
3. **Launch** Charles Proxy
4. **Grant privileges** when prompted — Charles needs to modify network settings
5. **Note the port**: Default is `8888`. Check Proxy → Proxy Settings → Proxies tab if unsure.

---

## Phase 2: Configure iPhone to Use Charles as Proxy

1. On your Mac, find your local IP address:
   ```
   System Preferences → Network → Wi-Fi → IP Address
   ```
   (e.g., `192.168.1.100`)

2. On your iPhone:
   ```
   Settings → Wi-Fi → Tap the ⓘ next to your network
   → Configure Proxy → Manual
   → Server: [your Mac IP]
   → Port: 8888
   → Save
   ```

3. **Verify**: Open Safari on iPhone, visit any website. You should see traffic appear in Charles.

---

## Phase 3: Install SSL Certificate on iPhone (Critical for HTTPS)

This is the #1 failure point. Without it, all HTTPS traffic stays encrypted.

1. On iPhone, open Safari and visit:
   ```
   chls.pro/ssl
   ```

2. Tap **Allow** when prompted to download the configuration profile.

3. Install the profile:
   ```
   Settings → General → VPN & Device Management
   → Tap "Charles Proxy CA"
   → Install (top right)
   → Enter passcode if required
   → Install again
   → Done
   ```

4. **Enable full trust** (iOS 10.3+ required step — most people miss this):
   ```
   Settings → General → About
   → Certificate Trust Settings (scroll to bottom)
   → Toggle Charles Proxy CA ON
   → Continue
   ```

5. **Verify**: The toggle should show green/ON. If you skip this step, HTTPS traffic will not decrypt.

---

## Phase 4: Install SSL Certificate on Mac

1. In Charles:
   ```
   Help → SSL Proxying → Install Charles Root Certificate
   ```

2. Keychain Access opens. Find "Charles Proxy CA".

3. Double-click → Trust → "When using this certificate: Always Trust"

4. Close Keychain. You may need to authenticate.

---

## Phase 5: Enable SSL Proxying

1. In Charles:
   ```
   Proxy → SSL Proxying Settings
   → Enable SSL Proxying (check the box)
   → Add
   → Host: * (wildcard — catches all HTTPS traffic)
   → Port: (leave blank)
   → OK
   ```

2. Later, once you discover Wisey's API domain, you can narrow this to just that host.

---

## Phase 6: Test with a Known App

Before trying Wisey, verify the setup works:

1. In Charles: **Proxy → Clear Session** (or ⌘K)

2. On iPhone, open Twitter, Instagram, or any app that loads content.

3. In Charles, you should see:
   - Traffic entries in the session list
   - Lock icon (🔒) showing decrypted HTTPS
   - Readable JSON/XML responses in the Overview/Response tabs

4. If you see only encrypted blobs or SSL errors, the certificate trust step failed. Go back to Phase 3, step 4.

---

## Phase 7: Intercept Wisey Traffic

1. Clear Charles session again.

2. Open the Wisey app on iPhone.

3. Navigate through the app — open courses, lessons, etc.

4. Watch Charles for API calls. Look for:
   - Domains like `api.wisey.app`, `wisey.com`, `app.wisey.io`, etc.
   - Endpoints like `/courses`, `/lessons`, `/modules`, `/api/v1/...`
   - JSON responses containing lesson text, titles, metadata

5. Inspect responses:
   - Select a request → Overview tab → Response
   - Look for structured data (JSON arrays of courses, lesson objects with text content)

6. **Document findings** — note API base URL, endpoints, auth mechanism, response format.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| No traffic in Charles | Proxy not set correctly, different network | Check iPhone proxy settings, ensure same Wi-Fi |
| Encrypted blobs only | Certificate not trusted | Re-do Phase 3, step 4 (Trust Settings) |
| SSL handshake failures for Wisey only | Certificate pinning | Wisey pins certs — Charles won't work. Need alternative extraction method |
| Some apps work, Wisey doesn't | App-level pinning | Try checking if there's a web version instead |
| iPhone apps load slowly | Charles inspecting all traffic | Narrow SSL Proxying to Wisey domain only |
| "Could not connect" errors | Charles not running | Launch Charles before using iPhone |

---

## Certificate Pinning Detection

If Wisey uses certificate pinning:
- You'll see SSL handshake failures specifically for Wisey domains
- Other apps will still work fine
- This is a security feature — difficult to bypass without jailbreaking

**If pinned**: Fallback to screen recording + OCR, or check for a web version.

---

## Cleanup When Done

1. Disable proxy on iPhone:
   ```
   Settings → Wi-Fi → ⓘ → Configure Proxy → Off
   ```

2. Remove Charles certificate profile:
   ```
   Settings → General → VPN & Device Management
   → Charles Proxy CA → Remove Profile
   ```

3. Disable certificate trust:
   ```
   Settings → General → About → Certificate Trust Settings
   → Toggle Charles Proxy CA OFF
   ```

4. On Mac, optionally remove Charles root certificate from Keychain.

---

## macOS Network Considerations

- **Firewall**: macOS firewall shouldn't block Charles, but if issues arise, check Security & Privacy → Firewall settings.
- **VPN**: If either device uses a VPN, traffic may bypass the proxy. Disable VPN during capture.
- **Corporate networks**: Some enterprise networks block proxy configurations. Use a personal/home network.
- **iOS Private Wi-Fi Address**: This shouldn't affect proxy setup, but if you see intermittent issues, try disabling it for your network (Wi-Fi → ⓘ → Private Wi-Fi Address → Off).

---

## Quick Checklist

- [ ] Charles installed and running on Mac
- [ ] Mac IP address identified
- [ ] iPhone proxy configured (Manual, Mac IP, port 8888)
- [ ] Safari traffic visible in Charles
- [ ] Charles SSL certificate downloaded on iPhone
- [ ] Certificate profile installed (VPN & Device Management)
- [ ] **Certificate Trust Settings enabled** (most critical)
- [ ] Mac root certificate trusted in Keychain
- [ ] SSL Proxying enabled with wildcard host `*`
- [ ] Test app (Twitter/Instagram) shows decrypted HTTPS
- [ ] Wisey app opened and traffic captured
- [ ] API endpoints documented
- [ ] Cleanup performed after extraction

---

## Next Steps After Setup

Once you can see Wisey's API traffic:
1. Document the API base URL and endpoints
2. Capture sample responses to understand the data structure
3. We'll build an automated extraction script
4. Execute extraction and ingest into vault using the Bloom Pipeline

---

*Created: 2026-06-08*
