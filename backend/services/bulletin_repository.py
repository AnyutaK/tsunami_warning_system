
import json

from backend.database import get_connection


def save_bulletin(bulletin):
    information = bulletin.get(
        "information", []
    )

    headline = next(
        (
            info["headline"]
            for info in information
            if info.get("headline")
        ),
        None
    )

    sender = bulletin.get("sender") or ""

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT OR IGNORE INTO bulletins (
                identifier,
                center,
                sender,
                sent,
                status,
                message_type,
                headline,
                payload,
                first_seen,
                last_seen
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bulletin["identifier"],
            bulletin["center"],
            sender,
            bulletin["sent"],
            bulletin.get("status"),
            bulletin.get("message_type"),
            headline,
            json.dumps(bulletin),
            bulletin["retrieved_at"],
            bulletin["retrieved_at"]
        ))

        is_new = cursor.rowcount == 1

        if not is_new:
            conn.execute("""
                UPDATE bulletins
                SET last_seen = ?
                WHERE center = ?
                AND identifier = ?
                AND sender = ?
                AND sent = ?
            """, (
                bulletin["retrieved_at"],
                bulletin["center"],
                bulletin["identifier"],
                sender,
                bulletin["sent"]
            ))

    return is_new


def save_polling_record(source):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO polling_history (
                center,
                status,
                checked_at
            )
            VALUES (?, ?, ?)
        """, (
            source["center"],
            source["status"],
            source["checked_at"]
        ))


def get_bulletin_history(
    limit=100,
    center=None
):
    with get_connection() as conn:

        if center:
            rows = conn.execute("""
                SELECT *
                FROM bulletins
                WHERE center = ?
                ORDER BY id DESC
                LIMIT ?
            """, (center, limit)).fetchall()

        else:
            rows = conn.execute("""
                SELECT *
                FROM bulletins
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

    records = []

    for row in rows:
        record = dict(row)

        record["payload"] = json.loads(
            record["payload"]
        )

        records.append(record)

    return records


def get_polling_history(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM polling_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]


def get_database_statistics():
    with get_connection() as conn:

        bulletins = conn.execute("""
            SELECT COUNT(*) FROM bulletins
        """).fetchone()[0]

        polling_attempts = conn.execute("""
            SELECT COUNT(*) FROM polling_history
        """).fetchone()[0]

        successful = conn.execute("""
            SELECT COUNT(*)
            FROM polling_history
            WHERE status = 'Retrieved'
        """).fetchone()[0]

        latest = conn.execute("""
            SELECT MAX(checked_at)
            FROM polling_history
        """).fetchone()[0]

    return {
        "stored_bulletins": bulletins,
        "polling_attempts": polling_attempts,
        "successful_retrievals": successful,
        "failed_retrievals": (
            polling_attempts - successful
        ),
        "last_poll": latest
    }
