
from datetime import datetime, timezone

from backend.database import get_connection


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def reserve_notification(
    subscription_id,
    bulletin_id,
    recipient,
    subject
):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO notifications (
                subscription_id,
                bulletin_id,
                recipient,
                subject,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, 'Pending', ?)
        """, (
            subscription_id,
            bulletin_id,
            recipient,
            subject,
            utc_now()
        ))

        if cursor.rowcount == 0:
            return None

        return cursor.lastrowid


def update_notification(
    notification_id,
    status,
    error=None
):
    with get_connection() as conn:
        conn.execute("""
            UPDATE notifications
            SET status = ?,
                sent_at = ?,
                error = ?
            WHERE id = ?
        """, (
            status,
            utc_now() if status == "Sent" else None,
            error,
            notification_id
        ))


def get_notification_history(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM notifications
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]


def get_notification_statistics():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT status, COUNT(*) AS count
            FROM notifications
            GROUP BY status
        """).fetchall()

    result = {
        "Pending": 0,
        "Sent": 0,
        "Failed": 0,
        "Preview": 0
    }

    for row in rows:
        result[row["status"]] = row["count"]

    return result
