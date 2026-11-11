"""Compare the tasks collection against the calendar collection as a client sees them.

The Supernote plugin discovers collections by PROPFIND. Through the public
hostname PROPFIND is answered with 501 by the Mac proxy, so discovery finds
nothing. When Brett types a collection address by hand, the plugin can still
reach it -- but only the VTODO collection works, not the VEVENT ones.

This script fetches the Radicale credentials from the Task Hub database and
then, for every collection, issues each HTTP method a CalDAV client would
use, against BOTH the public hostname and the direct NAS port. The point is
to find the method whose behaviour differs between the tasks collection and
the event collections.
"""

import sys

sys.path.insert(0, "/app")

from app.config import load_runtime_config
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

import requests

cfg = load_runtime_config()
with session_scope() as db:
    acct = db.query(Account).filter_by(service="radicale").first()
    creds = decrypt_json(acct.credentials)
    user = creds.get("username") or ""
    pw = creds.get("password") or creds.get("secret") or ""

PUBLIC = "https://taskhub.digitalartifacts.studio"
DIRECT = "http://192.168.1.199:9090"

PROPFIND_BODY = """<?xml version="1.0" encoding="utf-8" ?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop><d:resourcetype/><d:displayname/><d:getetag/>
  <cs:getctag/><c:supported-calendar-component-set/></d:prop>
</d:propfind>
"""

REPORT_BODY = """<?xml version="1.0" encoding="utf-8" ?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:getetag/><c:calendar-data/></d:prop>
  <c:filter><c:comp-filter name="VCALENDAR">
  <c:comp-filter name="VEVENT"/></c:comp-filter></c:filter>
</c:calendar-query>
"""

REPORT_TODO_BODY = """<?xml version="1.0" encoding="utf-8" ?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:getetag/><c:calendar-data/></d:prop>
  <c:filter><c:comp-filter name="VCALENDAR">
  <c:comp-filter name="VTODO"/></c:comp-filter></c:filter>
</c:calendar-query>
"""

COLLECTIONS = ["tasks", "calendar", "work"]

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

s = requests.Session()
s.auth = (user, pw)
s.headers["User-Agent"] = UA


def probe(label, method, url, body=None, depth="1"):
    headers = {"Depth": depth}
    if body:
        headers["Content-Type"] = "application/xml; charset=utf-8"
    try:
        r = s.request(method, url, data=body.encode() if body else None,
                      headers=headers, timeout=30)
    except Exception as exc:  # noqa: BLE001
        print(f"    {label:28} EXCEPTION {type(exc).__name__}: {exc}")
        return
    ct = r.headers.get("content-type", "")
    extra = ""
    if r.status_code == 200 and "calendar" in ct:
        extra = f" comps={sorted(set(__import__('re').findall(r'BEGIN:(VEVENT|VTODO|VJOURNAL)', r.text)))}"
    print(f"    {label:28} -> {r.status_code} {ct[:40]}{extra}")


for base_name, base in [("PUBLIC", PUBLIC), ("DIRECT", DIRECT)]:
    print(f"\n{'=' * 72}\n== {base_name}  {base}\n{'=' * 72}")
    for coll in COLLECTIONS:
        url = f"{base}/radicale/brett/{coll}/"
        print(f"  --- collection {coll!r} {url}")
        probe("GET (collection)", "GET", url)
        probe("GET (ics file guess)", "GET", f"{url}export.ics")
        probe("PROPFIND d0", "PROPFIND", url, PROPFIND_BODY, depth="0")
        probe("PROPFIND d1", "PROPFIND", url, PROPFIND_BODY, depth="1")
        probe("REPORT vevent", "REPORT", url, REPORT_BODY)
        probe("REPORT vtodo", "REPORT", url, REPORT_TODO_BODY)
