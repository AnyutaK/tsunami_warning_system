
from fastapi import APIRouter, Query

from simulations.wave_model import (
    wave_speed,
    generate_wavefront
)

router = APIRouter(
    prefix="/simulations",
    tags=["Scientific Simulations"]
)


@router.get("/wavefront")
def simulate_wavefront(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    ocean_depth_m: float = Query(
        4000, gt=0, le=11000
    ),
    elapsed_minutes: float = Query(
        60, ge=0, le=720
    )
):
    speed = wave_speed(ocean_depth_m)

    wavefront = generate_wavefront(
        latitude,
        longitude,
        ocean_depth_m,
        elapsed_minutes
    )

    return {
        "simulation_type": "Constant-depth model",
        "experimental": True,
        "epicentre": {
            "latitude": latitude,
            "longitude": longitude
        },
        "ocean_depth_m": ocean_depth_m,
        "wave_speed": speed,
        "wavefront": wavefront,
        "limitations": (
            "Assumes uniform ocean depth and "
            "unobstructed propagation. Does not "
            "model land barriers, wave amplitude, "
            "inundation or actual tsunami generation."
        )
    }
