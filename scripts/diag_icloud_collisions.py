"""Two collision checks inside the iCloud calendars.

1. Same title twice in one list. The engine merges a new event into an
   existing group item when EXACTLY ONE item carries that title. A link
   to this account marks the earlier event as already-known, which is
   what stops two same-titled events collapsing into one -- but only if
   the link is visible to that query when it runs.

2. The same event in two different iCloud lists (Family vs Personal).
   Same UID means the engine treats them as one item, which is right.
   A different UID with the same title and start means a duplicate copy
   would be written into the target calendar.

Also reports the Google connector's capabilities for the calendar kind,
so a push is not attempted against a connector that cannot create one.
"""

import collections

from app.db.models import Account, CollectionKind
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar
from app.connectors import build_connector


def norm(text) -> str:
    return (text or "").strip().casefold()


def start_key(value) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


with session_scope() as db:
    google = db.query(Account).filter_by(service="google").first()
    conn = build_connector(db, google)
    caps = conn.capabilities(CollectionKind.CALENDAR)
    print("  Google calendar capabilities:")
    print(f"      can_create={caps.can_create} can_delete={caps.can_delete} "
          f"stores_uid={caps.stores_uid} carries_origin={caps.carries_origin} "
          f"supports_parent={caps.supports_parent}")
    print(f"      push_fields={caps.push_fields()}")
    conn.close()

    apple = db.query(Account).filter_by(service="apple").first()
    acreds = decrypt_json(apple.credentials)
    aconn = AppleConnector(apple.id, acreds, apple.sync_state)
    aconn._connect()

    by_list = {}
    for cal in aconn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in ("Family", "Personal", "Project Time"):
            continue
        events = []
        for obj in cal.events():
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                events.append((rec.uid, norm(rec.title), start_key(rec.start_date), rec.title))
        by_list[name] = events
        titles = collections.Counter(t for _, t, _, _ in events)
        repeated = {t: c for t, c in titles.items() if c > 1}
        print()
        print(f"  {name!r}: {len(events)} events | {len(repeated)} repeated titles")
        for t, c in sorted(repeated.items(), key=lambda kv: -kv[1])[:10]:
            print(f"      x{c} {t!r}")

    print()
    print("  === cross-list collisions ===")
    names = list(by_list)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a_list, b_list = names[i], names[j]
            a_uid = {e[0] for e in by_list[a_list]}
            b_uid = {e[0] for e in by_list[b_list]}
            a_key = {(e[1], e[2]) for e in by_list[a_list]}
            b_key = {(e[1], e[2]) for e in by_list[b_list]}
            print(f"    {a_list!r} vs {b_list!r}: shared uid={len(a_uid & b_uid)}, "
                  f"same title+start={len(a_key & b_key)}")
            for e in by_list[b_list]:
                if (e[1], e[2]) in a_key and e[0] not in a_uid:
                    print(f"        duplicate-looking: {e[3]!r} {e[2]} uid={e[0]}")
    aconn.close()
