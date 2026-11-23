#!/usr/bin/env python3
"""Enumerate the iCloud calendars Task Hub can see, with sharing and volume.

Raw PROPFIND rather than the caldav library: Apple's RFC6764 discovery
answers 403 to the library's probes, while a direct PROPFIND against
caldav.icloud.com works (HTTP 207). This is also what Task Hub's own
connector does.

The credential comes from the login keychain (service
openclaw-email-icloud-imap) and is never printed or written to disk.

Reports, per calendar: display name, the owner, who else the calendar is
shared with, and how many events it holds.
"""

from __future__ import annotations

import base64
import subprocess
import urllib.error
import urllib.request
from xml.etree import ElementTree

NS = {
    "d": "DAV:",
    "c": "urn:ietf:params:xml:ns:caldav",
    "cs": "http://calendarserver.org/ns/",
}

PROPFIND = """<?xml version="1.0" encoding="utf-8" ?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:displayname/>
    <d:acl/>
    <cs:getctag/>
  </d:prop>
</d:propfind>
"""

REPORT = """<?xml version="1.0" encoding="utf-8" ?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:getetag/></d:prop>
  <c:filter><c:comp-filter name="VCALENDAR">
    <c:comp-filter name="VEVENT"/>
  </c:comp-filter></c:filter>
</c:calendar-query>
"""

BASE = "https://caldav.icloud.com"


def keychain_password() -> str:
    r = subprocess.run(
        ["security", "find-generic-password", "-s", "openclaw-email-icloud-imap",
         "-a", "brett.gershon@icloud.com", "-w"],
        capture_output=True, text=True, timeout=60,
    )
    return r.stdout.strip()


def request(method: str, url: str, user: str, pw: str, body: bytes,
            depth: str = "1") -> tuple[int, bytes]:
    token = base64.b64encode(f"{user}:{pw}".encode()).decode()
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", f"Basic {token}")
    req.add_header("Depth", depth)
    req.add_header("Content-Type", 'application/xml; charset="utf-8"')
    req.add_header("User-Agent", "taskhub-icloud-probe/1.0")
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def text_of(node) -> str:
    return (node.text or "").strip() if node is not None else ""


def main() -> int:
    pw = keychain_password()
    if not pw:
        print("  no keychain credential")
        return 1
    user = "btrailor@icloud.com"

    status, body = request("PROPFIND", BASE + "/", user, pw, PROPFIND.encode(), depth="0")
    print(f"  root PROPFIND: HTTP {status}")
    if status not in (200, 207):
        print(f"    {body[:200]!r}")
        return 1

    root = ElementTree.fromstring(body)

    def first_href_under(parent_tag: str, tree) -> str | None:
        """The first href inside an element of the given tag.

        The href element's own tag is always {DAV:}href, so the parent has
        to be matched instead -- checking the href's tag for
        "calendar-home-set" never matches.
        """
        for parent in tree.iter(parent_tag):
            for child in parent:
                if child.tag == "{DAV:}href":
                    value = text_of(child)
                    if value:
                        return value
        return None

    home = first_href_under(
        "{urn:ietf:params:xml:ns:caldav}calendar-home-set", root
    )
    principal = first_href_under("{DAV:}current-user-principal", root)

    if principal:
        st, pb = request("PROPFIND", principal, user, pw, PROPFIND.encode(), depth="0")
        if st in (200, 207):
            pr = ElementTree.fromstring(pb)
            hs = first_href_under(
                "{urn:ietf:params:xml:ns:caldav}calendar-home-set", pr
            )
            if hs:
                home = hs
        print(f"  principal: {principal} (HTTP {st})")
    if not home:
        print("  no calendar-home-set found")
        return 1
    print(f"  home: {home}")

    st, cb = request("PROPFIND", home, user, pw, PROPFIND.encode(), depth="1")
    print(f"  home PROPFIND: HTTP {st}")
    if st not in (200, 207):
        return 1

    calroot = ElementTree.fromstring(cb)
    for resp in calroot.iter("{DAV:}response"):
        hrefs = [text_of(n) for n in resp.iter("{DAV:}href")]
        if not hrefs:
            continue
        href = hrefs[0]
        if not href.rstrip("/").endswith("calendars"):
            continue
        name = ""
        for prop in resp.iter("{DAV:}propstat"):
            dn = prop.find(".//{DAV:}displayname")
            if dn is not None:
                name = text_of(dn)
                break
        if not name:
            continue

        print(f"  --- {name!r}  {href}")
        for acl in resp.iter("{DAV:}acl"):
            for ace in acl.findall("{DAV:}ace"):
                who = ace.find("{DAV:}href")
                role = ace.find("{DAV:}grant")
                who_t = text_of(who)
                role_t = text_of(role)
                if who_t and "principal" not in who_t.lower():
                    print(f"        shared: {who_t}  ->  {role_t}")

        cst, cb2 = request("REPORT", href, user, pw, REPORT.encode(), depth="1")
        if cst in (200, 207):
            n = len(list(ElementTree.fromstring(cb2).iter("{DAV:}response")))
            print(f"        events: {n}")
        else:
            print(f"        (event count failed: HTTP {cst})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
