"""What does Radicale actually advertise, and with what resourcetype?

The Supernote Task Hub plugin discovers collections by PROPFIND. The public
path (Cloudflare tunnel -> local proxy) rejects PROPFIND with 501, so the
plugin never sees a collection list. This script asks Radicale directly,
from inside the container, so we can see the ground truth the plugin would
get if PROPFIND were proxied correctly.

It also prints the resourcetype of every collection, because a collection
advertised without <C:calendar/> reads as a task collection to a client
that keys off resourcetype.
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
print(f"radicale_url = {base!r}")
print(f"user = {user!r} password_len = {len(pw)}")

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


def show(label, url, depth="1"):
    print(f"\n===== {label}  ({url}) depth={depth} =====")
    try:
        r = s.request(
            "PROPFIND",
            url,
            data=PROPFIND_BODY.encode(),
            headers={
                "Depth": depth,
                "Content-Type": "application/xml; charset=utf-8",
            },
            timeout=30,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"  EXCEPTION {type(exc).__name__}: {exc}")
        return
    print(f"  status = {r.status_code}")
    print(f"  dav header = {r.headers.get('dav')}")
    body = r.text
    if r.status_code != 207:
        print(f"  body: {body[:600]}")
        return
    # crude but sufficient split of multistatus responses
    import re

    for m in re.finditer(r"<d:response>(.*?)</d:response>", body, re.S):
        chunk = m.group(1)
        href = re.search(r"<d:href>(.*?)</d:href>", chunk, re.S)
        dn = re.search(r"<d:displayname>(.*?)</d:displayname>", chunk, re.S)
        rt = re.search(r"<d:resourcetype>(.*?)</d:resourcetype>", chunk, re.S)
        ccs = re.search(
            r"<c:supported-calendar-component-set>(.*?)"
            r"</c:supported-calendar-component-set>",
            chunk,
            re.S,
        )
        print(f"  --- href={href.group(1) if href else '?'}")
        print(f"      displayname = {dn.group(1) if dn else None!r}")
        rtt = (rt.group(1) if rt else "").strip()
        rtt = " ".join(rtt.split())
        print(f"      resourcetype = {rtt!r}")
        print(f"      supported-calendar-component-set = {' '.join(ccs.group(1).split()) if ccs else None!r}")


show("root", base + "/")
show("user principal", f"{base}/{user}/")
show("collection 'calendar'", f"{base}/{user}/calendar/")
show("collection 'work'", f"{base}/{user}/work/")
