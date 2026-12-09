
from backend.services.risk_engine import assess_earthquake


def make_event(magnitude, depth, offshore, flag=0):
    return {
        "id": "test-event",
        "magnitude": magnitude,
        "depth_km": depth,
        "latitude": 0 if offshore else 28.6,
        "longitude": -140 if offshore else 77.2,
        "tsunami_flag": flag
    }


def test_high_priority():
    result = assess_earthquake(
        make_event(8.0, 20, True)
    )
    assert result["screening_priority"] == "High"


def test_elevated_priority():
    result = assess_earthquake(
        make_event(6.8, 30, True)
    )
    assert result["screening_priority"] == "Elevated"


def test_deep_earthquake():
    result = assess_earthquake(
        make_event(7.8, 400, True)
    )
    assert result["screening_priority"] == "Review"


def test_onshore_earthquake():
    result = assess_earthquake(
        make_event(7.0, 20, False)
    )
    assert result["offshore"] is False
    assert result["screening_priority"] == "Review"


def test_routine_priority():
    result = assess_earthquake(
        make_event(4.0, 20, True)
    )
    assert result["screening_priority"] == "Routine"


def test_usgs_flag():
    result = assess_earthquake(
        make_event(5.0, 20, True, flag=1)
    )
    assert result["screening_priority"] == "High"


def test_warning_status():
    result = assess_earthquake(
        make_event(8.5, 10, True)
    )
    assert result["official_warning_status"] == "Unknown"
