"""Count events per calendar and inspect the primary calendar's sharing.

Two questions worth answering before anything is written into the primary:

1. How many events does each calendar hold? A first sync pulls every event
   (no time window on a cold pull), and all of them get written into the
   primary. 4000 items were pulled before the run was interrupted, so the
   volume needs to be known.

2. Who can see the primary calendar? "Gershon Shared Calendar" has accessRole
   "owner" -- Brett owns it -- but the name says shared. If other people can
   read it, copying another person's personal calendar into it would expose
   that person's events to all of them.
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
    access = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {access}"}

    listing = httpx.get(
        f"{CALENDAR_API}/users/me/calendarList",
        headers=headers,
        params={"maxResults": 250},
        timeout=30,
    ).json()

    for entry in listing.get("items", []):
        cal_id = entry["id"]
        print(f"--- {entry.get('summary')!r}  id={cal_id!r}")
        print(f"    accessRole={entry.get('accessRole')} primary={entry.get('primary')}")

        # Count events with a pagination loop.
        total = 0
        page = None
        while True:
            params = {"maxResults": 250, "singleEvents": "false", "showDeleted": "false"}
            if page:
                params["pageToken"] = page
            resp = httpx.get(
                f"{CALENDAR_API}/calendars/{cal_id}/events",
                headers=headers,
                params=params,
                timeout=60,
            )
            data = resp.json()
            total += len(data.get("items", []))
            page = data.get("nextPageToken")
            if not page:
                break
        print(f"    events (not deleted, not expanded): {total}")

        # Who else can see it?
        if entry.get("primary"):
            acl = httpx.get(
                f"{CALENDAR_API}/calendars/{cal_id}/acl",
                headers=headers,
                timeout=30,
            )
            if acl.status_code == 200:
                print("    SHARED WITH:")
                for rule in acl.json().get("items", []):
                    scope = rule.get("scope")
                    if isinstance(scope, dict):
                        scope = scope.get("type", "?") + ":" + str(scope.get("value", ""))
                    print(
                        f"       scope={str(scope):34} "
                        f"role={str(rule.get('role')):8} "
                        f"{rule.get('displayName') or rule.get('id')!r}"
                    )
            else:
                print(f"    acl http={acl.status_code}")
        print()
