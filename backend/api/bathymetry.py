
import requests

from fastapi import APIRouter, HTTPException, Query

from backend.services.bathymetry_service import (
    download_grid,
    get_point_depth
)

router = APIRouter(
    prefix="/bathymetry",
    tags=["Ocean Bathymetry"]
)


@router.get("/point")
def point_depth(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
):
    try:
        return get_point_depth(
            latitude,
            longitude
        )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        IndexError
    ):
        raise HTTPException(
            status_code=503,
            detail="Bathymetry data unavailable"
        )


@router.get("/grid")
def regional_grid(
    south: float = Query(-40, ge=-90, le=90),
    north: float = Query(30, ge=-90, le=90),
    west: float = Query(20, ge=0, le=360),
    east: float = Query(120, ge=0, le=360),
    stride: int = Query(30, ge=5, le=120)
):
    try:
        df = download_grid(
            south,
            north,
            west,
            east,
            stride
        )

        return {
            "source": "NOAA ETOPO 2022",
            "sample_count": len(df),
            "sampling_interval_degrees": stride / 60,
            "points": df.to_dict(
                orient="records"
            )
        }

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
            detail="Regional bathymetry unavailable"
        )
