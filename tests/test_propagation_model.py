
import pandas as pd
import pytest

from simulations.propagation_model import (
    solve_propagation
)


def make_grid(land_cells=None):
    land_cells = land_cells or set()

    points = []

    for lat in range(5):
        for lon in range(5):
            points.append({
                "latitude": float(lat),
                "longitude": float(lon),
                "ocean_depth_m": (
                    0.0
                    if (lat, lon) in land_cells
                    else 4000.0
                )
            })

    return pd.DataFrame(points)


def find_cell(result, lat, lon):
    return next(
        point
        for point in result["points"]
        if point["latitude"] == lat
        and point["longitude"] == lon
    )


def test_source_arrival():
    result = solve_propagation(
        make_grid(), 0, 0
    )

    assert find_cell(
        result, 0, 0
    )["arrival_minutes"] == 0


def test_open_ocean_reachable():
    result = solve_propagation(
        make_grid(), 0, 0
    )

    assert result["reachable_cells"] == 25


def test_land_blocked():
    result = solve_propagation(
        make_grid({(2, 2)}), 0, 0
    )

    assert find_cell(
        result, 2, 2
    )["arrival_minutes"] is None


def test_land_barrier():
    barrier = {
        (lat, 2)
        for lat in range(5)
    }

    result = solve_propagation(
        make_grid(barrier), 0, 0
    )

    assert result["reachable_cells"] == 10

    assert find_cell(
        result, 0, 4
    )["arrival_minutes"] is None


def test_source_on_land():
    with pytest.raises(ValueError):
        solve_propagation(
            make_grid({(0, 0)}),
            0,
            0
        )


def test_travel_time():
    result = solve_propagation(
        make_grid(), 0, 0
    )

    cell = find_cell(
        result, 0, 1
    )

    assert cell[
        "arrival_minutes"
    ] == pytest.approx(
        9.36, abs=0.1
    )


def test_no_diagonal_land_crossing():
    result = solve_propagation(
        make_grid({(0, 1), (1, 0)}),
        0,
        0
    )

    assert result["reachable_cells"] == 1


def test_shallow_water_slower():
    deep = make_grid()

    shallow = deep.copy()
    shallow["ocean_depth_m"] = 1000.0

    deep_result = solve_propagation(
        deep, 0, 0
    )

    shallow_result = solve_propagation(
        shallow, 0, 0
    )

    deep_time = find_cell(
        deep_result, 0, 1
    )["arrival_minutes"]

    shallow_time = find_cell(
        shallow_result, 0, 1
    )["arrival_minutes"]

    assert shallow_time == pytest.approx(
        deep_time * 2
    )
