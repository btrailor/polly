"""Wire the umich work account's primary calendar in as a read-only source.

The account is connected (Google slot 1 -- the slot number is only a
per-service label and carries no meaning). Its calendar inventory holds
twelve calendars, and only one of them is Brett's own work calendar:

  bgershon@umich.edu          his primary, 403 events   -> wire
  M Housing Ops Out of Office other people's OOO        -> leave out
  3 room calendars            room bookings             -> leave out
  5 colleagues' calendars     other people's schedules  -> leave out
  Holidays in United States  subscribed, empty         -> leave out

The colleagues' calendars in particular are other people's private
schedules: they are visible to Brett through a shared calendar, not his
to publish onto a personal device. They stay unmapped.

The umich primary is a SOURCE, not a target. It is read-only, and it is
never written to. The Google personal primary stays the only writer.

The merge hazard was measured first: of the umich primary's events, 377
match no title in the group at all and none matches a title that exactly
one group item carries, so no umich event can merge into an iCloud item
and rewrite its date.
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

UMICH_CALENDAR = "bgershon@umich.edu"

#: remote_list ids that must NOT take part, and why.
EXCLUDED = {
    12: "Holidays in United States -- subscribed read-only, empty",
    13: "Conf Room 200 -- room bookings, not Brett's events",
    15: "Multipurpose Room -- room bookings, not Brett's events",
    16: "Resed-HSG-Van -- vehicle bookings, not Brett's events",
    17: "Zoe Gipson Vines -- a colleague's private calendar",
    18: "brianjs@umich.edu -- a colleague's private calendar",
    19: "M Housing Ops OOO -- other people's out-of-office entries",
    20: "danwr@umich.edu -- a colleague's private calendar",
    21: "dlennard@umich.edu -- a colleague's private calendar",
    22: "krohnal@umich.edu -- a colleague's private calendar",
    23: "Conf Room 108 -- room bookings, not Brett's events",
    11: "My Tasks -- a task list, not a calendar",
}

with session_scope() as db:
    group = db.execute(
        select(SyncGroup).where(SyncGroup.kind == CollectionKind.CALENDAR)
    ).scalar_one_or_none()
    if group is None:
        raise SystemExit("no calendar sync group")

    umich = db.execute(
        select(Account).where(
            Account.service == "google", Account.slot == 1
        )
    ).scalar_one_or_none()
    if umich is None:
        raise SystemExit("no google account in slot 1")
    print(f"  group {group.id} {group.name!r}; umich account {umich.id} "
          f"({umich.remote_identity})")

    # --- the one calendar to wire ----------------------------------------
    target = db.execute(
        select(RemoteList).where(
            RemoteList.account_id == umich.id,
            RemoteList.remote_id == UMICH_CALENDAR,
        )
    ).scalar_one_or_none()
    if target is None:
        raise SystemExit(f"umich calendar {UMICH_CALENDAR!r} not discovered yet")

    mapping = db.execute(
        select(ListMapping).where(
            ListMapping.remote_list_id == target.id,
            ListMapping.sync_group_id == group.id,
        )
    ).scalar_one_or_none()
    if mapping is None:
        mapping = ListMapping(remote_list_id=target.id, sync_group_id=group.id)
        db.add(mapping)
        print(f"  + mapping for {target.name!r}")
    mapping.read_enabled = True
    mapping.write_enabled = False
    mapping.create_from_remote = True
    mapping.write_from_list_ids = None
    target.sync_group_id = group.id
    target.read_enabled = True
    target.write_enabled = False
    print(f"    {target.name!r}: read=True, write=False (read-only source)")

    # --- everything else on that account stays out ------------------------
    for list_id, why in EXCLUDED.items():
        row = db.get(RemoteList, list_id)
        if row is None:
            continue
        for m in db.execute(
            select(ListMapping).where(ListMapping.remote_list_id == list_id)
        ).scalars().all():
            db.delete(m)
            print(f"  - removed mapping for {row.name!r}: {why}")
        row.sync_group_id = None
        row.read_enabled = False
        row.write_enabled = False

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
        print(f"  {acct.service.value:8} slot{acct.slot}  {rl.name[:34]!r:36} "
              f"read={m.read_enabled} write={m.write_enabled}")
