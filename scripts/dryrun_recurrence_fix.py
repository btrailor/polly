"""Dry run of the recurrence fix, against the real iCloud calendars.

Apple returns a recurring event as one CalDAV resource holding the master
plus one VEVENT per occurrence, all sharing the master's UID. The
connector reported every one of them, and the engine merges them onto one
item -- so the occurrence, which has no RRULE and a start of its own,
overwrote the master. The series then arrived as a single event pinned to
one arbitrary date, usually in the past, so the tablet never showed it
again.

This runs the proposed grouping over the real data and reports what
would change, without writing anything.
"""

import collections

from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar

LISTS = ("Family", "Personal", "Project Time", "Focus Blocks")

with session_scope() as db:
    apple = db.query(Account).filter_by(service="apple").first()
    creds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, creds, apple.sync_state)
    conn._connect()

    current_records = 0
    proposed_records = 0
    uids = set()
    groups_with_instance = 0
    lost_now = []
    kept_now = []
    still_lost = []

    for cal in conn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in LISTS:
            continue
        for obj in cal.events():
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            by_uid = collections.OrderedDict()
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                current_records += 1
                by_uid.setdefault(rec.uid, []).append(rec)

            for uid, group in by_uid.items():
                uids.add(uid)
                masters = [r for r in group if r.rrule]
                if len(group) > 1:
                    groups_with_instance += 1
                chosen = masters[0] if masters else group[0]
                proposed_records += 1

                if len(group) > 1:
                    # The engine merges these in order, so the last one wins.
                    winner = group[-1]
                    if winner.rrule:
                        kept_now.append((name, winner.title, str(winner.start_date)))
                    else:
                        lost_now.append((
                            name, winner.title, str(winner.start_date),
                            str(chosen.start_date), chosen.rrule,
                        ))
                else:
                    if group[0].rrule:
                        kept_now.append((name, group[0].title, str(group[0].start_date)))
                    else:
                        still_lost.append((name, group[0].title, str(group[0].start_date)))

    conn.close()

print(f"  current: {current_records} VEVENT records reported")
print(f"  proposed: {proposed_records} records (one per UID)")
print(f"  distinct UIDs: {len(uids)}")
print(f"  UID groups holding more than one VEVENT: {groups_with_instance}")
print()
print(f"  recurring series that LOSE the rule today: {len(lost_now)}")
for name, title, was, becomes, rule in lost_now:
    print(f"      {name!r} {title!r}")
    print(f"          currently lands at {was} with no rule")
    print(f"          would land at {becomes} with {rule}")
print()
print(f"  recurring series that keep the rule: {len(kept_now)}")
print(f"  non-recurring events (unchanged): {len(still_lost)}")
