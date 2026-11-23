"""Did every recurring event arrive in the target with its recurrence intact?

The Apple connector reads a calendar with python-caldav, which expands a
recurring event into its individual instances. Every instance carries the
master's UID, so all of them are the same event -- but an instance has no
RRULE of its own, only a RECURRENCE-ID.

The engine then merges them onto one item by UID. An instance reports no
recurrence rule, and a service that can express a rule is believed when it
says there is none, so a merged instance CLEARS the master's rule. Which
one wins depends on the records' timestamps, so some recurring events
arrive as a single occurrence on one arbitrary date instead of as a
series.

This reports, per recurring event on the iCloud side: the master's rule,
and whether the event in the Google target still carries it -- and where
it landed, because an event pinned to a date in the past is one the
tablet will never show again.

The mapping from an iCloud event to the Google event it produced is read
from the sync's own links, not guessed: the Google event id is whatever
the link recorded.
"""

import collections
import datetime as dt
import json
import sys

from sqlalchemy import select

from app.db.models import (
    Account,
    CollectionKind,
    Item,
    ItemLink,
    RemoteList,
    SyncGroup,
)
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar

snapshot_path = sys.argv[1]
after = {e["id"]: e for e in json.load(open(snapshot_path))}

now = dt.datetime.now(dt.timezone.utc)


def as_utc(value):
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
    return dt.datetime.combine(value, dt.time(0, 0), tzinfo=dt.timezone.utc)


with session_scope() as db:
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    google = db.query(Account).filter_by(service="google").first()
    primary_row = db.execute(
        select(RemoteList).where(
            RemoteList.account_id == google.id,
            RemoteList.remote_id == "brett.gershon@gmail.com",
        )
    ).scalar_one_or_none()

    # item uid -> the Google event id it was pushed to
    item_to_google = {}
    for link in db.execute(
        select(ItemLink).where(
            ItemLink.sync_group_id == group.id,
            ItemLink.remote_list_id == primary_row.id,
        )
    ).scalars().all():
        item_to_google[link.item_id] = link.remote_id

    items = {i.id: i for i in db.execute(
        select(Item).where(Item.sync_group_id == group.id)
    ).scalars().all()}

    apple = db.query(Account).filter_by(service="apple").first()
    acreds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, acreds, apple.sync_state)
    conn._connect()

    by_uid = collections.defaultdict(list)
    for cal in conn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in ("Family", "Personal", "Project Time", "Focus Blocks"):
            continue
        for obj in cal.events():
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                by_uid[rec.uid].append((name, rec))
    conn.close()

    print(f"  iCloud distinct events: {len(by_uid)}")
    masters = {u: rs for u, rs in by_uid.items() if any(r.rrule for _, r in rs)}
    print(f"  of which recurring (a master carries an RRULE): {len(masters)}")
    print()

    kept = lost = 0
    lost_details = []
    for uid, records in sorted(masters.items(), key=lambda kv: str(kv[1][0][1].title)):
        master = next(r for _, r in records if r.rrule)
        instances = [(n, r) for n, r in records if not r.rrule]
        # the item the group holds for this event
        item = next((i for i in items.values() if i.uid == uid), None)
        if item is None:
            print(f"  !! no item for {master.title!r} uid={uid}")
            continue
        gid = item_to_google.get(item.id)
        event = after.get(gid) if gid else None
        has_rule = bool(event and event.get("recurrence"))
        if has_rule:
            kept += 1
            continue
        lost += 1
        start = as_utc(item.start_date)
        landed = event["start"] if event else None
        lost_details.append({
            "title": master.title,
            "master_start": str(master.start_date),
            "master_rrule": master.rrule,
            "instances": len(instances),
            "landed_start": landed,
            "in_past": bool(start and start < now),
            "item_start": str(item.start_date),
        })

    print(f"  recurrence KEPT in the target: {kept}")
    print(f"  recurrence LOST in the target: {lost}")
    print()
    for d in lost_details:
        flag = "  <-- pinned in the past" if d["in_past"] else ""
        print(f"    {d['title']!r}{flag}")
        print(f"        master:   {d['master_start']}  {d['master_rrule']}")
        print(f"        landed:   {d['landed_start']}")
        print(f"        item now: {d['item_start']}")
        print(f"        instances collapsed: {d['instances']}")
