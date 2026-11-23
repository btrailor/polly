"""Verify the aggregation actually did what it was supposed to.

Answered from the database and from Google's own API rather than from the
sync's own report:

1. Did the iCloud events reach the Google primary calendar?
2. Were the events already in the primary left alone -- same id, same
   start, same end -- or did some of them get rewritten?
3. Was anything deleted?
4. Was anything written back into iCloud?

And the one number that needs explaining: more events were pulled from
iCloud than there are items in the group. The engine merges a remote item
into an existing group item when exactly one item in the group carries the
same title, so a few same-titled events may have been folded together.
That is only harmless if it happened between two iCloud events -- if it
had happened against an event in the primary, the push would have
rewritten a real personal event with an iCloud date. So every iCloud
event is checked against the group by UID and by title, and any event that
is not present as its own item is reported with what it was merged into.
"""

import collections
import json
import sys

from sqlalchemy import select, text

from app.db.models import (
    CollectionKind,
    Item,
    ItemLink,
    RemoteList,
    SyncGroup,
)
from app.db.session import session_scope
from app.db.models import Account
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar

before_path, after_path = sys.argv[1], sys.argv[2]

before = {e["id"]: e for e in json.load(open(before_path))}
after_list = json.load(open(after_path))
after = {e["id"]: e for e in after_list}

print(f"  before: {len(before)} events in the primary")
print(f"  after:  {len(after)} events in the primary")

added = [after[i] for i in after if i not in before]
removed = [before[i] for i in before if i not in after]
changed = [
    (before[i], after[i]) for i in before
    if i in after and (before[i]["start"], before[i]["end"], before[i]["summary"])
    != (after[i]["start"], after[i]["end"], after[i]["summary"])
]

print()
print(f"  ADDED   {len(added)}")
print(f"  REMOVED {len(removed)}")
for e in removed[:20]:
    print(f"      - {e['start']}  {e['summary']!r}")
print(f"  CHANGED {len(changed)}")
for b, a in changed[:20]:
    print(f"      ~ {b['summary']!r}")
    print(f"        was  {b['start']} -> {b['end']}")
    print(f"        now  {a['start']} -> {a['end']}")

dupes = collections.Counter()
for e in after_list:
    dupes[(e["summary"], e["start"])] += 1
dupes = {k: v for k, v in dupes.items() if v > 1}
print()
print(f"  duplicate title+start in the primary: {len(dupes)}")
for (title, start), n in list(dupes.items())[:20]:
    print(f"      x{n} {start}  {title!r}")

if added:
    print()
    print("  === added events ===")
    counts = collections.Counter(e["summary"] for e in added)
    for title, n in counts.most_common(10):
        print(f"      x{n} {title!r}")
    print(f"  time zones: {dict(collections.Counter(e['timeZone'] for e in added))}")
    print(f"  recurring: {sum(1 for e in added if e['recurrence'])}")

with session_scope() as db:
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    items = db.execute(select(Item).where(Item.sync_group_id == group.id)).scalars().all()
    links = db.execute(
        select(ItemLink).where(ItemLink.sync_group_id == group.id)
    ).scalars().all()

    print()
    print(f"  === group {group.id} {group.name!r} ===")
    print(f"  items: {len(items)}   links: {len(links)}")

    by_list = collections.Counter()
    for link in links:
        by_list[link.remote_list_id] += 1
    print("  links per list:")
    for list_id, n in sorted(by_list.items()):
        row = db.get(RemoteList, list_id)
        print(f"      {(row.name if row else list_id)!r:28} {n}")

    print()
    print("  tombstones:", db.execute(text("SELECT count(*) FROM tombstones")).scalar())
    print("  items by origin service:")
    for svc, n in db.execute(
        select(Item.origin_service, text("count(*)")).where(
            Item.sync_group_id == group.id
        ).group_by(Item.origin_service)
    ).all():
        print(f"      {svc}: {n}")

    # ---- did anything get written back into iCloud? ----------------------
    apple_links = sum(
        1 for link in links
        if (db.get(RemoteList, link.remote_list_id) or None)
        and db.get(RemoteList, link.remote_list_id).account_id
        == db.query(Account).filter_by(service="apple").first().id
    )
    print()
    print(f"  links pointing at iCloud lists: {apple_links} (links are written by a "
          f"pull as well as a push, so this is not proof either way)")

    # ---- reconcile the iCloud events against the group -------------------
    group_uids = {item.uid for item in items}
    group_by_title = collections.defaultdict(list)
    for item in items:
        group_by_title[(item.title or "").strip().casefold()].append(item)

    apple = db.query(Account).filter_by(service="apple").first()
    acreds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, acreds, apple.sync_state)
    conn._connect()
    missing = []
    total = 0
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
                total += 1
                if rec.uid in group_uids:
                    continue
                cands = group_by_title.get((rec.title or "").strip().casefold(), [])
                missing.append((name, rec.title, rec.start_date, rec.uid, cands))
    conn.close()

    print()
    print(f"  iCloud events examined: {total}")
    print(f"  iCloud events NOT present in the group as their own item: {len(missing)}")
    for name, title, start, uid, cands in missing:
        print(f"      {name!r} {start} {title!r}")
        print(f"         uid={uid}")
        if cands:
            for c in cands:
                print(f"         merged into item {c.id}: start={c.start_date} uid={c.uid}")
        else:
            print("         !! no item carries this title at all -- the event was lost")
