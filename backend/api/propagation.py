
import time
import requests

from fastapi import APIRouter, Query, HTTPException

from backend.services.bathymetry_service import (
    download_grid
)

from simulations.propagation_model import (
    solve_propagation
)
from simulations.coastal_model import (
    estimate_coastal_times
)

router = APIRouter(
    prefix="/propagation",
    tags=["Numerical Propagation"]
)

REGIONS = {
    "indian_ocean": (-40, 30, 20, 120),
    "bay_of_bengal": (0, 25, 75, 100),
    "arabian_sea": (0, 30, 40, 80),
    "western_pacific": (-30, 50, 110, 179)
}


@router.get("/simulate")
def simulate(
    latitude: float = Query(
        ..., ge=-90, le=90
    ),
    longitude: float = Query(
        ..., ge=0, le=179
    ),
    region: str = "indian_ocean",
    stride: int = Query(
        30, ge=15, le=120
    )
):
    if region not in REGIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid simulation region"
        )

    south, north, west, east = (
        REGIONS[region]
    )

    if not (
        south <= latitude <= north
        and west <= longitude <= east
    ):
        raise HTTPException(
            status_code=400,
            detail="Source outside selected region"
        )

    try:
        started = time.perf_counter()

        df = download_grid(
            south,
            north,
            west,
            east,
            stride
        )

        result = solve_propagation(
            df,
            latitude,
            longitude
        )

        result["region"] = region
        result["resolution_degrees"] = (
            stride / 60
        )

        result["processing_seconds"] = round(
            time.perf_counter() - started,
            2
        )

        result["data_source"] = (
            "NOAA ETOPO 2022"
        )

        result["limitations"] = (
            "Educational travel-time approximation. "
            "Does not model wave generation, amplitude, "
            "inundation, diffraction or full hydrodynamics. "
            "Grid resolution and regional boundaries "
            "may distort travel paths."
        )
        result["coastal_estimates"] = (
       estimate_coastal_times(result)
)

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except (
        requests.RequestException,
        KeyError
    ):
        raise HTTPException(
            status_code=503,
            detail="Bathymetry data unavailable"
        )
