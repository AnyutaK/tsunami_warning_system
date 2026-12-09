
import requests
from datetime import datetime, timezone

BASE_URL = (
    "https://earthquake.usgs.gov/earthquakes/"
    "feed/v1.0/summary/"
)

VALID_PERIODS = {"hour", "day", "week", "month"}


def fetch_earthquakes(period="day", min_magnitude=0.0):
    if period not in VALID_PERIODS:
        raise ValueError("Invalid time period")

    url = f"{BASE_URL}all_{period}.geojson"

    response = requests.get(url, timeout=20)
    response.raise_for_status()

    data = response.json()
    earthquakes = []

    for feature in data["features"]:
        properties = feature["properties"]
        geometry = feature.get("geometry")

        if not geometry:
            continue

        if properties.get("type") != "earthquake":
            continue

        magnitude = properties.get("mag")

        if magnitude is None or magnitude < min_magnitude:
            continue

        longitude, latitude, depth = geometry["coordinates"]

        earthquake = {
            "id": feature["id"],
            "magnitude": magnitude,
            "magnitude_type": properties.get("magType"),
            "location": properties.get("place"),
            "latitude": latitude,
            "longitude": longitude,
            "depth_km": depth,
            "time": datetime.fromtimestamp(
                properties["time"] / 1000,
                tz=timezone.utc
            ).isoformat(),
            "tsunami_flag": properties.get("tsunami"),
            "significance": properties.get("sig"),
            "status": properties.get("status"),
            "source": "USGS",
            "url": properties.get("url")
        }

        earthquakes.append(earthquake)

    earthquakes.sort(
        key=lambda event: event["time"],
        reverse=True
    )

    return earthquakes


if __name__ == "__main__":
    events = fetch_earthquakes(
        period="day",
        min_magnitude=4.0
    )

    print(f"Total earthquakes: {len(events)}")

    for event in events[:10]:
        print(
            f"M{event['magnitude']} | "
            f"{event['location']} | "
            f"Depth: {event['depth_km']} km"
        )
