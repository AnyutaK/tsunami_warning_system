
from datetime import datetime, timezone

from backend.database import get_connection


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def create_subscription(email, center="ALL"):
    email = email.strip().lower()

    if center not in {"ALL", "NTWC", "PTWC"}:
        raise ValueError("Invalid warning centre")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO subscriptions (
                email, center, active, created_at
            )
            VALUES (?, ?, 1, ?)
            ON CONFLICT(email, center)
            DO UPDATE SET
                active = 1,
                created_at = excluded.created_at
        """, (
            email,
            center,
            utc_now()
        ))

        row = conn.execute("""
            SELECT *
            FROM subscriptions
            WHERE email = ? AND center = ?
        """, (email, center)).fetchone()

    return dict(row)


def get_subscriptions(active_only=False):
    with get_connection() as conn:

        if active_only:
            rows = conn.execute("""
                SELECT *
                FROM subscriptions
                WHERE active = 1
                ORDER BY id DESC
            """).fetchall()

        else:
            rows = conn.execute("""
                SELECT *
                FROM subscriptions
                ORDER BY id DESC
            """).fetchall()

    return [dict(row) for row in rows]


def deactivate_subscription(subscription_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE subscriptions
            SET active = 0
            WHERE id = ?
        """, (subscription_id,))

        return cursor.rowcount > 0
