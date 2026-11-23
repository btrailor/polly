"""Trigger one Task Hub sync through the app's own HTTP endpoints.

Going through the web app rather than calling the engine directly matters:
the scheduler holds a single-run lock, and only the web path takes it. A
direct call would race the fifteen-minute scheduled pass.

Logs in over the local proxy, posts to the sync route, then polls the
status endpoint until the run finishes, reporting the outcome.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

BASE = os.environ.get("TASKHUB_BASE", "http://localhost:8080")
SECRETS = os.path.expanduser(
    "~/.openclaw/workspace/main/.secrets/taskhub-account.json"
)

creds = json.load(open(SECRETS))
USER = creds["web_username"]
PASSWORD = creds["web_password"]

jar = CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def get(path):
    req = urllib.request.Request(BASE + path)
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def post(path, fields):
    body = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(BASE + path, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with opener.open(req, timeout=120) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


# --- log in -------------------------------------------------------------
status, body = get("/login")
print(f"  GET /login -> {status}")
status, body = post("/login", {"username": USER, "password": PASSWORD, "next": "/sync"})
print(f"  POST /login -> {status}")
if status != 200 or "login" in body.lower()[:2000] and "incorrect" in body.lower():
    print("  login appears to have failed")
    sys.exit(1)

# --- start the sync ----------------------------------------------------
status, body = post("/sync/run", {})
print(f"  POST /sync/run -> {status}")
print(f"  {body[:300]}")

# --- watch it -----------------------------------------------------------
deadline = time.time() + 60 * 25
last = None
while time.time() < deadline:
    status, body = get("/sync/status")
    if status != 200:
        print(f"  GET /sync/status -> {status}")
        time.sleep(5)
        continue
    data = json.loads(body)
    run = data.get("run")
    if run:
        marker = (run["id"], run["outcome"], run["pulled"], run["pushed"], run["errors"])
        if marker != last:
            last = marker
            print(f"  run {run['id']}: outcome={run['outcome']} "
                  f"pulled={run['pulled']} pushed={run['pushed']} "
                  f"skipped={run['skipped']} errors={run['errors']}")
    if not data.get("running") and run and run.get("outcome") not in (None, "running"):
        print()
        print(f"  finished: outcome={run['outcome']} pulled={run['pulled']} "
              f"pushed={run['pushed']} skipped={run['skipped']} errors={run['errors']}")
        break
    time.sleep(5)
else:
    print("  timed out waiting for the sync")
