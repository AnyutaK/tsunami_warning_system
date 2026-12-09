
from global_land_mask import globe


def assess_earthquake(event):
    magnitude = event["magnitude"]
    depth = event["depth_km"]
    latitude = event["latitude"]
    longitude = event["longitude"]
    tsunami_flag = event.get("tsunami_flag")

    offshore = bool(
        globe.is_ocean(latitude, longitude)
    )

    factors = []

    if offshore:
        factors.append("Offshore epicentre")
    else:
        factors.append("Onshore epicentre")

    if magnitude >= 7.5:
        factors.append("Very large earthquake")
    elif magnitude >= 6.5:
        factors.append("Large earthquake")

    if depth <= 70:
        factors.append("Shallow earthquake")
    else:
        factors.append("Deeper earthquake")

    if tsunami_flag == 1:
        factors.append("USGS tsunami flag present")

    if tsunami_flag == 1:
        priority = "High"

    elif offshore and magnitude >= 7.5 and depth <= 70:
        priority = "High"

    elif offshore and magnitude >= 6.5 and depth <= 100:
        priority = "Elevated"

    elif magnitude >= 6.0:
        priority = "Review"

    else:
        priority = "Routine"

    return {
        "event_id": event["id"],
        "screening_priority": priority,
        "offshore": offshore,
        "factors": factors,
        "official_warning_status": "Unknown",
        "assessment_type": "Experimental seismic screening",
        "limitations": (
            "Does not evaluate fault displacement, "
            "seafloor deformation, landslides or "
            "observed tsunami wave activity."
        )
    }
