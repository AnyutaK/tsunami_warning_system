
import math

GRAVITY = 9.81
EARTH_RADIUS_KM = 6371.0088


def wave_speed(ocean_depth_m):
    if ocean_depth_m <= 0:
        raise ValueError("Ocean depth must be positive")

    speed_mps = math.sqrt(
        GRAVITY * ocean_depth_m
    )

    return {
        "speed_mps": speed_mps,
        "speed_kmph": speed_mps * 3.6
    }


def haversine_distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return (
        2 * EARTH_RADIUS_KM
        * math.asin(math.sqrt(a))
    )


def propagation_distance(
    ocean_depth_m,
    elapsed_minutes
):
    if elapsed_minutes < 0:
        raise ValueError("Time cannot be negative")

    speed = wave_speed(
        ocean_depth_m
    )["speed_kmph"]

    return speed * elapsed_minutes / 60


def destination_point(
    latitude,
    longitude,
    distance_km,
    bearing_degrees
):
    lat = math.radians(latitude)
    lon = math.radians(longitude)

    bearing = math.radians(bearing_degrees)
    angular_distance = (
        distance_km / EARTH_RADIUS_KM
    )

    destination_lat = math.asin(
        math.sin(lat)
        * math.cos(angular_distance)
        + math.cos(lat)
        * math.sin(angular_distance)
        * math.cos(bearing)
    )

    destination_lon = lon + math.atan2(
        math.sin(bearing)
        * math.sin(angular_distance)
        * math.cos(lat),

        math.cos(angular_distance)
        - math.sin(lat)
        * math.sin(destination_lat)
    )

    return {
        "latitude": math.degrees(destination_lat),
        "longitude": (
            (math.degrees(destination_lon) + 180)
            % 360
        ) - 180
    }


def generate_wavefront(
    latitude,
    longitude,
    ocean_depth_m,
    elapsed_minutes
):
    radius = propagation_distance(
        ocean_depth_m,
        elapsed_minutes
    )

    points = []

    for bearing in range(0, 361, 2):
        points.append(
            destination_point(
                latitude,
                longitude,
                radius,
                bearing
            )
        )

    return {
        "radius_km": radius,
        "elapsed_minutes": elapsed_minutes,
        "points": points
    }
