"""Build the consent URL for connecting a second Google account.

The connect endpoint ties its OAuth state to the browser session, so the
flow has to be started from the app itself -- a URL generated here would
carry a state the callback would reject. What this does instead is start
the flow the way the browser would and report the Google URL it produces,
so the redirect URI, the client and the requested scopes are all confirmed
before anyone clicks anything.

Redirects are not followed: the Google consent screen is the last hop, and
following it would land on a page that needs a human.

Usage:
    python3 taskhub_build_consent_url.py [slot] [base-url]
"""

import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

SLOT = int(sys.argv[1]) if len(sys.argv) > 1 else 3
BASE = (sys.argv[2] if len(sys.argv) > 2 else
        "https://taskhub.digitalartifacts.studio").rstrip("/")

SECRETS = os.path.expanduser(
    "~/.openclaw/workspace/main/.secrets/taskhub-account.json"
)
creds = json.load(open(SECRETS))

jar = http.cookiejar.CookieJar()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop at the redirect, so the Google URL is visible rather than fetched."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, newurl, headers, None)


opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(jar), NoRedirect
)


def request(path, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(BASE + path, data=body)
    if data:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, resp.headers, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read().decode("utf-8", "replace")


status, headers, body = request("/login")
print(f"  GET /login -> {status}")

status, headers, body = request(
    "/login",
    {"username": creds["web_username"], "password": creds["web_password"],
     "next": "/services/google"},
)
print(f"  POST /login -> {status}")
if "Incorrect" in body:
    print("  login failed")
    sys.exit(1)

status, headers, body = request(f"/services/google/connect/{SLOT}")
location = headers.get("Location", "")
print(f"  GET /services/google/connect/{SLOT} -> {status}")

if status in (301, 302, 303, 307, 308) and location.startswith("https://accounts.google.com"):
    parsed = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)
    print()
    print("  === Google consent URL ===")
    print(location)
    print()
    print("  client_id     :", parsed.get("client_id", ["?"])[0])
    print("  redirect_uri  :", parsed.get("redirect_uri", ["?"])[0])
    print("  scope         :", parsed.get("scope", ["?"])[0])
    print("  access_type   :", parsed.get("access_type", ["?"])[0])
    print("  prompt        :", parsed.get("prompt", ["?"])[0])
elif "not eligible" in body.lower() or "test user" in body.lower():
    print("  the app says:")
    for line in body.splitlines():
        if "eligible" in line.lower() or "test user" in line.lower():
            print("   ", line.strip()[:300])
else:
    print(f"  no Google redirect. status={status}")
    for line in body.splitlines():
        if "error" in line.lower() or "alert" in line.lower():
            print("   ", line.strip()[:300])
