"""Wire the calendar aggregation in Task Hub.

Target: the Google PRIMARY calendar of brett.gershon@gmail.com, which is
what the Supernote native Calendar app renders. It was renamed from
"Gershon Shared Calendar" to "calendar" and its sharing was removed, so it
is now private and safe to aggregate into.

Sources: the iCloud calendars, read-only. The Google primary is the sole
writer, so nothing is ever written back into iCloud and no event is
modified at its source.

The primary is deliberately NOT read. The engine merges a remote item into
an existing group item when exactly one item in the group carries the same
title. The primary holds 1751 events with 188 repeated titles, and nine
iCloud events share a title with a primary event whose title is unique
there -- 'Brett Dentist' on 2026-06-17 in iCloud against 2022-03-29 in the
primary. Reading the primary would put its events in the merge pool, those
nine would merge into them, and the push would then rewrite a real primary
event with an iCloud date. Write-only leaves all 1751 untouched.

Sarah Lynne PERSONAL (2384 events) and Modern Day Martial Arts are left
out of the group entirely.

Run inside the Task Hub container:

    docker exec -e PYTHONPATH=/app -w /app taskhub python3 /tmp/wire.py
"""

from sqlalchemy import select

from app.db.models import (
    Account,
    CollectionKind,
    ListMapping,
    RemoteList,
    SyncGroup,
)
from app.db.session import session_scope
from app.sync.engine import build_connector

GOOGLE_PRIMARY = "brett.gershon@gmail.com"

#: remote_list id -> (read_enabled, write_enabled, create_from_remote)
#:
#: The Radicale collection is the anchor of the group: it is where the
#: merged calendar lives inside Task Hub, and it round-trips UIDs, so a
#: second pass matches by UID rather than by title.
WIRING = {
    6: (True, True, True),    # Radicale 'Calendar' -- the anchor
    4: (False, True, False),  # Google primary -- write-only, the target
    7: (True, False, True),   # iCloud 'Family'
    8: (True, False, True),   # iCloud 'Project Time'
    9: (True, False, True),   # iCloud 'Personal'
    10: (True, False, True),  # iCloud 'Focus Blocks'
}

#: Lists that must not take part at all.
EXCLUDED = {
    2: "Sarah Lynne PERSONAL -- Sarah's own calendar, 2384 events, not ours to copy",
    3: "Holidays in United States -- subscribed read-only, not wanted",
    5: "Modern Day Martial Arts -- dropped on request",
    1: "Brett Gershon's list -- a task list, not a calendar",
}

with session_scope() as db:
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    if group is None:
        raise SystemExit("no calendar sync group")

    print(f"group {group.id} {group.name!r} enabled={group.enabled}")

    # --- refresh the Google list names the way 'Discover' does -------------
    google = db.execute(
        select(Account).where(Account.service == "google")
    ).scalars().first()
    connector = build_connector(db, google)
    for entry in connector.list_remote_lists():
        row = db.execute(
            select(RemoteList).where(
                RemoteList.account_id == google.id,
                RemoteList.remote_id == entry.remote_id,
            )
        ).scalar_one_or_none()
        if row is None:
            print(f"  + new list {entry.name!r} ({entry.kind.value})")
            db.add(RemoteList(
                account_id=google.id,
                remote_id=entry.remote_id,
                name=entry.name,
                kind=entry.kind,
                colour=entry.colour,
                is_default=entry.is_default,
                read_only=entry.read_only,
            ))
            continue
        if row.name != entry.name:
            print(f"  ~ renamed {row.name!r} -> {entry.name!r}")
        row.name = entry.name
        row.colour = entry.colour
        row.is_default = entry.is_default
        row.unavailable = False
    connector.close()

    # --- drop the mappings for lists that must not take part --------------
    for list_id, why in EXCLUDED.items():
        row = db.get(RemoteList, list_id)
        if row is None:
            continue
        for mapping in db.execute(
            select(ListMapping).where(ListMapping.remote_list_id == list_id)
        ).scalars().all():
            db.delete(mapping)
            print(f"  - removed mapping for {row.name!r}: {why}")
        row.sync_group_id = None
        row.read_enabled = False
        row.write_enabled = False

    # --- write the mappings ----------------------------------------------
    for list_id, (read, write, create) in WIRING.items():
        row = db.get(RemoteList, list_id)
        if row is None:
            print(f"  ! list {list_id} missing -- skipped")
            continue
        if row.kind != CollectionKind.CALENDAR:
            print(f"  ! list {list_id} ({row.name!r}) is not a calendar -- skipped")
            continue

        mapping = db.execute(
            select(ListMapping).where(
                ListMapping.remote_list_id == list_id,
                ListMapping.sync_group_id == group.id,
            )
        ).scalar_one_or_none()
        if mapping is None:
            mapping = ListMapping(remote_list_id=list_id, sync_group_id=group.id)
            db.add(mapping)
            print(f"  + mapping for {row.name!r}")
        before = (mapping.read_enabled, mapping.write_enabled, mapping.create_from_remote)
        mapping.read_enabled = read
        mapping.write_enabled = write
        mapping.create_from_remote = create
        # The target takes everything the group holds, so it carries no filter.
        mapping.write_from_list_ids = None
        if before != (read, write, create):
            print(f"    {row.name!r}: read {before[0]}->{read}, "
                  f"write {before[1]}->{write}, create {before[2]}->{create}")
        row.sync_group_id = group.id
        row.read_enabled = read
        row.write_enabled = write

    group.enabled = True
    print(f"group {group.id} enabled=True")

    db.commit()

    print()
    print("=== final state ===")
    for r in db.execute(
        select(ListMapping, RemoteList)
        .join(RemoteList, ListMapping.remote_list_id == RemoteList.id)
        .where(ListMapping.sync_group_id == group.id)
    ).all():
        m, rl = r
        print(f"  {rl.name!r:32} read={m.read_enabled} write={m.write_enabled} "
              f"create_from_remote={m.create_from_remote} "
              f"write_from={m.write_from_list_ids}")
