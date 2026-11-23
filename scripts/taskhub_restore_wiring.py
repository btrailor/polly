"""Restore the calendar aggregation wiring, and make it survive a UI save.

What went wrong: the /sync page saves each account's rows from the ticked
boxes on its form. A ticked box means read AND write, and an unticked row
has its mapping deleted. The form has no way to say "read from this one,
write to that one", so saving the iCloud or umich page:

  * deleted the personal Google primary's mapping (it is on the OTHER
    account's row, so it was never ticked), and
  * deleted the iCloud lists that were unticked, and
  * turned the ticked iCloud lists into write targets.

So the wiring has to live somewhere the UI does not rewrite. It is kept
here as a script rather than as a one-off because it has to be re-applied
after any UI save, and because it is the only record of the intended
arrangement.

The arrangement:

  Radicale 'Calendar'         read + write   the anchor, the canonical store
  Google personal primary      write only     the target the tablet reads
  iCloud Family/Personal/...   read only      sources
  Google umich primary         read only      source

The target is write-only on purpose. The engine merges a remote item into
an existing group item when exactly one item in the group carries the same
title, so a readable target would let a source event sharing a title merge
into a real personal event and the push would then rewrite that event's
date. Keeping the target out of the merge pool is what protects it.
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

#: remote_list id -> (read, write, create_from_remote)
WIRING = {
    6: (True, True, True),     # Radicale 'Calendar' -- anchor
    4: (False, True, False),   # Google personal primary -- write-only target
    7: (True, False, True),    # iCloud Family
    8: (True, False, True),    # iCloud Project Time
    9: (True, False, True),    # iCloud Personal
    10: (True, False, True),   # iCloud Focus Blocks
    14: (True, False, True),   # Google umich primary -- read-only source
}

#: Lists that must not take part.
EXCLUDED = {
    1: "Brett Gershon's list -- a task list, not a calendar",
    2: "Sarah Lynne PERSONAL -- Sarah's own calendar",
    3: "Holidays in United States -- subscribed read-only",
    5: "Modern Day Martial Arts -- dropped on request",
    11: "My Tasks (umich) -- a task list, not a calendar",
    12: "Holidays in United States (umich) -- subscribed read-only",
    13: "Conf Room 200 -- room bookings",
    15: "Multipurpose Room -- room bookings",
    16: "Resed-HSG-Van -- vehicle bookings",
    17: "Zoe Gipson Vines -- a colleague's private calendar",
    18: "brianjs@umich.edu -- a colleague's private calendar",
    19: "M Housing Ops OOO -- other people's out-of-office entries",
    20: "danwr@umich.edu -- a colleague's private calendar",
    21: "dlennard@umich.edu -- a colleague's private calendar",
    22: "krohnal@umich.edu -- a colleague's private calendar",
    23: "Conf Room 108 -- room bookings",
}

with session_scope() as db:
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    if group is None:
        raise SystemExit("no calendar sync group")
    print(f"  group {group.id} {group.name!r}")

    # --- excluded lists --------------------------------------------------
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

    # --- the wiring -------------------------------------------------------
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
        before = (mapping.read_enabled, mapping.write_enabled,
                  mapping.create_from_remote)
        mapping.read_enabled = read
        mapping.write_enabled = write
        mapping.create_from_remote = create
        mapping.write_from_list_ids = None
        if before != (read, write, create):
            print(f"    {row.name!r}: {before} -> {(read, write, create)}")
        row.sync_group_id = group.id
        row.read_enabled = read
        row.write_enabled = write

    group.enabled = True
    db.commit()

    print()
    print("=== group members ===")
    for m, rl in db.execute(
        select(ListMapping, RemoteList)
        .join(RemoteList, ListMapping.remote_list_id == RemoteList.id)
        .where(ListMapping.sync_group_id == group.id)
        .order_by(RemoteList.id)
    ).all():
        acct = db.get(Account, rl.account_id)
        role = ("anchor" if acct.service.value == "radicale"
                else "TARGET" if m.write_enabled and not m.read_enabled
                else "source")
        print(f"  {acct.service.value:8} slot{acct.slot} {rl.name[:32]!r:34} "
              f"read={m.read_enabled} write={m.write_enabled}  [{role}]")
