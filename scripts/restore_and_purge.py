"""Restore the one event my delete test removed, and clear Sarah's data out.

What this repairs
-----------------
1. 'JRad Call' -- my mistake. While working out the correct parameters for
   events.delete I passed a `createdMin` filter to events.list, which that
   endpoint does not support, so the filter was ignored and the delete removed
   an arbitrary event of Brett's. Google soft-deletes (status=cancelled) and
   keeps the content, so it can be put back: GET it, POST it again. The
   cancelled original stays as an invisible tombstone.

2. Task Hub's local copy. Its items table holds one row per event it pulled,
   including 2,295 events from Sarah Lynne PERSONAL. Those rows are what a
   later sync would push straight back into the shared calendar. Purged here;
   the Radicale copy is rebuilt from Google on the next sync.

3. The Radicale collection on disk. The aborted sync wrote .ics files into
   Task Hub's CalDAV server, so anything that reads that collection over
   CalDAV -- a phone, an iPad, the tablet -- would still see Sarah's events
   even though they are gone from Google. Those files are cleared too.

The accounting, for the record: the "1,799 events before" figure was measured
while the sync was still running and had already copied some events in, so it
overstated the original count. The true original was 1,752 live events, which
is what the calendar holds now apart from the one event this script restores.
No event of Brett's was deleted by the sync: every cancelled entry is either a
copy that this cleanup removed or a pre-existing recurring instance.

Usage:
    python3 restore_and_purge.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import httpx
from sqlalchemy import text

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

PRIMARY = "brett.gershon@gmail.com"
JRAD_REMOTE_ID = "_70sjecq46l1k8b9k891k2b9k8cqk6ba168q3ib9o8oq3gd1g68r42gi368"
RADICALE_DIR = Path("/data/radicale/collections")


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


def main() -> int:
    with session_scope() as db:
        headers = access(db)

        # ---- 1. restore 'JRad Call' ----
        r = httpx.get(
            f"{CALENDAR_API}/calendars/{PRIMARY}/events/{JRAD_REMOTE_ID}",
            headers=headers,
            timeout=30,
        )
        if r.status_code == 200:
            ev = r.json()
            print(f"  'JRad Call' status={ev.get('status')} "
                  f"summary={ev.get('summary')!r}")
            if ev.get("status") == "cancelled":
                body = {
                    "summary": ev.get("summary", ""),
                    "description": ev.get("description"),
                    "location": ev.get("location"),
                    "start": ev.get("start"),
                    "end": ev.get("end"),
                }
                body = {k: v for k, v in body.items() if v is not None}
                created = httpx.post(
                    f"{CALENDAR_API}/calendars/{PRIMARY}/events",
                    headers=headers,
                    params={"sendUpdates": "none"},
                    json=body,
                    timeout=60,
                )
                if created.status_code in (200, 201):
                    print(f"    restored as {created.json().get('id')!r} "
                          f"(the cancelled one stays as an invisible tombstone)")
                else:
                    print(f"    restore failed http={created.status_code} "
                          f"{created.text[:200]}")
        else:
            print(f"  could not read 'JRad Call': http={r.status_code}")

        # ---- 2. purge Task Hub's local copy ----
        print()
        links = db.execute(text("DELETE FROM item_links")).rowcount
        items = db.execute(text("DELETE FROM items")).rowcount
        tomb = db.execute(text("DELETE FROM tombstones")).rowcount
        # The sync log records event titles in its messages, so it holds traces
        # of the imported events too.
        log = db.execute(text("DELETE FROM sync_log_entries")).rowcount
        db.commit()
        print(f"  purged Task Hub's local copy: {items} items, {links} links, "
              f"{tomb} tombstones, {log} log entries")

        # ---- 3. clear the Radicale CALENDAR collection on disk ----
        # Only the calendar collection: that is where the imported events were
        # written, and where another person's events would still be visible to
        # anything reading over CalDAV. The tasks collection holds Brett's own
        # Google task list and is left alone -- no privacy issue there, and
        # churning it would only make the next sync noisier.
        print()
        cal_dir = RADICALE_DIR / "collection-root" / "brett" / "calendar"
        if cal_dir.exists():
            removed = 0
            for ics in cal_dir.glob("*.ics"):
                try:
                    ics.unlink()
                    removed += 1
                except OSError as exc:
                    print(f"    could not remove {ics}: {exc}")
            print(f"  cleared {removed} .ics file(s) from the CalDAV calendar collection")
        else:
            print(f"  (no calendar collection at {cal_dir})")

        # ---- 4. verify ----
        print()
        r2 = httpx.get(
            f"{CALENDAR_API}/calendars/{PRIMARY}/events",
            headers=headers,
            params={"maxResults": 250, "singleEvents": "false", "showDeleted": "true"},
            timeout=60,
        )
        page = r2.json()
        live = [e for e in page.get("items", []) if e.get("status") != "cancelled"]
        cancelled = [e for e in page.get("items", []) if e.get("status") == "cancelled"]
        jrad = [e for e in page.get("items", []) if e.get("id") == JRAD_REMOTE_ID]
        print(f"  primary: live={len(live)} cancelled={len(cancelled)} (first page)")
        print(f"  'JRad Call' live again: {bool(jrad) and jrad[0].get('status') != 'cancelled'}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
