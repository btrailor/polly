"""Report each iCloud calendar's sharing and its event volume.

Two questions, both needed before anything is aggregated:

1. Who can already see each iCloud calendar? An event copied into a calendar
   that a wider audience can read leaks it to that audience. A calendar that is
   already shared with exactly the same people is no different from being
   aggregated into a calendar they can already read.

2. How many events does each hold? A cold pull takes every event, with no time
   window, and all of them get written into the aggregation target.

Uses Task Hub's own connector so the credentials and the discovery path are
exactly the ones the service will use.
"""

import json

from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.db import settings_store
from app.connectors.base import CollectionKind
from app.connectors.caldav_remote import CalDavRemoteConnector

with session_scope() as db:
    client = decrypt_json(settings_store.get(db, "google_client_credentials"))
    apple = db.query(Account).filter_by(service="apple").first()
    creds = decrypt_json(apple.credentials)

    conn = CalDavRemoteConnector(
        apple.id,
        creds,
        apple.sync_state,
        server_url=creds.get("server_url") or "",
        username=creds.get("username") or "",
        password=creds.get("password") or creds.get("secret") or "",
    )
    lists = conn.list_remote_lists()
    print(f"  iCloud calendars: {len(lists)}")
    for item in lists:
        kind = item.kind.value if hasattr(item.kind, "value") else item.kind
        print(f"    - {item.name!r} kind={kind} read_only={item.read_only} remote_id={item.remote_id!r}")

    # Per-calendar detail: sharing (who can already see it) and event count.
    try:
        principal = conn._principal
        cals = list(principal.calendars())
    except Exception as exc:  # noqa: BLE001
        print(f"  (could not reach the calendar collection: {type(exc).__name__}: {exc})")
        cals = []

    for cal in cals:
        name = getattr(cal, "name", "?")
        ctype = None
        try:
            comps = cal.get_supported_components()
            ctype = ",".join(sorted(c for c in comps))
        except Exception:
            pass
        if ctype is not None and "VEVENT" not in ctype.upper():
            continue
        print(f"    --- {name!r} ({ctype}) ---")
        try:
            owner = getattr(cal, "owner", None)
            print(f"        owner: {getattr(owner, 'common_name', owner)}")
        except Exception:
            pass
        try:
            for rule in (getattr(cal, "acl", None) or {}).get("entries", []):
                princ = getattr(rule, "principal", None)
                print(
                    f"        acl: {getattr(princ, 'common_name', princ)} "
                    f"<{getattr(princ, 'href', '')}> "
                    f"-> {','.join(sorted(getattr(rule, 'privilege_set', None) or []))}"
                )
        except Exception as exc:
            print(f"        (acl unreadable: {type(exc).__name__})")
        try:
            events = list(cal.events())
            print(f"        events: {len(events)}")
        except Exception as exc:
            print(f"        (event count failed: {type(exc).__name__}: {str(exc)[:60]})")
    conn.close()
