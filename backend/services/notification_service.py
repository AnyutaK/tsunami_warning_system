
import json
import logging

from datetime import datetime, timezone, timedelta

from backend.database import get_connection

from backend.services.subscription_repository import (
    get_subscriptions
)

from backend.services.notification_repository import (
    reserve_notification,
    update_notification
)

from backend.services.email_service import (
    send_email
)

logger = logging.getLogger(__name__)


def parse_timestamp(value):
    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            return None

        return parsed.astimezone(timezone.utc)

    except (ValueError, AttributeError, TypeError):
        return None


def is_eligible_bulletin(bulletin):

    if bulletin.get("status") != "Actual":
        return False

    if bulletin.get("scope") != "Public":
        return False

    if bulletin.get("message_type") not in {
        "Alert", "Update", "Cancel"
    }:
        return False

    sent = parse_timestamp(
        bulletin.get("sent")
    )

    if sent is None:
        return False

    now = datetime.now(timezone.utc)

    age = now - sent

    if not timedelta(0) <= age <= timedelta(minutes=30):
        return False

    if bulletin.get("message_type") != "Cancel":
        for info in bulletin.get("information", []):
            expires = parse_timestamp(
                info.get("expires")
            )

            if expires is not None and expires > now:
                return True

        return False

    return True


def build_message(bulletin):

    center = bulletin["center_name"]

    message_type = bulletin.get(
        "message_type", "Unknown"
    )

    subject = (
        f"[Unofficial bulletin relay] "
        f"{bulletin['center']} {message_type}"
    )

    lines = [
        "UNOFFICIAL EDUCATIONAL BULLETIN RELAY",
        "",
        "This email is not an official emergency alert.",
        "Messages may be incomplete or superseded.",
        "",
        f"Issuing centre: {center}",
        f"Issue time: {bulletin['sent']}",
        f"Message type: {message_type}",
        f"CAP status: {bulletin.get('status')}",
        "",
    ]

    for info in bulletin.get("information", []):
        lines.extend([
            info.get("headline") or "",
            info.get("description") or "",
            "",
            "Published instructions:",
            info.get("instruction") or "Not supplied",
            "",
        ])

    lines.extend([
        "Original source:",
        bulletin["source_url"],
        "",
        "Check the official warning authority:",
        "https://www.tsunami.gov/",
        "",
        "Do not rely on this application for "
        "emergency or evacuation decisions."
    ])

    return subject, "\n".join(lines)


def process_notifications():

    subscriptions = get_subscriptions(
        active_only=True
    )

    if not subscriptions:
        return 0

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, payload
            FROM bulletins
            ORDER BY id DESC
            LIMIT 200
        """).fetchall()

    processed = 0

    for row in rows:
        bulletin = json.loads(row["payload"])

        if not is_eligible_bulletin(bulletin):
            continue

        sent = parse_timestamp(bulletin["sent"])

        subject, body = build_message(bulletin)

        for subscription in subscriptions:

            if subscription["center"] not in {
                "ALL", bulletin["center"]
            }:
                continue

            created = parse_timestamp(
                subscription["created_at"]
            )

            if created is None or sent < created:
                continue

            notification_id = reserve_notification(
                subscription["id"],
                row["id"],
                subscription["email"],
                subject
            )

            if notification_id is None:
                continue

            try:
                status = send_email(
                    subscription["email"],
                    subject,
                    body
                )

                update_notification(
                    notification_id,
                    status
                )

            except Exception:
                logger.exception(
                    "Notification delivery failed"
                )

                update_notification(
                    notification_id,
                    "Failed",
                    "Email delivery failed"
                )

            processed += 1

    return processed
