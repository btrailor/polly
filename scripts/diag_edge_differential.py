"""Differential test: does the OTHER hostname on the SAME tunnel fail too?

The failure is invisible to both cloudflared and the proxy -- the proxy logs
a successful response, the tunnel logs nothing, and the CLIENT sees the
connection closed with no response. So the drop is happening at Cloudflare's
edge, on the client-facing side of the tunnel.

This tunnel serves two hostnames:

  taskhub.digitalartifacts.studio      -> the Task Hub app (via the proxy)
  taskhub-site.digitalartifacts.studio -> a plain static file server

If the landing site fails the same way on a reused connection, the fault is
in the tunnel or the edge, and is not about Task Hub at all. If the landing
site is fine, the fault is specific to what the Task Hub origin returns.

Also tested: the same Task Hub URL forced over HTTP/1.1 rather than whatever
the client negotiates, to see whether the protocol version matters.
"""

import subprocess

import requests

BASE_TASKHUB = "https://taskhub.digitalartifacts.studio"
BASE_SITE = "https://taskhub-site.digitalartifacts.studio"
ROUNDS = 10


def reused(url: str) -> tuple[str, str]:
    """Two GETs on ONE session. Returns (first, second)."""
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        r1 = s.get(url, timeout=45)
        first = f"{r1.status_code}/{len(r1.content)}B"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL:{type(exc).__name__}", "-"
    try:
        r2 = s.get(url, timeout=45)
        second = f"{r2.status_code}/{len(r2.content)}B"
    except Exception as exc:  # noqa: BLE001
        second = f"FAIL:{type(exc).__name__}"
    return first, second


def trial(label: str, url: str) -> tuple[int, int]:
    ok = fail = 0
    for _ in range(ROUNDS):
        _, second = reused(url)
        if "FAIL" in second:
            fail += 1
        else:
            ok += 1
    print(f"  {label:52} second-request: ok={ok} fail={fail}")
    return ok, fail


print("=== SAME TUNNEL, DIFFERENT ORIGIN SERVICE ===")
trial("taskhub-site (plain static server, no auth)", BASE_SITE + "/")
trial("taskhub (Task Hub app, via the proxy)", BASE_TASKHUB + "/login")

print("\n=== TASK HUB with the CalDAV path ===")
pw = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()


def reused_auth(url: str) -> str:
    s = requests.Session()
    s.auth = ("brett", pw)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        s.get(url, timeout=45)
    except Exception as exc:  # noqa: BLE001
        return f"first-FAIL:{type(exc).__name__}"
    try:
        r = s.get(url, timeout=45)
        return f"{r.status_code}/{len(r.content)}B"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL:{type(exc).__name__}"


for label, url in [
    ("radicale tasks ics (text/calendar)", f"{BASE_TASKHUB}/radicale/brett/tasks/"),
    ("radicale discovery (text/xml)", f"{BASE_TASKHUB}/radicale/brett/"),
]:
    ok = fail = 0
    for _ in range(ROUNDS):
        res = reused_auth(url)
        if "FAIL" in res:
            fail += 1
        else:
            ok += 1
    print(f"  {label:52} second-request: ok={ok} fail={fail}")

print("\n=== HTTP/1.1 forced (no ALPN negotiation) ===")
for label, url in [
    ("taskhub /login over HTTP/1.1", f"{BASE_TASKHUB}/login"),
    ("taskhub-site / over HTTP/1.1", f"{BASE_SITE}/"),
]:
    ok = fail = 0
    for _ in range(ROUNDS):
        r = subprocess.run(
            [
                "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                "--http1.1", "-m", "40",
                url, url,
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        # curl prints one code per request; a failure shows as 000
        codes = [c for c in r.stdout.split() if c]
        if codes and all(c != "000" for c in codes) and len(codes) >= 2:
            ok += 1
        else:
            fail += 1
    print(f"  {label:52} both-requests-ok={ok} fail={fail}")
