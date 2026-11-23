"""Is the reused-connection failure pre-existing, and what triggers it?

Established so far:
  * the proxy emits clean HTTP/1.1 bytes (verified byte for byte)
  * a reused connection to the PROXY direct is flawless
  * a reused connection through the TUNNEL fails ~40-45% of the time
  * a fresh connection per request never fails

Two things still need answering:
  1. Does it affect GET as well? If so it predates the CalDAV-verb change
     and is a general tunnel problem, not something the change introduced.
  2. What triggers it? The proxy's response carries DUPLICATE `Date` and
     `Server` headers -- its own, plus the ones copied from upstream
     (uvicorn). RFC 7230 says a server must not send more than one Date.
     An intermediary may reasonably reject such a response.

This compares GET and REPORT, through the proxy and through the tunnel, and
counts duplicate headers in what the proxy actually returns.
"""

import subprocess
from collections import Counter

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

PROXY = "http://127.0.0.1:8080"
PUBLIC = "https://taskhub.digitalartifacts.studio"
ROUNDS = 10

REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)


def session():
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    return s


def get(s, base):
    try:
        r = s.get(base + "/radicale/brett/tasks/", timeout=45)
        return f"{r.status_code}/{len(r.content)}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL:{type(exc).__name__}"


def report(s, base):
    try:
        r = s.request(
            "REPORT",
            base + "/radicale/brett/calendar/",
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=REPORT_BODY.encode(),
            timeout=90,
        )
        return f"{r.status_code}/{len(r.content)}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL:{type(exc).__name__}"


def measure(label, base, fn, first_is_report):
    results = Counter()
    for _ in range(ROUNDS):
        s = session()
        r1 = fn(s, base)
        results["first:" + r1] += 1
        r2 = fn(s, base)
        results["second:" + r2] += 1
    print(f"\n  {label}")
    for k, v in sorted(results.items()):
        print(f"    {k:28} x{v}")
    second_fail = sum(v for k, v in results.items() if k.startswith("second:FAIL"))
    first_fail = sum(v for k, v in results.items() if k.startswith("first:FAIL"))
    print(f"    -> first-request failures={first_fail}  second-request failures={second_fail}")


print("=== GET (plain, existed before the CalDAV change) ===")
measure("GET reused, proxy direct", PROXY, get, False)
measure("GET reused, public tunnel", PUBLIC, get, False)

print("\n=== REPORT (CalDAV) ===")
measure("REPORT reused, proxy direct", PROXY, report, True)
measure("REPORT reused, public tunnel", PUBLIC, report, True)

print("\n=== DUPLICATE HEADERS THE PROXY RETURNS ===")
r = requests.get(
    PUBLIC + "/radicale/brett/tasks/",
    auth=("brett", PW),
    headers={"User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36"},
    timeout=45,
)
print(f"  status={r.status_code}")
for name in ("date", "server", "content-length", "transfer-encoding", "connection"):
    vals = r.raw.headers.get_all(name) if hasattr(r.raw.headers, "get_all") else None
    if vals:
        print(f"  {name:20} x{len(vals)} -> {vals}")
    else:
        print(f"  {name:20} (absent)")
