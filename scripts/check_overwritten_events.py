"""Check whether the sync OVERWROTE any of Brett's own events in place.

Deleting the created copies removes the events Task Hub made. It does not
undo the case where Task Hub matched one of Sarah's events to one of Brett's by
title, merged them, and pushed Sarah's version over Brett's original event --
an update, not a create. Those originals still exist, with Sarah's content in
them, and they are still in the shared calendar.

The tell: Google stamps every event with `updated`. Anything in the primary
calendar whose `updated` falls inside the sync window was rewritten by the
sync. Nothing Brett did by hand in that window -- the sync ran 03:30-03:38 on
2026-11-06, and the tablet and his own calendar were untouched.

Also counts genuinely cancelled events (deleted= timestamp set), which the
earlier showDeleted=false counts could not see.

Usage:
    python3 check_overwritten_events.py
"""

from __future__ import annotations

import httpx

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

PRIMARY = "brett.gershon@gmail.com"
SARAH = "sahra.lynne@gmail.com"

# The sync ran 2026-11-06 03:30:37Z to 03:37:56Z.
WINDOW_START = "2026-11-06T03:30:00Z"
WINDOW_END = "2026-11-06T03:45:00Z"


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
    with session_scope() as db:
        headers = access(db)

        primary = all_events(headers, PRIMARY)
        live = [e for e in primary if e.get("status") != "cancelled"]
        cancelled = [e for e in primary if e.get("status") == "cancelled"]

        print(f"  primary events (incl. cancelled): {len(primary)}")
        print(f"  live                            : {len(live)}")
        print(f"  cancelled                       : {len(cancelled)}")

        # Events Google reports as deleted, with a real deletion timestamp.
        really_deleted = [e for e in cancelled if e.get("deleted")]
        print(f"  of the cancelled, actually deleted (has a `deleted` stamp): {len(really_deleted)}")
        for e in really_deleted:
            print(
                f"     created={e.get('created')} deleted={e.get('deleted')} "
                f"summary={e.get('summary')!r}"
            )

        # Events rewritten during the sync window.
        touched = [
            e
            for e in live
            if WINDOW_START <= (e.get("updated") or "") <= WINDOW_END
        ]
        print(f"\n  live events whose `updated` falls inside the sync window: {len(touched)}")
        for e in touched[:40]:
            print(
                f"     updated={e.get('updated')} created={e.get('created')} "
                f"summary={e.get('summary')!r} id={e.get('id')!r}"
            )

        # Do any of the touched events also exist in Sarah's calendar? Those are
        # the ones whose content was replaced by hers.
        sarah = all_events(headers, SARAH)
        sarah_keys = {
            ((e.get("summary") or "").strip().casefold(),
             (e.get("start") or {}).get("dateTime") or (e.get("start") or {}).get("date") or "")
            for e in sarah
            if e.get("status") != "cancelled"
        }
        matches = 0
        for e in touched:
            k = (
                (e.get("summary") or "").strip().casefold(),
                (e.get("start") or {}).get("dateTime") or (e.get("start") or {}).get("date") or "",
            )
            if k in sarah_keys:
                matches += 1
        print(f"\n  of the touched events, {matches} also exist in Sarah's calendar")
        print("  (those are the ones whose title/start now match hers)")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
