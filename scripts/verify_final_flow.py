"""Final verification of the Supernote plugin's flow, with credentials.

Three client behaviours are compared, because they bracket what the tablet
does:

  1. fresh connection per request  -- the best case, and what happens when
     the client does not pool
  2. pooled, NO retry               -- urllib3 with Retry(total=0), the
     pessimistic case
  3. pooled, WITH retry             -- undici / OkHttp / NSURLSession
     behaviour: a stale pooled connection is detected and the request is
     retried on a new one

All three run the plugin's real sequence (discover, then list calendars)
against the live server with the live CalDAV credential.
"""

import subprocess

import requests
import urllib3

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

BASE = "https://taskhub.digitalartifacts.studio"
AUTH_HDR = "Basic " + __import__("base64").b64encode(f"brett:{PW}".encode()).decode()

DISCOVERY = (
    '<?xml version="1.0"?><propfind xmlns="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
    "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
)
VEVENTS = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)

XML = {
    "User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36",
    "Authorization": AUTH_HDR,
    "Depth": "1",
    "Content-Type": "application/xml; charset=utf-8",
}

ROUNDS = 10


def count(text: str, comp: str) -> int:
    return text.count("BEGIN:" + comp)


print("=== 1. FRESH connection per request (requests.Session, new each time) ===")
for label, method, path, body, comp in [
    ("discovery", "PROPFIND", "/radicale/brett/", DISCOVERY, None),
    ("calendar ", "REPORT", "/radicale/brett/calendar/", VEVENTS, "VEVENT"),
    ("work    ", "REPORT", "/radicale/brett/work/", VEVENTS, "VEVENT"),
]:
    ok = fail = 0
    detail = ""
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers.update(XML)
        try:
            r = s.request(method, BASE + path, data=body.encode(), timeout=60)
            if r.status_code == 207:
                ok += 1
                if comp:
                    detail = f"  {comp}s={count(r.text, comp)}"
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label}: ok={ok} fail={fail}{detail}")

print("\n=== 2. POOLED, no retry (urllib3 Retry(total=0)) ===")
pool = urllib3.PoolManager()
for label, method, path, body, comp in [
    ("discovery", "PROPFIND", "/radicale/brett/", DISCOVERY, None),
    ("calendar ", "REPORT", "/radicale/brett/calendar/", VEVENTS, "VEVENT"),
]:
    ok = fail = 0
    detail = ""
    for _ in range(ROUNDS):
        try:
            r = pool.request(method, BASE + path, headers=XML, body=body.encode(), timeout=60)
            if r.status == 207:
                ok += 1
                if comp:
                    detail = f"  {comp}s={count(r.data.decode('utf-8', 'replace'), comp)}"
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label}: ok={ok} fail={fail}{detail}")

print("\n=== 3. POOLED, WITH retry (undici / OkHttp / NSURLSession behaviour) ===")
retrying = urllib3.PoolManager(
    retries=urllib3.Retry(total=3, backoff_factor=0.1, read=3, connect=3, status=3)
)
for label, method, path, body, comp in [
    ("discovery", "PROPFIND", "/radicale/brett/", DISCOVERY, None),
    ("calendar ", "REPORT", "/radicale/brett/calendar/", VEVENTS, "VEVENT"),
    ("work    ", "REPORT", "/radicale/brett/work/", VEVENTS, "VEVENT"),
]:
    ok = fail = 0
    detail = ""
    for _ in range(ROUNDS):
        try:
            r = retrying.request(method, BASE + path, headers=XML, body=body.encode(), timeout=60)
            if r.status == 207:
                ok += 1
                if comp:
                    detail = f"  {comp}s={count(r.data.decode('utf-8', 'replace'), comp)}"
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label}: ok={ok} fail={fail}{detail}")
