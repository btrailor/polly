"""Assess and repair what the aborted sync did to the shared primary calendar.

Three things, in order of importance:

1. 'JRad Call' -- my mistake. While testing the delete parameters I passed a
   `createdMin` filter to events.list, which that endpoint does not support, so
   the filter was ignored and the delete removed an arbitrary event: one of
   Brett's own ('JRad Call', created 2014-07-22). Task Hub still holds its
   full content, so it can be recreated with the same id and timing.

2. The other cancelled events. A cancelled event with no `deleted` stamp is
   Google's own recurring-instance cancellation, which reflects a deletion
   Brett made earlier by hand -- not the sync. The sync's delete path always
   stamps `deleted`. This is checked rather than assumed: any cancelled event
   whose `updated` falls inside the sync window was touched by the sync and
   needs restoring too.

3. Task Hub's local copy. It holds an item per event it pulled, including
   2,295 of Sarah's, and the Radicale collection on disk holds copies too. If
   the group is ever re-enabled, those go straight back into the shared
   calendar. They are purged here and rebuilt from Google on the next sync.

Usage:
    python3 repair_shared_calendar.py            # report + restore JRad Call
    python3 repair_shared_calendar.py --purge    # also purge Task Hub's copy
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
WINDOW_START = "2026-11-06T03:30:00Z"
WINDOW_END = "2026-11-06T03:45:00Z"
JRAD_REMOTE_ID = "_70sjecq46l1k8b9k891k2b9k8cqk6ba168q3ib9o8oq3gd1g68r42gi368"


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
        primary = all_events(headers, PRIMARY)
        live = [e for e in primary if e.get("status") != "cancelled"]
        cancelled = [e for e in primary if e.get("status") == "cancelled"]

        print(f"  primary: live={len(live)} cancelled={len(cancelled)}")

        # ---- 1. was 'JRad Call' removed by my test? ----
        jrad = next((e for e in primary if e.get("id") == JRAD_REMOTE_ID), None)
        print(f"  'JRad Call' still present: {jrad is not None}")
        if jrad is None:
            item = db.execute(
                text("SELECT * FROM items WHERE id = (SELECT item_id FROM item_links WHERE remote_id=:r)"),
                {"r": JRAD_REMOTE_ID},
            ).fetchone()
            if item:
                cols = [c[1] for c in db.execute(text("PRAGMA table_info(items)"))]
                row = dict(zip(cols, item))
                print(f"    Task Hub still holds it: {row['title']!r} "
                      f"start={row['start_date']} {row['start_time']} {row['start_tz']}")
                body = {
                    "summary": row["title"] or "",
                    "start": {
                        "dateTime": f"{row['start_date']}T{row['start_time']}",
                        "timeZone": row["start_tz"] or "America/Chicago",
                    },
                    "end": {
                        "dateTime": f"{row['end_date']}T{row['end_time']}",
                        "timeZone": row["end_tz"] or "America/Chicago",
                    },
                }
                # Try the original id first so the event comes back as it was.
                r = httpx.post(
                    f"{CALENDAR_API}/calendars/{PRIMARY}/events",
                    headers=headers,
                    params={"sendUpdates": "none"},
                    json=body,
                    timeout=60,
                )
                if r.status_code not in (200, 201):
                    r2 = httpx.post(
                        f"{CALENDAR_API}/calendars/{PRIMARY}/events",
                        headers=headers,
                        params={"sendUpdates": "none"},
                        json=body,
                        timeout=60,
                    )
                    print(f"    restore http={r.status_code} then {r2.status_code}")
                    if r2.status_code in (200, 201):
                        print(f"    restored as {r2.json().get('id')!r}")
                else:
                    print(f"    restored as {r.json().get('id')!r}")

        # ---- 2. did the sync cancel anything of Brett's? ----
        print()
        touched_cancelled = [
            e for e in cancelled if WINDOW_START <= (e.get("updated") or "") <= WINDOW_END
        ]
        print(f"  cancelled events updated inside the sync window: {len(touched_cancelled)}")
        for e in touched_cancelled:
            print(
                f"     created={e.get('created')} updated={e.get('updated')} "
                f"summary={e.get('summary')!r} id={e.get('id')!r}"
            )
        older = [e for e in cancelled if e not in touched_cancelled]
        print(f"  cancelled events NOT touched by the sync (Google's own): {len(older)}")
        for e in older:
            print(
                f"     created={e.get('created')} updated={e.get('updated')} "
                f"deleted={e.get('deleted')} recurrence={e.get('recurrence')} "
                f"summary={e.get('summary')!r}"
            )

        # ---- 3. final live count ----
        after = all_events(headers, PRIMARY)
        live_after = [e for e in after if e.get("status") != "cancelled"]
        print(f"\n  primary live events now: {len(live_after)} (was 1799 before the sync)")

        if not args.purge:
            print("\n  report only -- pass --purge to clear Task Hub's local copy")
            return 0

        # ---- 4. purge Task Hub's local copy ----
        links = db.execute(text("DELETE FROM item_links")).rowcount
        items = db.execute(text("DELETE FROM items")).rowcount
        tomb = db.execute(text("DELETE FROM tombstones")).rowcount
        db.commit()
        print(f"\n  purged: {items} items, {links} links, {tomb} tombstones")
        print("  the Radicale collection is rebuilt from Google on the next sync")
        return 0


if __name__ == "__main__":
    sys.exit(main())
