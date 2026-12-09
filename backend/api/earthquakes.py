
import requests

from typing import Literal
from fastapi import APIRouter, HTTPException, Query

from backend.models.earthquake import Earthquake
from backend.services.earthquake_service import (
    fetch_earthquakes
)

router = APIRouter(
    prefix="/earthquakes",
    tags=["Earthquakes"]
)


@router.get("/", response_model=list[Earthquake])
def get_earthquakes(
    period: Literal["hour", "day", "week", "month"] = "day",
    min_magnitude: float = Query(0.0, ge=-2, le=10)
):
    try:
        return fetch_earthquakes(
            period=period,
            min_magnitude=min_magnitude
        )

    except (requests.RequestException, ValueError, KeyError):
        raise HTTPException(
            status_code=503,
            detail="Earthquake data temporarily unavailable"
        )
