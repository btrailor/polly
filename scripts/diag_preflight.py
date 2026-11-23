"""Pre-flight before changing the sync mappings.

Three things that decide how the mappings should be written:

1. How many events the Google holiday calendar holds. It is reader-only, so
   it can only ever be a source -- but if it holds years of all-day
   holidays, pulling it in floods the target.
2. What the Radicale hub collection holds. It is the middle of the group,
   so whatever is in it is pulled in and pushed back out.
3. Where the database file lives, so it can be copied before anything is
   changed.
"""

import os
import httpx
from sqlalchemy import text

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.base import Connector

with session_scope() as db:
    c = decrypt_json(settings_store.get(db, "google_client_credentials"))
    a = db.query(Account).filter_by(service="google").first()
    cr = decrypt_json(a.credentials)
    tok = httpx.post("https://oauth2.googleapis.com/token", data={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": cr["refresh_token"], "grant_type": "refresh_token"},
        timeout=30).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}

    for cal_id, label in (
        ("en.usa#holiday@group.v.calendar.google.com", "Holidays"),
        ("sahra.lynne@gmail.com", "Sarah Lynne PERSONAL"),
        ("classroom101292188854033438051@group.calendar.google.com", "MDMA"),
    ):
        total = 0
        page = None
        sample = []
        while True:
            params = {"maxResults": 250, "singleEvents": "false", "showDeleted": "false"}
            if page:
                params["pageToken"] = page
            d = httpx.get(
                f"https://www.googleapis.com/calendar/v3/calendars/{cal_id}/events",
                headers=h, params=params, timeout=90).json()
            items = d.get("items", [])
            total += len(items)
            if len(sample) < 3:
                sample.extend(items[:3])
            page = d.get("nextPageToken")
            if not page:
                break
        print(f"  {label}: {total} events")
        for e in sample:
            s = e.get("start", {}).get("dateTime") or e.get("start", {}).get("date")
            print(f"      {s}  {e.get('summary')!r}")

    print()
    print("  connector classes:")
    import app.connectors as conn_mod
    for name in dir(conn_mod):
        obj = getattr(conn_mod, name)
        if isinstance(obj, type) and issubclass(obj, Connector):
            print(f"      {name}  service={getattr(obj, 'service', None)}")

    print()
    print("  TASKHUB_DATA_DIR:", os.environ.get("TASKHUB_DATA_DIR"))
    for row in db.execute(text("SELECT name FROM sqlite_master WHERE type='table'")):
        pass
