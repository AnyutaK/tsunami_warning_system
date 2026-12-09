
from fastapi import APIRouter

from simulations.historical_events import (
    HISTORICAL_EVENTS
)

router = APIRouter(
    prefix="/history",
    tags=["Historical Events"]
)


@router.get("/presets")
def historical_presets():
    return HISTORICAL_EVENTS
