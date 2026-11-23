"""Print Task Hub's discovered lists as JSON.

Run inside the container:
    docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 - < taskhub_state.py

Kept as its own file so the caller can pipe it over stdin. Passing this SQL
through an SSH command inside a shell needs three levels of quoting, which is
where an earlier version of this broke twice.
"""

import json

from sqlalchemy import text

from app.db.session import session_scope

with session_scope() as db:
    rows = db.execute(
        text(
            "SELECT id, account_id, remote_id, name, kind, is_default, read_only "
            "FROM remote_lists ORDER BY id"
        )
    ).fetchall()
    print(
        json.dumps(
            [
                dict(
                    zip(
                        (
                            "id",
                            "account_id",
                            "remote_id",
                            "name",
                            "kind",
                            "is_default",
                            "read_only",
                        ),
                        r,
                    )
                )
                for r in rows
            ]
        )
    )
