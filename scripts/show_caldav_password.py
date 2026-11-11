"""Print the CalDAV password Task Hub generated, for the Supernote plugin.

Task Hub has TWO passwords for the same username "brett":

  * the web login, for the browser UI
  * the CalDAV password, for Radicale

The plugin speaks CalDAV, so it needs the second. That password was generated
during setup and never shown to Brett, so it has to come out of the Task Hub
database (it is stored encrypted, and is decrypted here).

This prints it so it can be typed into the plugin on the tablet.
"""

import sys

sys.path.insert(0, "/app")

from app.db import settings_store
from app.db.session import session_scope
from app.crypto import decrypt_json
from app.web.setup import RADICALE_PASSWORD_KEY

with session_scope() as db:
    username = settings_store.get(db, settings_store.RADICALE_USERNAME)
    password = decrypt_json(settings_store.get(db, RADICALE_PASSWORD_KEY)).get("password")

print(f"CALDAV_USERNAME={username}")
print(f"CALDAV_PASSWORD={password}")
