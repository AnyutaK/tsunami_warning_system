
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import (
    BackgroundScheduler
)

from backend.services.warning_service import (
    fetch_all_bulletins
)

from backend.services.bulletin_repository import (
    save_bulletin,
    save_polling_record
)
from backend.services.notification_service import (
    process_notifications
)

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 60

scheduler = BackgroundScheduler(
    timezone="UTC"
)


def poll_warning_centers():
    logger.info(
        "Polling official tsunami bulletin sources"
    )

    result = fetch_all_bulletins()

    new_count = 0

    for bulletin in result["bulletins"]:
        if save_bulletin(bulletin):
            new_count += 1

            logger.info(
                "New bulletin archived: %s",
                bulletin["identifier"]
            )

    for source in result["sources"]:
        save_polling_record(source)
    try:
        notification_count = process_notifications()

        logger.info(
            "Notifications processed: %s",
            notification_count
        )

    except Exception:
        logger.exception(
            "Notification processing failed"
        )

    logger.info(
        "Polling completed. New bulletins: %s",
        new_count
    )

    return {
        "new_bulletins": new_count,
        "retrieved_bulletins": len(
            result["bulletins"]
        ),
        "sources": result["sources"]
    }


def start_monitoring():
    if scheduler.running:
        return

    scheduler.add_job(
        poll_warning_centers,
        trigger="interval",
        seconds=POLL_INTERVAL_SECONDS,
        id="tsunami_bulletin_polling",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.now(
            timezone.utc
        )
    )

    scheduler.start()

    logger.info(
        "Background monitoring started"
    )


def stop_monitoring():
    if scheduler.running:
        scheduler.shutdown(wait=True)

        logger.info(
            "Background monitoring stopped"
        )


def get_monitoring_status():
    job = scheduler.get_job(
        "tsunami_bulletin_polling"
    )

    next_run = (
        getattr(job, "next_run_time", None)
        if job else None
    )

    return {
        "running": scheduler.running,
        "poll_interval_seconds": (
            POLL_INTERVAL_SECONDS
        ),
        "next_poll": (
            next_run.isoformat()
            if next_run else None
        )
    }
