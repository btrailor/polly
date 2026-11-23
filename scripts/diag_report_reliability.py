"""Is the REPORT response to the plugin reliable over the public path?

A REPORT against the Calendar collection is ~700 KB. One client run logged a
207 in the proxy but the client saw the connection closed with no response at
all, so the verb needs to be checked for reliability -- a Supernote on e-ink
would show a calendar that never loads.

This compares:
  * a fresh session per request (no connection reuse)
  * one session reused across requests
  * the same requests straight at the NAS, bypassing tunnel and proxy
"""

import requests

PW = "HCLeYbxzzIPiQqF3wPCV-Rvx"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)

QUERY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)

PROPFIND = (
    '<?xml version="1.0"?><propfind xmlns="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
    "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
)


def session():
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers["User-Agent"] = UA
    return s


def report(s, url):
    try:
        r = s.request(
            "REPORT",
            url,
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=QUERY,
            timeout=90,
        )
        return f"{r.status_code} bytes={len(r.content)} vevents={r.text.count('BEGIN:VEVENT')}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL {type(exc).__name__}: {str(exc)[:90]}"


PUBLIC = "https://taskhub.digitalartifacts.studio/radicale/brett/calendar/"
DIRECT = "http://192.168.1.199:9090/radicale/brett/calendar/"

print("=== A. fresh session per request (public) ===")
for i in range(4):
    print(f"  run {i + 1}: {report(session(), PUBLIC)}")

print("\n=== B. one session reused (public) -- what the plugin does ===")
s = session()
for i in range(4):
    print(f"  run {i + 1}: {report(s, PUBLIC)}")

print("\n=== C. PROPFIND then REPORT on one session (public) ===")
s = session()
try:
    r = s.request(
        "PROPFIND",
        "https://taskhub.digitalartifacts.studio/radicale/brett/",
        headers={"Depth": "1", "Content-Type": "application/xml"},
        data=PROPFIND,
        timeout=60,
    )
    print(f"  propfind: {r.status_code} bytes={len(r.content)}")
except Exception as exc:  # noqa: BLE001
    print(f"  propfind FAIL {type(exc).__name__}: {exc}")
print(f"  report:   {report(s, PUBLIC)}")

print("\n=== D. same requests straight at the NAS (no tunnel, no proxy) ===")
s = session()
for i in range(3):
    print(f"  run {i + 1}: {report(s, DIRECT)}")
