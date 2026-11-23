"""What does the Radicale hub collection hold?

The Radicale 'Calendar' collection is the middle of the group, so its
contents are pulled into the group and pushed out to every writable
destination -- including the Google primary that the tablet reads. If it
already holds copies of events that are in the Google primary, a first
sync would create a second copy of each. This counts what is there and
lists the titles so the overlap can be judged.
"""

import caldav

from app.config import load_runtime_config
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.services.ical_model import parse_calendar

cfg = load_runtime_config()
with session_scope() as db:
    acct = db.query(Account).filter_by(service="radicale").first()
    creds = decrypt_json(acct.credentials)
    user = creds.get("username") or ""
    pw = creds.get("password") or creds.get("secret") or ""

print(f"  radicale url: {cfg.radicale_url} user={user!r}")

client = caldav.DAVClient(url=cfg.radicale_url, username=user, password=pw)
for cal in client.principals()[0].calendars():
    name = str(getattr(cal, "name", "?"))
    try:
        objs = cal.events()
    except Exception as exc:  # noqa: BLE001
        print(f"  --- {name!r}: error {type(exc).__name__}: {exc}")
        continue
    titles = []
    for obj in objs:
        try:
            parsed = parse_calendar(obj.data)
        except Exception:  # noqa: BLE001
            continue
        for rec, comp in parsed:
            if comp != "VEVENT":
                continue
            titles.append((rec.start_date, rec.title, rec.uid))
    print(f"  --- {name!r}: {len(titles)} events")
    for sd, title, uid in sorted(titles, key=lambda t: str(t[0])):
        print(f"       {sd}  {title!r}  uid={uid}")
