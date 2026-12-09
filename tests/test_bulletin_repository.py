
import pytest

from backend import database

from backend.services.bulletin_repository import (
    save_bulletin,
    save_polling_record,
    get_bulletin_history,
    get_database_statistics
)


@pytest.fixture(autouse=True)
def temporary_database(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test.db"
    )

    database.initialize_database()


def sample_bulletin():
    return {
        "identifier": "synthetic-test-001",
        "center": "NTWC",
        "sender": "test@example.invalid",
        "sent": "2026-01-01T00:00:00+00:00",
        "status": "Test",
        "message_type": "Alert",
        "information": [
            {"headline": "TEST ONLY"}
        ],
        "retrieved_at": (
            "2026-01-01T00:01:00+00:00"
        )
    }


def test_save_bulletin():
    assert save_bulletin(
        sample_bulletin()
    ) is True

    assert len(
        get_bulletin_history()
    ) == 1


def test_duplicate_bulletin():
    bulletin = sample_bulletin()

    save_bulletin(bulletin)

    assert save_bulletin(
        bulletin
    ) is False

    assert len(
        get_bulletin_history()
    ) == 1


def test_last_seen_updated():
    bulletin = sample_bulletin()

    save_bulletin(bulletin)

    bulletin["retrieved_at"] = (
        "2026-01-01T00:05:00+00:00"
    )

    save_bulletin(bulletin)

    records = get_bulletin_history()

    assert records[0]["last_seen"] == (
        bulletin["retrieved_at"]
    )


def test_preserve_update_message():
    bulletin = sample_bulletin()

    save_bulletin(bulletin)

    bulletin["identifier"] = (
        "synthetic-update-002"
    )

    bulletin["message_type"] = "Update"

    save_bulletin(bulletin)

    assert len(
        get_bulletin_history()
    ) == 2


def test_polling_statistics():
    save_polling_record({
        "center": "NTWC",
        "status": "Retrieved",
        "checked_at": (
            "2026-01-01T00:00:00+00:00"
        )
    })

    save_polling_record({
        "center": "PTWC",
        "status": "Unavailable",
        "checked_at": (
            "2026-01-01T00:00:00+00:00"
        )
    })

    stats = get_database_statistics()

    assert stats["polling_attempts"] == 2
    assert stats["successful_retrievals"] == 1
    assert stats["failed_retrievals"] == 1


def test_center_filter():
    save_bulletin(sample_bulletin())

    assert len(
        get_bulletin_history(center="NTWC")
    ) == 1

    assert len(
        get_bulletin_history(center="PTWC")
    ) == 0
