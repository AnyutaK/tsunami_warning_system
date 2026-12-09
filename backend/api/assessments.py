
import requests

from typing import Literal
from fastapi import APIRouter, HTTPException, Query

from backend.services.earthquake_service import (
    fetch_earthquakes
)

from backend.services.risk_engine import (
    assess_earthquake
)

router = APIRouter(
    prefix="/assessments",
    tags=["Tsunami Assessments"]
)


@router.get("/")
def get_assessments(
    period: Literal[
        "hour", "day", "week", "month"
    ] = "day",
    min_magnitude: float = Query(4.0, ge=-2, le=10)
):
    try:
        earthquakes = fetch_earthquakes(
            period=period,
            min_magnitude=min_magnitude
        )

        results = []

        for event in earthquakes:
            assessment = assess_earthquake(event)

            results.append({
                **event,
                **assessment
            })

        priority_order = {
            "High": 0,
            "Elevated": 1,
            "Review": 2,
            "Routine": 3
        }

        results.sort(
            key=lambda event: (
                priority_order[
                    event["screening_priority"]
                ],
                -event["magnitude"]
            )
        )

        return results

    except (requests.RequestException, ValueError, KeyError):
        raise HTTPException(
            status_code=503,
            detail="Assessment data temporarily unavailable"
        )
