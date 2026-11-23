"""Report the iCloud calendars Task Hub can see: name, sharing, event count.

Runs inside the Task Hub container using the credentials the service itself
holds, so the answer is exactly what the service will act on.

Apple's RFC6764 discovery answers 403 to some clients, which is why the
connector's own discovery path is used rather than a hand-rolled PROPFIND.
"""

from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.caldav_remote import AppleConnector

with session_scope() as db:
    apple = db.query(Account).filter_by(service="apple").first()
    creds = decrypt_json(apple.credentials)
    conn = AppleConnector(apple.id, creds, apple.sync_state)

    lists = conn.list_remote_lists()
    print(f"  list_remote_lists -> {len(lists)}")
    for item in lists:
        kind = item.kind.value if hasattr(item.kind, "value") else item.kind
        print(f"    - {item.name!r} kind={kind} read_only={item.read_only} "
              f"remote_id={item.remote_id!r}")

    print()
    principal = getattr(conn, "_principal", None)
    if principal is None:
        print("  (no principal attribute on the connector)")
    else:
        try:
            calendars = list(principal.calendars())
        except Exception as exc:  # noqa: BLE001
            print(f"  could not list calendars: {type(exc).__name__}: {exc}")
            calendars = []
        for cal in calendars:
            print(f"  --- {getattr(cal, 'name', '?')!r}")
            try:
                n = len(cal.events())
                print(f"        events: {n}")
            except Exception as exc:  # noqa: BLE001
                print(f"        (event count failed: {type(exc).__name__})")
            # Sharing: the principal's calendar-home-set carries an owner; the
            # per-calendar ACL is not always readable through the library.
            for attr in ("owner", "get_display_name"):
                try:
                    value = getattr(cal, attr, None)
                    value = value() if callable(value) else value
                    if value:
                        print(f"        {attr}: {value}")
                except Exception:
                    pass
            try:
                for entry in cal.getacl() or []:
                    for role in entry.roles:
                        print(f"        shared with: {entry.principal} -> {role}")
            except Exception as exc:  # noqa: BLE001
                print(f"        (acl unreadable: {type(exc).__name__})")
    conn.close()
