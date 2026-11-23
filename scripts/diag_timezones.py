"""What timezone identifiers do the iCloud events carry?

Google's event API takes an IANA timeZone name alongside a local
dateTime. A VTIMEZONE-derived identifier that is not IANA -- EST, or a
VTimezone object -- makes Google reject the whole event, so the values
are listed here before anything is pushed.

Reports, per calendar: the distinct TZID parameters found in the raw
iCalendar text, and the distinct start_tz values the parser produces
from them.
"""

import collections
import re

from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar

TZID_RE = re.compile(r"TZID=([A-Za-z0-9_/+:.\-]+)")

with session_scope() as db:
    apple = db.query(Account).filter_by(service="apple").first()
    creds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, creds, apple.sync_state)
    conn._connect()
    for cal in conn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in ("Family", "Personal", "Project Time"):
            continue
        raw_tzids = collections.Counter()
        parsed_tz = collections.Counter()
        naive = 0
        for obj in cal.events():
            try:
                text = obj.data
                text = text.decode("utf-8", "replace") if isinstance(text, bytes) else str(text)
            except Exception:  # noqa: BLE001
                continue
            for tzid in TZID_RE.findall(text):
                raw_tzids[tzid] += 1
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                if rec.start_time is None:
                    naive += 1
                    continue
                parsed_tz[rec.start_tz] += 1
        print(f"  {name!r}")
        print(f"      raw TZID params: {dict(raw_tzids)}")
        print(f"      parsed start_tz: {dict(parsed_tz)}")
        print(f"      all-day (no time): {naive}")
    conn.close()
