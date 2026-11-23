"""How reliable is a REUSED connection through the Cloudflare tunnel, with
the query the plugin actually sends?

The raw test showed the proxy direct is flawless on a reused connection
while the public hostname intermittently drops the connection on a 700 KB
REPORT. But that REPORT was UNFILTERED -- every event ever.

The plugin sends a TIME-RANGE filtered query (src/tasks.ts eventQuery), so
its responses are far smaller. This measures the real workload:

  * the plugin's filtered query, repeated on one connection
  * the unfiltered query, repeated on one connection (for contrast)
  * a fresh connection per request (the fallback that always works)

through the public hostname, with the tunnel's error log read afterwards.
"""

import subprocess
import time
from datetime import datetime, timedelta, timezone

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

BASE = "https://taskhub.digitalartifacts.studio"
UA = {"User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36"}


def stamp(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%SZ")


def filtered_query() -> str:
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=30)
    end = now + timedelta(days=120)
    return (
        '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
        'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
        "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
        f'<C:comp-filter name="VEVENT"><C:time-range start="{stamp(start)}" '
        f'end="{stamp(end)}"/></C:comp-filter></C:comp-filter></C:filter>'
        "</C:calendar-query>"
    )


UNFILTERED = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)


def session():
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers.update(UA)
    return s


def report(s, body):
    try:
        r = s.request(
            "REPORT",
            f"{BASE}/radicale/brett/calendar/",
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=body.encode(),
            timeout=90,
        )
        return f"{r.status_code} {len(r.content):>7}B"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL {type(exc).__name__}"


print("=== A. plugin-style FILTERED query, ONE connection reused (8x) ===")
s = session()
ok = fail = 0
for i in range(8):
    res = report(s, filtered_query())
    if "FAIL" in res:
        fail += 1
    else:
        ok += 1
    print(f"  run {i + 1}: {res}")
print(f"  --> ok={ok} fail={fail}")

print("\n=== B. UNFILTERED query, ONE connection reused (6x) ===")
s = session()
ok = fail = 0
for i in range(6):
    res = report(s, UNFILTERED)
    if "FAIL" in res:
        fail += 1
    else:
        ok += 1
    print(f"  run {i + 1}: {res}")
print(f"  --> ok={ok} fail={fail}")

print("\n=== C. FRESH connection per request, filtered (6x) ===")
ok = fail = 0
for i in range(6):
    res = report(session(), filtered_query())
    if "FAIL" in res:
        fail += 1
    else:
        ok += 1
    print(f"  run {i + 1}: {res}")
print(f"  --> ok={ok} fail={fail}")
