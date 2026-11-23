"""Final safety checks on the shared primary calendar, then remove the copies.

Two things were not checked before the calendars were wired, and both matter:

1. Did the sync DELETE any of Brett's own events? The earlier count used
   showDeleted=false, so a deletion would be invisible to it. Google keeps
   deleted events with status="cancelled" and a `deleted` timestamp, so they
   are visible with showDeleted=true. This is the same failure class as the
   2026-11-03 Reminders incident, so it gets checked explicitly.

2. Does the third party who can read the shared calendar -- the reader
   pastorsarahlynne@gmail.com -- also have access to Sarah's PERSONAL
   calendar? If not, then copying Sarah's private events into the shared
   calendar exposed them to someone who could not otherwise see them, which is
   the actual privacy problem and the reason to undo it.

Then, with --apply, delete only the events confirmed to be copies: created
inside the sync window AND matching an event in Sarah's calendar on
(title, start). Task Hub creates a NEW event per copied item, so the copies
carry fresh iCalUIDs and cannot be matched that way -- title+start is the
reliable pair. Anything not confirmed by both signals is left alone.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict

import httpx

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

PRIMARY = "brett.gershon@gmail.com"
SARAH = "sahra.lynne@gmail.com"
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


def all_events(headers, cal_id: str, show_deleted: bool = False) -> list[dict]:
    out: list[dict] = []
    page = None
    while True:
        params = {
            "maxResults": 250,
            "singleEvents": "false",
            "showDeleted": "true" if show_deleted else "false",
        }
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


def key_of(event: dict) -> tuple:
    start = event.get("start") or {}
    return (
        (event.get("summary") or "").strip().casefold(),
        start.get("dateTime") or start.get("date") or "",
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    with session_scope() as db:
        headers = access(db)

        # --- check 1: anything deleted from the primary calendar? ---
        with_deleted = all_events(headers, PRIMARY, show_deleted=True)
        cancelled = [e for e in with_deleted if e.get("status") == "cancelled"]
        print(f"  primary events incl. deleted : {len(with_deleted)}")
        print(f"  cancelled (deleted) events    : {len(cancelled)}")
        mine_deleted = [
            e for e in cancelled if (e.get("created") or "") < CUTOFF
        ]
        print(f"  of those, created BEFORE the sync (Brett's own): {len(mine_deleted)}")
        for e in mine_deleted[:20]:
            print(
                f"     created={e.get('created')} deleted={e.get('deleted')} "
                f"summary={e.get('summary')!r}"
            )

        # --- check 2: who can see Sarah's personal calendar? ---
        print()
        for cal_id, label in ((SARAH, "Sarah Lynne PERSONAL"), (PRIMARY, "Gershon Shared Calendar")):
            acl = httpx.get(
                f"{CALENDAR_API}/calendars/{cal_id}/acl", headers=headers, timeout=30
            )
            print(f"  ACL of {label!r}:")
            if acl.status_code != 200:
                print(f"     unavailable (http {acl.status_code})")
                continue
            for rule in acl.json().get("items", []):
                scope = rule.get("scope")
                if isinstance(scope, dict):
                    scope = f"{scope.get('type')}:{scope.get('value')}"
                print(f"     {str(scope):42} role={rule.get('role')}")

        # --- removal ---
        print()
        primary_events = all_events(headers, PRIMARY)
        sarah_index: dict[tuple, list[dict]] = defaultdict(list)
        for e in all_events(headers, SARAH):
            sarah_index[key_of(e)].append(e)

        candidates = [
            e for e in primary_events if (e.get("created") or "") >= CUTOFF
        ]
        confirmed = [e for e in candidates if sarah_index.get(key_of(e))]
        unmatched = [e for e in candidates if not sarah_index.get(key_of(e))]
        print(f"  copies to remove : {len(confirmed)}")
        print(f"  unmatched (kept) : {len(unmatched)}")

        if not args.apply:
            print("\n  report only -- pass --apply to remove")
            return 0

        removed = 0
        failed = 0
        for e in confirmed:
            resp = httpx.delete(
                f"{CALENDAR_API}/calendars/{PRIMARY}/events/{e['id']}",
                headers=headers,
                # sendUpdates only. Passing sendNotifications too is rejected by
                # the API with 400 "Invalid boolean value: 'none'" -- that
                # parameter belongs on insert/update, not delete.
                params={"sendUpdates": "none"},
                timeout=60,
            )
            if resp.status_code in (200, 204):
                removed += 1
            else:
                failed += 1
                print(f"     delete failed {e.get('id')!r} http={resp.status_code}")
        print(f"\n  removed {removed} copied event(s); {failed} failure(s)")

        after = all_events(headers, PRIMARY)
        print(f"  primary events now: {len(after)}")
        return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
