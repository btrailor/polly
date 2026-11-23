"""Explain the gap between the iCloud events pulled and the items created.

287 iCloud events were pulled but 279 items exist in the group. The
verification showed every one of the 287 carries a UID that is present in
the group, so the eight extra records are not lost -- they share a UID
with another record.

Two candidates, and they need telling apart:

1. The same event listed in two iCloud calendars. Merging those is
   correct: it is one event, not two.
2. A recurring event whose master and one instance were both counted.
   Also one event as far as a calendar is concerned.

The third possibility -- two different events collapsed because they
share a title -- would be a real loss, so every same-titled pair is
checked to confirm they kept their own start date.

Also confirms the same-titled events inside one list were NOT folded
together, which is what the engine's account-level exclusion is for.
"""

import collections

from app.db.models import Account, CollectionKind, Item, ItemLink, SyncGroup
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar
from sqlalchemy import select

LISTS = ("Family", "Personal", "Project Time", "Focus Blocks")

with session_scope() as db:
    apple = db.query(Account).filter_by(service="apple").first()
    acreds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, acreds, apple.sync_state)
    conn._connect()

    by_uid = collections.defaultdict(list)   # uid -> [(list, title, start, rrule)]
    per_list = collections.Counter()
    for cal in conn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in LISTS:
            continue
        for obj in cal.events():
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                per_list[name] += 1
                by_uid[rec.uid].append((name, rec.title, rec.start_date, rec.rrule))
    conn.close()

    total_records = sum(per_list.values())
    distinct_uids = len(by_uid)
    print(f"  iCloud records: {total_records}  distinct UIDs: {distinct_uids}")
    print(f"  per list: {dict(per_list)}")
    print()
    print(f"  records sharing a UID with another record: "
          f"{total_records - distinct_uids}")
    for uid, entries in by_uid.items():
        if len(entries) > 1:
            print(f"      uid={uid}")
            for name, title, start, rrule in entries:
                print(f"         {name!r} {start} {title!r} rrule={rrule}")

    # ---- did any two different events collapse into one? -----------------
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    items = db.execute(select(Item).where(Item.sync_group_id == group.id)).scalars().all()
    item_uids = {item.uid for item in items}
    print()
    print(f"  group items: {len(items)}  distinct item UIDs: {len(item_uids)}")
    missing = [u for u in by_uid if u not in item_uids]
    print(f"  iCloud UIDs with no item of their own: {len(missing)}")

    # Same title, different start, both present as separate items?
    by_title = collections.defaultdict(list)
    for item in items:
        by_title[(item.title or "").strip().casefold()].append(item)
    print()
    print("  same-titled groups in the group:")
    for title, group_items in sorted(by_title.items()):
        if len(group_items) > 1:
            starts = sorted(str(i.start_date) for i in group_items)
            print(f"      {title!r} x{len(group_items)}")
            for s in starts:
                print(f"          {s}")

    # The specific titles that are repeated inside one iCloud list.
    print()
    print("  repeated titles inside a single iCloud list, as items in the group:")
    for list_name in LISTS:
        titles = collections.Counter(
            e[1] for entries in by_uid.values() for e in entries if e[0] == list_name
        )
        for title, n in sorted(titles.items(), key=lambda kv: -kv[1]):
            if n < 2:
                continue
            key = (title or "").strip().casefold()
            items_here = by_title.get(key, [])
            print(f"      {list_name!r} {title!r} x{n} -> {len(items_here)} item(s) "
                  f"in the group")
            for i in items_here:
                print(f"          item start={i.start_date} uid={i.uid}")
