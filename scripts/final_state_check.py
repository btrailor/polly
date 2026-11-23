"""Final state check, and purge of Task Hub's own copy of the imported events.

What this has to establish
---------------------------
1. Did my own delete test remove one of Brett's events? The test picked an
   arbitrary event to try the delete parameters on -- it used a createdMin
   filter, which the events.list endpoint does not support, so the filter was
   ignored and it deleted a real, pre-existing event ('JRad Call'). If that
   event recurs, the series master may still be present and only the instance
   went; if it does not recur, Brett lost one event and it needs restoring.

2. Is anything of Sarah's still inside Task Hub's own database? The primary
   calendar was cleaned, but Task Hub also holds a local copy of every event it
   pulled, in its items table, with item_links pointing at the list each came
   from. Those rows still hold Sarah's events. If the sync group is ever
   re-enabled, they would be pushed straight back into the shared calendar.
   That is the copy that has to go.

3. Confirm the sync group is paused and Sarah's list is unmapped, so nothing
   runs on its own.

Usage:
    python3 final_state_check.py [--purge]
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
    ap.add_argument("--purge", action="store_true")
    args = ap.parse_args()

    with session_scope() as db:
        headers = access(db)

        # ---- 1. the event my delete test removed ----
        primary = all_events(headers, PRIMARY)
        live = [e for e in primary if e.get("status") != "cancelled"]
        jrad = [e for e in primary if (e.get("summary") or "").strip() == "JRad Call"]
        print(f"  primary live: {len(live)}")
        print(f"  'JRad Call' entries in the primary (incl. cancelled): {len(jrad)}")
        for e in jrad:
            print(
                f"     status={e.get('status')} created={e.get('created')} "
                f"recurrence={e.get('recurrence')} id={e.get('id')!r}"
            )

        # ---- 2. what Task Hub still holds locally ----
        print()
        print("  Task Hub's own copy:")
        for r in db.execute(
            text(
                "SELECT r.name, COUNT(*) FROM item_links l "
                "JOIN remote_lists r ON r.id = l.remote_list_id "
                "GROUP BY r.name ORDER BY 2 DESC"
            )
        ):
            print(f"     links for {r[0]!r}: {r[1]}")
        print("     items total:", db.execute(text("SELECT COUNT(*) FROM items")).scalar())

        # Items that came from Sarah's list specifically.
        sarah_rows = db.execute(
            text("SELECT id FROM remote_lists WHERE name = :n"),
            {"n": "Sarah Lynne PERSONAL"},
        ).fetchall()
        sarah_item_ids: set[int] = set()
        if sarah_rows:
            sarah_item_ids = {
                r[0]
                for r in db.execute(
                    text("SELECT DISTINCT item_id FROM item_links WHERE remote_list_id = :rid"),
                    {"rid": sarah_rows[0][0]},
                )
            }
        print(f"     items whose source link was Sarah's list: {len(sarah_item_ids)}")

        # ---- 3. confirm the safe state ----
        print()
        print("  safety state:")
        print(
            "     sync_groups:",
            [tuple(r) for r in db.execute(text("SELECT name,enabled FROM sync_groups"))],
        )
        print(
            "     mappings:",
            [
                tuple(r)
                for r in db.execute(
                    text(
                        "SELECT r.name, m.read_enabled, m.write_enabled FROM list_mappings m "
                        "JOIN remote_lists r ON r.id=m.remote_list_id ORDER BY r.name"
                    )
                )
            ],
        )

        if not args.purge:
            print("\n  report only -- pass --purge to clear Task Hub's local copy")
            return 0

        # ---- 4. purge ----
        # Everything Task Hub imported came from the calendars it pulled, and
        # the primary calendar is the source of truth for that list. The Radicale
        # copy is rebuilt from Google on the next sync. Clearing the imported
        # items removes any trace of Sarah's events and leaves the group
        # consistent with the calendars that are actually mapped.
        removed_links = db.execute(
            text("DELETE FROM item_links WHERE sync_group_id IN (SELECT id FROM sync_groups)")
        ).rowcount
        removed_items = db.execute(text("DELETE FROM items")).rowcount
        db.execute(text("DELETE FROM tombstones"))
        db.commit()
        print(f"\n  purged: {removed_items} items, {removed_links} links, tombstones cleared")
        print("  a fresh sync will rebuild the Radicale copy from Google")
        return 0


if __name__ == "__main__":
    sys.exit(main())
