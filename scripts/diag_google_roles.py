import httpx

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json

TOKEN = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"

with session_scope() as db:
    client = decrypt_json(settings_store.get(db, "google_client_credentials"))
    account = db.query(Account).filter_by(slot=2).first()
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
    print("token refresh http:", r.status_code)
    access = r.json()["access_token"]

    r2 = httpx.get(
        f"{CALENDAR_API}/users/me/calendarList",
        headers={"Authorization": f"Bearer {access}"},
        params={"maxResults": 250},
        timeout=30,
    )
    print("calendarList http:", r2.status_code)
    print()
    for entry in r2.json().get("items", []):
        print(
            f"  primary={str(entry.get('primary')):5} "
            f"accessRole={str(entry.get('accessRole')):16} "
            f"selected={str(entry.get('selected')):5} "
            f"{entry.get('summary')!r}  id={entry.get('id')!r}"
        )
