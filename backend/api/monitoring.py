
from typing import Literal, Optional

from fastapi import APIRouter, Query

from backend.services.monitoring_service import (
    get_monitoring_status
)

from backend.services.bulletin_repository import (
    get_bulletin_history,
    get_polling_history,
    get_database_statistics
)

router = APIRouter(
    prefix="/monitoring",
    tags=["Background Monitoring"]
)


@router.get("/status")
def monitoring_status():
    return {
        **get_monitoring_status(),
        **get_database_statistics()
    }


@router.get("/bulletins")
def bulletin_archive(
    limit: int = Query(
        100, ge=1, le=1000
    ),
    center: Optional[
        Literal["NTWC", "PTWC"]
    ] = None
):
    return get_bulletin_history(
        limit,
        center
    )


@router.get("/polling-history")
def polling_history(
    limit: int = Query(
        100, ge=1, le=1000
    )
):
    return get_polling_history(limit)
