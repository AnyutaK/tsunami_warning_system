
import pytest

from datetime import datetime, timezone, timedelta

from backend import database

from backend.services.notification_service import (
    is_eligible_bulletin
)

from backend.services.notification_repository import (
    reserve_notification,
    get_notification_statistics,
    update_notification
)

from backend.services.subscription_repository import (
    create_subscription,
    deactivate_subscription,
    get_subscriptions
)

from backend.services.email_service import (
    send_email
)


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test.db"
    )

    monkeypatch.setenv(
        "NOTIFICATIONS_ENABLED", "false"
    )

    database.initialize_database()


def sample_bulletin():

    now = datetime.now(timezone.utc)

    return {
        "status": "Actual",
        "scope": "Public",
        "message_type": "Alert",
        "sent": now.isoformat(),
        "information": [
            {
                "expires": (
                    now + timedelta(hours=1)
                ).isoformat()
            }
        ]
    }


def test_eligible_bulletin():
    assert is_eligible_bulletin(
        sample_bulletin()
    )


def test_reject_test_message():
    bulletin = sample_bulletin()
    bulletin["status"] = "Test"

    assert not is_eligible_bulletin(bulletin)


def test_reject_private_message():
    bulletin = sample_bulletin()
    bulletin["scope"] = "Private"

    assert not is_eligible_bulletin(bulletin)


def test_reject_old_bulletin():
    bulletin = sample_bulletin()

    bulletin["sent"] = (
        datetime.now(timezone.utc)
        - timedelta(days=1)
    ).isoformat()

    assert not is_eligible_bulletin(bulletin)


def test_reject_expired_bulletin():
    bulletin = sample_bulletin()

    bulletin["information"][0]["expires"] = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    ).isoformat()

    assert not is_eligible_bulletin(bulletin)


def test_create_subscription():
    subscription = create_subscription(
        "test@example.invalid", "NTWC"
    )

    assert subscription["active"] == 1


def test_duplicate_subscription():
    create_subscription(
        "test@example.invalid", "NTWC"
    )

    create_subscription(
        "test@example.invalid", "NTWC"
    )

    assert len(get_subscriptions()) == 1


def test_deactivate_subscription():
    subscription = create_subscription(
        "test@example.invalid"
    )

    deactivate_subscription(
        subscription["id"]
    )

    assert get_subscriptions(
        active_only=True
    ) == []


def test_duplicate_notification():
    first = reserve_notification(
        1, 1,
        "test@example.invalid",
        "TEST"
    )

    second = reserve_notification(
        1, 1,
        "test@example.invalid",
        "TEST"
    )

    assert first is not None
    assert second is None


def test_notification_statistics():
    notification_id = reserve_notification(
        1, 1,
        "test@example.invalid",
        "TEST"
    )

    update_notification(
        notification_id,
        "Preview"
    )

    assert get_notification_statistics()[
        "Preview"
    ] == 1


def test_preview_mode():
    result = send_email(
        "test@example.invalid",
        "TEST",
        "Synthetic test only"
    )

    assert result == "Preview"
