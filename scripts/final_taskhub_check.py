"""Final end-to-end check with the live CalDAV credential.

Uses the password now stored in the login keychain under the service
"openclaw-taskhub-caldav" -- the same credential the tablet will use.

Runs the plugin's discovery walk over the public hostname, then a REPORT
against every collection, so the result mirrors exactly what the Supernote
will see once the credentials are entered.
"""

import re
import subprocess

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

BASE = "https://taskhub.digitalartifacts.studio"

s = requests.Session()
s.auth = ("brett", PW)
s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"

r = s.request(
    "PROPFIND",
    f"{BASE}/radicale/brett/",
    headers={"Depth": "1", "Content-Type": "application/xml"},
    data=(
        '<?xml version="1.0"?><propfind xmlns="DAV:" '
        'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
        "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
    ),
    timeout=45,
)
print(f"discovery PROPFIND -> {r.status_code}")
for m in re.finditer(r"<response>(.*?)</response>", r.text, re.S):
    chunk = m.group(1)
    href = re.search(r"<href>(.*?)</href>", chunk)
    dn = re.search(r"<displayname>(.*?)</displayname>", chunk)
    cs = re.search(r'<C:comp name="(\w+)"', chunk)
    if href and dn and cs:
        print(f"   - {dn.group(1):10} {cs.group(1):6} {href.group(1)}")

for coll, comp in [("calendar", "VEVENT"), ("work", "VEVENT"), ("tasks", "VTODO")]:
    rr = s.request(
        "REPORT",
        f"{BASE}/radicale/brett/{coll}/",
        headers={"Depth": "1", "Content-Type": "application/xml"},
        data=(
            '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
            'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
            "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
            f'<C:comp-filter name="{comp}"/></C:comp-filter></C:filter></C:calendar-query>'
        ),
        timeout=90,
    )
    print(f"REPORT {coll:9} -> {rr.status_code}  {comp} objects={rr.text.count('BEGIN:' + comp)}")
