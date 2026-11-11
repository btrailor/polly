"""Verify the CalDAV credential the Supernote plugin needs.

Uses the CalDAV password Task Hub generated during setup -- a different
password from the web login, even though the username is "brett" for both.

Runs the plugin's own discovery walk over the public hostname, then a REPORT
against each collection, so the result mirrors what the tablet will see.
"""

import re

import requests

PW = "HCLeYbxzzIPiQqF3wPCV-Rvx"
BASE = "https://taskhub.digitalartifacts.studio"

s = requests.Session()
s.auth = ("brett", PW)
s.headers["User-Agent"] = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)

r = s.request(
    "PROPFIND",
    f"{BASE}/radicale/brett/",
    headers={"Depth": "1", "Content-Type": "application/xml"},
    data=(
        '<?xml version="1.0"?><propfind xmlns="DAV:" '
        'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
        "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
    ),
    timeout=40,
)
print(f"PROPFIND discovery -> {r.status_code}")
for m in re.finditer(r"<response>(.*?)</response>", r.text, re.S):
    chunk = m.group(1)
    href = re.search(r"<href>(.*?)</href>", chunk)
    dn = re.search(r"<displayname>(.*?)</displayname>", chunk)
    cs = re.search(r'<C:comp name="(\w+)"', chunk)
    if href and dn and cs:
        print(f"   - {dn.group(1):10} comps={cs.group(1):6} {href.group(1)}")

for coll, comp in [("calendar", "VEVENT"), ("work", "VEVENT"), ("tasks", "VTODO")]:
    rr = s.request(
        "REPORT",
        f"{BASE}/radicale/brett/{coll}/",
        headers={"Depth": "1", "Content-Type": "application/xml"},
        data=(
            '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
            'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
            f"<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
            f'<C:comp-filter name="{comp}"/></C:comp-filter></C:filter></C:calendar-query>'
        ),
        timeout=60,
    )
    print(f"REPORT {coll:9} ({comp}) -> {rr.status_code}  objects={rr.text.count('BEGIN:' + comp)}")
