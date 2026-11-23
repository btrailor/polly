"""Snapshot a Google calendar's events so a change can be verified afterwards.

Writes one JSON object per event -- id, summary, start, end, iCalUID,
recurrence -- so that a later snapshot can be diffed against it. Used to
prove that adding a sync target changed only what it was meant to change:
the events that were already there keep their id, start and end.
"""

import json
import sys

import httpx

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json


def endpoint(entry):
    start = entry.get("start", {})
    end = entry.get("end", {})
    return (
        start.get("dateTime") or start.get("date"),
        end.get("dateTime") or end.get("date"),
        start.get("timeZone"),
    )


with session_scope() as db:
    c = decrypt_json(settings_store.get(db, "google_client_credentials"))
    a = db.query(Account).filter_by(service="google").first()
    cr = decrypt_json(a.credentials)
    tok = httpx.post("https://oauth2.googleapis.com/token", data={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": cr["refresh_token"], "grant_type": "refresh_token"},
        timeout=30).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}

    calendar_id = sys.argv[1] if len(sys.argv) > 1 else "brett.gershon@gmail.com"
    out = []
    page = None
    while True:
        params = {"maxResults": 2500, "singleEvents": "false", "showDeleted": "false"}
        if page:
            params["pageToken"] = page
        d = httpx.get(
            f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events",
            headers=h, params=params, timeout=120).json()
        for e in d.get("items", []):
            s, en, tz = endpoint(e)
            out.append({
                "id": e.get("id"),
                "summary": e.get("summary"),
                "start": s,
                "end": en,
                "timeZone": tz,
                "iCalUID": e.get("iCalUID"),
                "recurrence": e.get("recurrence") or [],
                "created": e.get("created"),
            })
        page = d.get("nextPageToken")
        if not page:
            break

json.dump(out, sys.stdout, indent=1, sort_keys=True)
print()
print(f"# {len(out)} events", file=sys.stderr)
