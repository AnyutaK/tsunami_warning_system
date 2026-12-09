
import pytest

from simulations.wave_model import (
    wave_speed,
    haversine_distance,
    propagation_distance,
    generate_wavefront
)


def test_wave_speed():
    result = wave_speed(4000)

    assert result["speed_kmph"] == pytest.approx(
        713.13, abs=0.1
    )


def test_invalid_depth():
    with pytest.raises(ValueError):
        wave_speed(0)


def test_same_location():
    assert haversine_distance(
        0, 0, 0, 0
    ) == 0


def test_geographical_distance():
    assert haversine_distance(
        0, 0, 0, 1
    ) == pytest.approx(111.195, abs=0.1)


def test_propagation_distance():
    assert propagation_distance(
        4000, 60
    ) == pytest.approx(713.13, abs=0.1)


def test_zero_elapsed_time():
    assert propagation_distance(
        4000, 0
    ) == 0


def test_negative_elapsed_time():
    with pytest.raises(ValueError):
        propagation_distance(4000, -10)


def test_wavefront():
    result = generate_wavefront(
        3.3, 95.8, 4000, 60
    )

    assert len(result["points"]) == 181
    assert result["radius_km"] > 0
