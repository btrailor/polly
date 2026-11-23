import sys

from app.db import settings_store
from app.db.models import Account
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.connectors.base import ConnectorError
from app.connectors.google import GoogleConnector

with session_scope() as db:
    blob = settings_store.get(db, "google_client_credentials")
    creds = decrypt_json(blob)
    print("client id:", creds.get("client_id"))
    for account in db.query(Account).all():
        stored = decrypt_json(account.credentials)
        print("--- slot", account.slot, account.remote_identity, "---")
        print("    status          :", account.status.value)
        print("    scope recorded  :", stored.get("scope"))
        print("    has refresh     :", bool(stored.get("refresh_token")))
        print("    expires_at      :", stored.get("expires_at"))
        try:
            conn = GoogleConnector(
                account.id,
                stored,
                account.sync_state,
                client_id=creds["client_id"],
                client_secret=creds["client_secret"],
            )
            lists = conn.list_remote_lists()
            print("    list_remote_lists ->", len(lists), "lists")
            for item in lists:
                print(
                    f"       - {item.name!r} kind={item.kind} "
                    f"default={item.is_default} remote_id={item.remote_id!r}"
                )
            conn.close()
        except Exception as exc:  # noqa: BLE001
            print("    ERROR:", type(exc).__name__, str(exc)[:300])
