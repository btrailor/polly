"""Dump the raw PROPFIND multistatus body from Radicale.

The previous diagnostic confirmed 207 responses but the regex missed the
responses (namespace prefix differs). This one prints the raw XML so the
resourcetype and supported-calendar-component-set can be read directly.

The component set matters: a CalDAV client that keys off
supported-calendar-component-set will treat a collection advertising only
VTODO as a task collection, and refuse to show it as a calendar of VEVENTs.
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

base = (cfg.radicale_url or "").rstrip("/")

s = requests.Session()
s.auth = (user, pw)

PROPFIND_BODY = """<?xml version="1.0" encoding="utf-8" ?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:resourcetype/>
    <d:displayname/>
    <d:getetag/>
    <cs:getctag/>
    <c:supported-calendar-component-set/>
  </d:prop>
</d:propfind>
"""

for label, url in [
    ("root", base + "/"),
    ("principal", f"{base}/{user}/"),
    ("collection calendar", f"{base}/{user}/calendar/"),
    ("collection work", f"{base}/{user}/work/"),
]:
    print(f"\n{'=' * 70}\n== {label}: {url}\n{'=' * 70}")
    try:
        r = s.request(
            "PROPFIND",
            url,
            data=PROPFIND_BODY.encode(),
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
            timeout=30,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"  EXCEPTION {type(exc).__name__}: {exc}")
        continue
    print(f"status={r.status_code}")
    print(r.text[:4000])
