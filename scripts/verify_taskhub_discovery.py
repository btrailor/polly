"""End-to-end check of the Supernote plugin's discovery walk, over the public hostname.

This replays exactly what the plugin does, in order, using the plugin's own
algorithm as described in src/caldav.ts and src/discovery.ts:

  1. principalCandidates(serverUrl) -> PROPFIND current-user-principal
  2. PROPFIND calendar-home-set on the principal
  3. PROPFIND Depth:1 on the home, asking for displayname, resourcetype and
     supported-calendar-component-set
  4. parseCollections(...) -> filter by acceptsTasks / acceptsEvents

It then reports which collections land in the "Task lists (VTODO)" list and
which in the "Calendars (VEVENT)" list, because that split is what the
settings screen shows.

It is run from the Task Hub container so the Radicale credentials can be read
from the database, but every request goes to the PUBLIC hostname -- through
the Cloudflare tunnel and the Mac proxy -- because that is the path the
Supernote on the LAN takes when it is away from home.
"""

import sys
from xml.etree import ElementTree as ET

sys.path.insert(0, "/app")

from app.config import load_runtime_config
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

import requests

PUBLIC = "https://taskhub.digitalartifacts.studio"

cfg = load_runtime_config()
with session_scope() as db:
    acct = db.query(Account).filter_by(service="radicale").first()
    creds = decrypt_json(acct.credentials)
    user = creds.get("username") or ""
    pw = creds.get("password") or creds.get("secret") or ""

s = requests.Session()
s.auth = (user, pw)
s.headers["User-Agent"] = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)

DAV = "{DAV:}"
CAL = "{urn:ietf:params:xml:ns:caldav}"


def propfind(url, depth, body):
    r = s.request(
        "PROPFIND",
        url,
        data=body.encode(),
        headers={"Depth": depth, "Content-Type": "application/xml; charset=utf-8"},
        timeout=45,
    )
    return r


def origin_of(u):
    return u.strip().rstrip("/").rsplit("/", 1)[0] if "/" in u else u


def origin(u):
    trimmed = u.strip().rstrip("/")
    parts = trimmed.split("/")
    return "/".join(parts[:3])


def resolve_href(server_url, href):
    if href.lower().startswith(("http://", "https://")):
        return href
    base = origin(server_url)
    return base + (href if href.startswith("/") else "/" + href)


def principal_candidates(server_url):
    o = origin(server_url)
    out = []
    for u in (f"{o}/.well-known/caldav", server_url.strip().rstrip("/"), o):
        if u and u not in out:
            out.append(u)
    return out


def parse_href_prop(xml, prop):
    root = ET.fromstring(xml)
    for resp in root.findall(f"{DAV}response"):
        for ps in resp.findall(f"{DAV}propstat"):
            status = ps.find(f"{DAV}status")
            if status is not None and "200" not in (status.text or ""):
                continue
            p = ps.find(f"{DAV}prop")
            if p is None:
                continue
            node = p.find(prop)
            if node is None:
                continue
            h = node.find(f"{DAV}href")
            if h is not None and h.text:
                return h.text.strip()
    return ""


PRINCIPAL_BODY = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>'
)
HOME_BODY = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">'
    "<prop><C:calendar-home-set/></prop></propfind>"
)
DISCOVERY_BODY = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">'
    "<prop><displayname/><resourcetype/>"
    "<C:supported-calendar-component-set/></prop></propfind>"
)

print("=" * 72)
print("STEP 1: principal candidates")
print("=" * 72)
server_url = f"{PUBLIC}/radicale/"
principal = ""
for cand in principal_candidates(server_url):
    r = propfind(cand, "0", PRINCIPAL_BODY)
    print(f"  {cand}\n      -> {r.status_code}")
    if r.status_code == 207:
        href = parse_href_prop(r.text, f"{DAV}current-user-principal")
        if href:
            principal = resolve_href(server_url, href)
            print(f"      -> principal = {principal}")
            break
if not principal:
    print("  !! no principal found")
    sys.exit(1)

print()
print("=" * 72)
print("STEP 2: calendar home")
print("=" * 72)
r = propfind(principal, "0", HOME_BODY)
print(f"  {principal} -> {r.status_code}")
home_href = parse_href_prop(r.text, f"{CAL}calendar-home-set")
home = resolve_href(server_url, home_href) if home_href else ""
if not home.endswith("/"):
    home = home + "/"
print(f"  home = {home}")

print()
print("=" * 72)
print("STEP 3: Depth:1 discovery PROPFIND on the home")
print("=" * 72)
r = propfind(home, "1", DISCOVERY_BODY)
print(f"  {home} -> {r.status_code}")
if r.status_code != 207:
    print("  !! discovery failed")
    print(r.text[:800])
    sys.exit(1)

root = ET.fromstring(r.text)
collections = []
for resp in root.findall(f"{DAV}response"):
    href_el = resp.find(f"{DAV}href")
    href = href_el.text.strip() if href_el is not None and href_el.text else ""
    if not href:
        continue
    for ps in resp.findall(f"{DAV}propstat"):
        st = ps.find(f"{DAV}status")
        if st is not None and "200" not in (st.text or ""):
            continue
        p = ps.find(f"{DAV}prop")
        if p is None:
            continue
        rt = p.find(f"{DAV}resourcetype")
        if rt is None or rt.find(f"{CAL}calendar") is None:
            continue
        dn = p.find(f"{DAV}displayname")
        name = (dn.text or "").strip() if dn is not None and dn.text else ""
        cset = p.find(f"{CAL}supported-calendar-component-set")
        comps = []
        if cset is not None:
            for c in cset.findall(f"{CAL}comp"):
                comps.append((c.get("name") or "").upper())
        url = resolve_href(server_url, href)
        if url.rstrip("/") == home.rstrip("/"):
            continue
        collections.append((url, name, comps))

print()
print("=" * 72)
print("STEP 4: what the plugin's settings screen would show")
print("=" * 72)
task_lists = [c for c in collections if not c[2] or "VTODO" in c[2]]
calendars = [c for c in collections if not c[2] or "VEVENT" in c[2]]
print(f"\n  Task lists (VTODO)  [{len(task_lists)}]")
for url, name, comps in task_lists:
    print(f"    - {name or '(unnamed)':<12} comps={comps}  {url}")
print(f"\n  Calendars (VEVENT)  [{len(calendars)}]")
for url, name, comps in calendars:
    print(f"    - {name or '(unnamed)':<12} comps={comps}  {url}")

print()
if task_lists and calendars:
    print("  RESULT: discovery returns BOTH task lists and calendars.")
else:
    print("  RESULT: incomplete -- one of the two lists is empty.")

print()
print("=" * 72)
print("STEP 5: REPORT an events query on each VEVENT collection")
print("=" * 72)
REPORT_BODY = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">'
    "<D:prop><D:getetag/><C:calendar-data/></D:prop>"
    '<C:filter><C:comp-filter name="VCALENDAR">'
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter>'
    "</C:calendar-query>"
)
for url, name, comps in calendars:
    r = s.request(
        "REPORT",
        url,
        data=REPORT_BODY.encode(),
        headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
        timeout=60,
    )
    n = r.text.count("BEGIN:VEVENT")
    print(f"  {name or url}: {r.status_code}  VEVENT objects={n}")
