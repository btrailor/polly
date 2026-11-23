"""Persist Google's accessRole into remote_lists.read_only.

Task Hub's connector sets read_only from Google's accessRole when it lists
calendars, but the discover route never writes that flag onto the row it
creates. So a calendar Brett can only read from -- someone else's, or a
subscribed holiday calendar -- is stored as writable. That matters because
the mapping save route decides write-back with:

    mapping.write_enabled = wanted["write"] and not (target and target.read_only)

With read_only left false, ticking a collection also enables write-back into a
calendar Google will refuse to write to, and every sync then fails on it.

This reads the calendar list from Google's API (the source of truth for
accessRole) and syncs the flag onto the stored rows. Idempotent: re-running it
after a refresh corrects the rows again.
"""

import httpx

from app.db import settings_store
from app.db.models import Account, RemoteList
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

with session_scope() as db:
    client = decrypt_json(settings_store.get(db, "google_client_credentials"))
    account = db.query(Account).filter_by(service="google").first()

    creds = decrypt_json(account.credentials)
    r = httpx.post(
        TOKEN,
        data={
            "client_id": client["client_id"],
            "client_secret": client["client_secret"],
            "refresh_token": creds["refresh_token"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    r.raise_for_status()
    access = r.json()["access_token"]

    r2 = httpx.get(
        f"{CALENDAR_API}/users/me/calendarList",
        headers={"Authorization": f"Bearer {access}"},
        params={"maxResults": 250},
        timeout=30,
    )
    r2.raise_for_status()

    roles = {}
    for entry in r2.json().get("items", []):
        roles[entry["id"]] = entry.get("accessRole", "reader")

    changed = 0
    for row in db.query(RemoteList).filter_by(account_id=account.id).all():
        role = roles.get(row.remote_id)
        if role is None:
            continue
        want = role in ("reader", "freeBusyReader")
        if bool(row.read_only) != want:
            row.read_only = want
            changed += 1
            print(f"  {row.name!r}: read_only -> {want} (accessRole={role})")
    db.commit()
    print(f"  updated {changed} row(s)")
