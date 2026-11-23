"""Make Task Hub safe again, and explain the 1,799 -> 1,751 gap.

Two jobs:

1. SAFETY. Sarah Lynne PERSONAL is still mapped into the Calendar collection.
   The scheduler is running now (it did not before the container restart), so
   the next pass would copy her private events into the shared primary
   calendar again. Unmap it, and keep the group disabled until Brett decides
   which calendar is the right aggregation target.

2. ACCOUNTING. The primary calendar held 1,799 live events before the sync
   and holds 1,751 now. 295 copies were created and then removed, which
   accounts for the copies but not the 48. Candidates for the gap:
     - events the sync deleted outright (recurring-instance cancellations
       carry no `deleted` stamp, so they hide from a naive deleted-check),
     - events the sync rewrote in place,
     - events that were never there.
   Count the cancelled entries by creation time: anything cancelled but
   created BEFORE the sync window was Brett's own event, removed by the sync.

Usage:
    python3 make_safe_and_account.py [--re-enable-group]
"""

from __future__ import annotations

import argparse
import sys

import httpx
from sqlalchemy import text

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

PRIMARY = "brett.gershon@gmail.com"
SARAH = "sahra.lynne@gmail.com"
SARAH_ROW_NAME = "Sarah Lynne PERSONAL"
CUTOFF = "2026-11-06T03:30:00Z"


def access(db):
    client = decrypt_json(settings_store.get(db, "google_client_credentials"))
    account = db.query(Account).filter_by(service="google").first()
    creds = decrypt_json(account.credentials)
    tok = httpx.post(
        TOKEN,
        data={
            "client_id": client["client_id"],
            "client_secret": client["client_secret"],
            "refresh_token": creds["refresh_token"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    ).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def all_events(headers, cal_id: str) -> list[dict]:
    out: list[dict] = []
    page = None
    while True:
        params = {"maxResults": 250, "singleEvents": "false", "showDeleted": "true"}
        if page:
            params["pageToken"] = page
        data = httpx.get(
            f"{CALENDAR_API}/calendars/{cal_id}/events",
            headers=headers,
            params=params,
            timeout=60,
        ).json()
        out.extend(data.get("items", []))
        page = data.get("nextPageToken")
        if not page:
            return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--re-enable-group", action="store_true")
    args = ap.parse_args()

    with session_scope() as db:
        # ---- 1. unmap Sarah, keep the group paused ----
        rows = db.execute(
            text("SELECT id FROM remote_lists WHERE name = :n"), {"n": SARAH_ROW_NAME}
        ).fetchall()
        for (row_id,) in rows:
            deleted = db.execute(
                text(
                    "DELETE FROM list_mappings WHERE remote_list_id = :rid"
                ),
                {"rid": row_id},
            ).rowcount
            db.execute(
                text(
                    "UPDATE remote_lists SET read_enabled=0, write_enabled=0, "
                    "sync_group_id=NULL WHERE id=:rid"
                ),
                {"rid": row_id},
            )
            print(f"  unmapped {SARAH_ROW_NAME!r} (row {row_id}, {deleted} mapping(s) removed)")

        db.execute(text("UPDATE sync_groups SET enabled=0"))
        if args.re_enable_group:
            db.execute(text("UPDATE sync_groups SET enabled=1"))
        db.commit()

        print("  sync_groups enabled:",
              [tuple(r) for r in db.execute(text("SELECT name,enabled FROM sync_groups"))])
        print("  remaining mappings:")
        for r in db.execute(
            text(
                "SELECT r.name, m.read_enabled, m.write_enabled FROM list_mappings m "
                "JOIN remote_lists r ON r.id=m.remote_list_id ORDER BY r.name"
            )
        ):
            print("   ", tuple(r))

        # ---- 2. accounting for the gap ----
        headers = access(db)
        primary = all_events(headers, PRIMARY)
        live = [e for e in primary if e.get("status") != "cancelled"]
        cancelled = [e for e in primary if e.get("status") == "cancelled"]

        mine = [e for e in cancelled if (e.get("created") or "") < CUTOFF]
        theirs = [e for e in cancelled if (e.get("created") or "") >= CUTOFF]

        print(f"\n  primary: live={len(live)} cancelled={len(cancelled)}")
        print(f"  cancelled AND created before the sync (Brett's own): {len(mine)}")
        for e in mine[:60]:
            print(
                f"     created={e.get('created')} summary={e.get('summary')!r} "
                f"id={e.get('id')!r}"
            )
        print(f"  cancelled AND created during the sync (the copies): {len(theirs)}")

        # Compare against Task Hub's own record of the primary's events.
        linked = db.execute(
            text(
                "SELECT remote_id FROM item_links WHERE remote_list_id = "
                "(SELECT id FROM remote_lists WHERE remote_id=:rid)"
            ),
            {"rid": PRIMARY},
        ).fetchall()
        present = {e.get("id") for e in live}
        missing = [r[0] for r in linked if r[0] and r[0] not in present]
        print(f"\n  Task Hub links for the primary: {len(linked)}")
        print(f"  linked ids no longer live in the calendar: {len(missing)}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
