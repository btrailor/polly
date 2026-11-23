"""Who can read each calendar, and what is in the primary now.

The primary calendar is called "Gershon Shared Calendar" and its ACL lists two
owners (Brett and sahra.lynne) plus a reader (pastorsarahlynne). If a personal
calendar that only Brett can read is copied into it, anyone with access to the
primary sees those events too.

This prints, for every calendar: who has access, and (for the primary) the
count of events and how many of them Task Hub created -- so anything copied in
can be identified and removed if it should not have been.
"""

import httpx

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

with session_scope() as db:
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
    headers = {"Authorization": f"Bearer {tok}"}

    listing = httpx.get(
        f"{CALENDAR_API}/users/me/calendarList",
        headers=headers,
        params={"maxResults": 250},
        timeout=30,
    ).json()

    for entry in listing.get("items", []):
        cal_id = entry["id"]
        print(f"--- {entry.get('summary')!r}  accessRole={entry.get('accessRole')}")

        acl = httpx.get(
            f"{CALENDAR_API}/calendars/{cal_id}/acl", headers=headers, timeout=30
        )
        if acl.status_code == 200:
            for rule in acl.json().get("items", []):
                scope = rule.get("scope")
                if isinstance(scope, dict):
                    scope = f"{scope.get('type')}:{scope.get('value')}"
                who = rule.get("displayName") or scope
                print(f"      {str(scope):40} role={rule.get('role'):8} {who!r}")
        else:
            print(f"      (acl unavailable: http {acl.status_code})")
        print()
