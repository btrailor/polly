"""The plugin's REAL load pattern: parallel requests.

`listEvents` in the plugin maps over `config.calendarUrls` and fires the
REPORTs in parallel (Promise.allSettled). So the tablet's load pattern is
several large REPORTs at once -- not one at a time.

This tests that pattern through both paths:
  A. parallel REPORTs straight at the proxy (no tunnel)
  B. parallel REPORTs through the tunnel
  C. the same, sequential, through the tunnel

Parallelism is exactly what would expose a poisoned pooled connection or a
concurrency bug in the proxy's threading.
"""

import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

PUBLIC = "https://taskhub.digitalartifacts.studio"
PROXY = "http://127.0.0.1:8080"
HOST = "taskhub.digitalartifacts.studio"

VEVENTS = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)
PATHS = [
    "/radicale/brett/calendar/",
    "/radicale/brett/work/",
    "/radicale/brett/calendar/",
    "/radicale/brett/work/",
]

HDRS = {
    "Authorization": "Basic " + __import__("base64").b64encode(f"brett:{PW}".encode()).decode(),
    "Depth": "1",
    "Content-Type": "application/xml; charset=utf-8",
    "User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36",
}

ROUNDS = 6


def one(base, path, use_host):
    headers = dict(HDRS)
    if use_host:
        headers["Host"] = HOST
    s = requests.Session()
    s.trust_env = False
    try:
        r = s.request(
            "REPORT",
            base + path,
            headers=headers,
            data=VEVENTS.encode(),
            timeout=90,
        )
        return r.status_code, r.text.count("BEGIN:VEVENT")
    except Exception as exc:  # noqa: BLE001
        return type(exc).__name__, 0
    finally:
        s.close()


def parallel_run(label, base, use_host):
    ok = fail = 0
    events = 0
    for _ in range(ROUNDS):
        with ThreadPoolExecutor(max_workers=len(PATHS)) as ex:
            results = list(ex.map(lambda p: one(base, p, use_host), PATHS))
        for status, n in results:
            if status == 207:
                ok += 1
                events += n
            else:
                fail += 1
    total = ok + fail
    print(f"  {label:46} ok={ok:2} fail={fail:2}  ({100 * fail // total:3d}% fail)  events={events}")


def sequential_run(label, base, use_host):
    ok = fail = 0
    for _ in range(ROUNDS):
        for p in PATHS:
            status, n = one(base, p, use_host)
            if status == 207:
                ok += 1
            else:
                fail += 1
    total = ok + fail
    print(f"  {label:46} ok={ok:2} fail={fail:2}  ({100 * fail // total:3d}% fail)")


print("=== A. parallel REPORTs, PROXY DIRECT (no tunnel) ===")
parallel_run("parallel, proxy direct", PROXY, False)

print("\n=== B. parallel REPORTs, through the TUNNEL ===")
parallel_run("parallel, public tunnel", PUBLIC, False)

print("\n=== C. sequential REPORTs, through the TUNNEL ===")
sequential_run("sequential, public tunnel", PUBLIC, False)

print("\n=== D. parallel REPORTs, tunnel, fresh connection each ===")


def parallel_fresh(label, base):
    ok = fail = 0
    for _ in range(ROUNDS):
        with ThreadPoolExecutor(max_workers=len(PATHS)) as ex:
            results = list(ex.map(lambda p: one(base, p, False), PATHS))
        for status, _n in results:
            if status == 207:
                ok += 1
            else:
                fail += 1
    total = ok + fail
    print(f"  {label:46} ok={ok:2} fail={fail:2}  ({100 * fail // total:3d}% fail)")


parallel_fresh("parallel, public tunnel", PUBLIC)
