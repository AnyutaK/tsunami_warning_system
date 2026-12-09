
import heapq
import math

import numpy as np

from simulations.wave_model import (
    haversine_distance
)

GRAVITY = 9.81

NEIGHBOURS = [
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
    (-1, -1),
    (-1, 1),
    (1, -1),
    (1, 1)
]


def solve_propagation(
    df,
    source_latitude,
    source_longitude
):
    grid = df.pivot(
        index="latitude",
        columns="longitude",
        values="ocean_depth_m"
    ).sort_index().sort_index(axis=1)

    latitudes = grid.index.to_numpy()
    longitudes = grid.columns.to_numpy()

    depths = grid.to_numpy(dtype=float)

    ocean = (
        np.isfinite(depths)
        & (depths > 0)
    )

    speeds = np.sqrt(
        GRAVITY * np.where(ocean, depths, 0)
    )

    rows, cols = depths.shape

    # Locate nearest sampled grid cell

    source_row = int(
        np.argmin(
            np.abs(latitudes - source_latitude)
        )
    )

    source_col = int(
        np.argmin(
            np.abs(longitudes - source_longitude)
        )
    )

    if not (
        latitudes.min()
        <= source_latitude
        <= latitudes.max()
    ):
        raise ValueError(
            "Source latitude outside sampled grid"
        )

    if not (
        longitudes.min()
        <= source_longitude
        <= longitudes.max()
    ):
        raise ValueError(
            "Source longitude outside sampled grid"
        )

    if not ocean[source_row, source_col]:
        raise ValueError(
            "Source cell is not an ocean cell. "
            "Choose another source or finer resolution."
        )

    # Initialise travel times

    arrival = np.full(
        (rows, cols),
        np.inf
    )

    arrival[source_row, source_col] = 0.0

    queue = [
        (0.0, source_row, source_col)
    ]

    visited = np.zeros(
        (rows, cols),
        dtype=bool
    )

    while queue:
        current_time, row, col = (
            heapq.heappop(queue)
        )

        if visited[row, col]:
            continue

        visited[row, col] = True

        for dr, dc in NEIGHBOURS:
            nr = row + dr
            nc = col + dc

            if not (
                0 <= nr < rows
                and 0 <= nc < cols
            ):
                continue

            if not ocean[nr, nc]:
                continue

            if visited[nr, nc]:
                continue

            # Prevent diagonal traversal
            # across land-cell corners

            if dr != 0 and dc != 0:
                if not (
                    ocean[row + dr, col]
                    and ocean[row, col + dc]
                ):
                    continue

            distance_m = (
                haversine_distance(
                    latitudes[row],
                    longitudes[col],
                    latitudes[nr],
                    longitudes[nc]
                ) * 1000
            )

            # Average slowness of both cells

            travel_seconds = (
                distance_m / 2
                * (
                    1 / speeds[row, col]
                    + 1 / speeds[nr, nc]
                )
            )

            new_time = (
                current_time + travel_seconds
            )

            if new_time < arrival[nr, nc]:
                arrival[nr, nc] = new_time

                heapq.heappush(
                    queue,
                    (new_time, nr, nc)
                )

    arrival_minutes = arrival / 60

    reachable = np.isfinite(
        arrival_minutes
    )

    points = []

    for row in range(rows):
        for col in range(cols):
            points.append({
                "latitude": float(
                    latitudes[row]
                ),
                "longitude": float(
                    longitudes[col]
                ),
                "ocean_depth_m": (
                    float(depths[row, col])
                    if ocean[row, col]
                    else 0.0
                ),
                "is_ocean": bool(
                    ocean[row, col]
                ),
                "arrival_minutes": (
                    float(
                        arrival_minutes[row, col]
                    )
                    if reachable[row, col]
                    else None
                )
            })

    return {
        "model": "Variable-depth Dijkstra solver",
        "experimental": True,
        "source": {
            "latitude": float(
                latitudes[source_row]
            ),
            "longitude": float(
                longitudes[source_col]
            ),
            "ocean_depth_m": float(
                depths[source_row, source_col]
            )
        },
        "grid_rows": rows,
        "grid_columns": cols,
        "total_cells": rows * cols,
        "reachable_cells": int(
            reachable.sum()
        ),
        "points": points
    }
