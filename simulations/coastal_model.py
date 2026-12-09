
import numpy as np

from simulations.coastal_locations import (
    COASTAL_LOCATIONS
)

from simulations.wave_model import (
    haversine_distance
)


def estimate_coastal_times(result):
    points = result["points"]

    if not points:
        return []

    latitudes = np.array([
        p["latitude"] for p in points
    ])

    longitudes = np.array([
        p["longitude"] for p in points
    ])

    ocean_points = [
        p for p in points
        if p["is_ocean"]
    ]

    if not ocean_points:
        return []

    estimates = []

    resolution = result.get(
        "resolution_degrees", 0.5
    )

    max_distance = min(
        150.0,
        resolution * 111.2 * 1.5
    )

    for city in COASTAL_LOCATIONS:
        lat = city["latitude"]
        lon = city["longitude"]

        if not (
            latitudes.min() <= lat <= latitudes.max()
            and longitudes.min() <= lon <= longitudes.max()
        ):
            continue

        nearest = min(
            ocean_points,
            key=lambda p: haversine_distance(
                lat,
                lon,
                p["latitude"],
                p["longitude"]
            )
        )

        distance = haversine_distance(
            lat,
            lon,
            nearest["latitude"],
            nearest["longitude"]
        )

        arrival = nearest["arrival_minutes"]

        if distance > max_distance:
            arrival = None
            status = "No nearby sampled ocean cell"

        elif arrival is None:
            status = "Not reached within model grid"

        else:
            status = "Modelled offshore travel time"

        estimates.append({
            **city,
            "sample_latitude": nearest["latitude"],
            "sample_longitude": nearest["longitude"],
            "sample_distance_km": round(distance, 2),
            "sample_depth_m": nearest["ocean_depth_m"],
            "travel_time_minutes": (
                round(arrival, 2)
                if arrival is not None
                else None
            ),
            "status": status
        })

    estimates.sort(
        key=lambda item: (
            item["travel_time_minutes"] is None,
            item["travel_time_minutes"]
            if item["travel_time_minutes"] is not None
            else float("inf")
        )
    )

    return estimates
