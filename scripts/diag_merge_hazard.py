"""Pre-flight before writing the sync mappings.

Two hazards are measured here, because both can silently damage real data
once the group is enabled.

1. Title-match merge. On first contact between two services that already
   hold the same event, the engine falls back to matching by title, and it
   merges when EXACTLY ONE existing item in the group carries that title.
   A calendar is full of repeated titles ('Mtr Katherine' appears five
   times), and two different events that merely share a title -- a dentist
   appointment in the primary and a different dentist appointment in
   iCloud -- would be merged into one item. The merged item keeps the
   primary's UID, so the push would rewrite the primary's real event with
   the iCloud event's date. The merge itself is not the bug; the push of
   the merged result into the primary is.

2. The Radicale hub. It is the middle of the group and a writable member,
   so whatever it holds is pulled in and pushed back out. If it already
   holds copies of the primary's events, the first sync writes thousands
   of events.

Also prints where the database lives, so it can be copied before any of
this is changed.
"""

import collections
import os

import caldav
import httpx

from app.config import load_runtime_config
from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector
from app.services.ical_model import parse_calendar

cfg = load_runtime_config()


def norm(text) -> str:
    return (text or "").strip().casefold()


def start_key(value) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


with session_scope() as db:
    creds = settings_store.get(db, "google_client_credentials")
    c = decrypt_json(creds)
    a = db.query(Account).filter_by(service="google").first()
    cr = decrypt_json(a.credentials)
    tok = httpx.post("https://oauth2.googleapis.com/token", data={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": cr["refresh_token"], "grant_type": "refresh_token"},
        timeout=30).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}

    primary = httpx.get(
        "https://www.googleapis.com/calendar/v3/calendars/brett.gershon@gmail.com/events",
        headers=h, params={"maxResults": 2500, "singleEvents": "false", "showDeleted": "false"},
        timeout=90).json().get("items", [])

    by_title = collections.defaultdict(list)
    for e in primary:
        s = e.get("start", {}).get("dateTime") or e.get("start", {}).get("date")
        by_title[norm(e.get("summary"))].append((s, e.get("iCalUID")))

    dupes = {t: v for t, v in by_title.items() if len(v) > 1}
    print(f"  primary: {len(primary)} events, {len(by_title)} distinct titles")
    print(f"  primary titles held more than once: {len(dupes)}")
    for t, v in list(dupes.items())[:6]:
        print(f"      {t!r} x{len(v)}  {[s for s, _ in v]}")

    # --- Radicale hub contents -------------------------------------------
    print()
    print("  === Radicale hub ===")
    rad_acct = db.query(Account).filter_by(service="radicale").first()
    rcreds = decrypt_json(rad_acct.credentials)
    ruser = rcreds.get("username") or ""
    rpw = rcreds.get("password") or rcreds.get("secret") or ""
    client = caldav.DAVClient(url=cfg.radicale_url, username=ruser, password=rpw)
    for cid in ("calendar", "tasks"):
        url = f"{cfg.radicale_url.rstrip('/')}/{ruser}/{cid}/"
        try:
            cal = caldav.Calendar(client=client, url=url)
            objs = cal.events()
            titles = []
            for obj in objs:
                try:
                    parsed = parse_calendar(obj.data)
                except Exception:  # noqa: BLE001
                    continue
                for rec, comp in parsed:
                    if comp == "VEVENT":
                        titles.append((rec.start_date, rec.title, rec.uid))
            print(f"    {url} -> {len(titles)} events")
            for sd, title, uid in sorted(titles, key=lambda t: str(t[0]))[:15]:
                print(f"        {sd}  {title!r}  uid={uid}")
            if len(titles) > 15:
                print(f"        ... and {len(titles) - 15} more")
            # Does the hub already hold copies of the primary's events?
            hub_uids = {u for _, _, u in titles}
            hub_keys = {(norm(t), start_key(sd)) for sd, t, _ in titles}
            shared_uid = sum(1 for _, _, u in titles if u in {
                e.get("iCalUID") for e in primary})
            shared_key = sum(1 for sd, t, _ in titles
                             if (norm(t), start_key(sd)) in {
                                 (norm(e.get("summary")),
                                  e.get("start", {}).get("dateTime") or e.get("start", {}).get("date"))
                                 for e in primary})
            print(f"        overlap with primary: {shared_uid} by uid, {shared_key} by title+start")
        except Exception as exc:  # noqa: BLE001
            print(f"    {url} -> error {type(exc).__name__}: {exc}")

    # --- Title-match hazard for the iCloud sources ------------------------
    print()
    print("  === iCloud title-match hazard vs primary ===")
    apple = db.query(Account).filter_by(service="apple").first()
    acreds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, acreds, apple.sync_state)
    conn._connect()
    for cal in conn._principal.calendars():
        name = str(getattr(cal, "name", "?"))
        if name not in ("Family", "Personal", "Project Time"):
            continue
        hazard = []
        exact = 0
        total = 0
        for obj in cal.events():
            try:
                parsed = parse_calendar(obj.data)
            except Exception:  # noqa: BLE001
                continue
            for rec, comp in parsed:
                if comp != "VEVENT":
                    continue
                total += 1
                t = norm(rec.title)
                if t not in by_title:
                    continue
                cands = by_title[t]
                same_start = any(start_key(s) == start_key(rec.start_date) for s, _ in cands)
                if same_start:
                    exact += 1
                elif len(cands) == 1:
                    hazard.append((rec.title, rec.start_date, cands[0]))
        print(f"    {name!r}: {total} events | {exact} identical to a primary event"
              f" | {len(hazard)} MERGE HAZARD")
        for title, sd, cand in hazard[:10]:
            print(f"        HAZARD {title!r} icloud={sd} primary={cand[0]} uid={cand[1]}")
    conn.close()

    print()
    print("  TASKHUB_DATA_DIR:", os.environ.get("TASKHUB_DATA_DIR"))
    for root, dirs, files in os.walk("/data"):
        for f in files:
            p = os.path.join(root, f)
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            print(f"      {p}  {size} bytes")
