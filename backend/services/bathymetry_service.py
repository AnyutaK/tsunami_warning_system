
import hashlib
import math
from pathlib import Path
from io import StringIO

import requests
import pandas as pd
import numpy as np

from global_land_mask import globe

BASE_URL = (
    "https://oceanwatch.pifsc.noaa.gov/"
    "erddap/griddap/ETOPO_2022_v1_60s.csv"
)

CACHE_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "bathymetry"
)

CACHE_DIR.mkdir(parents=True, exist_ok=True)


def download_grid(
    south,
    north,
    west,
    east,
    stride=15
):
    if not -90 <= south < north <= 90:
        raise ValueError("Invalid latitude bounds")

    if not 0 <= west < east <= 360:
        raise ValueError("Invalid longitude bounds")

    if stride < 1:
        raise ValueError("Stride must be positive")

    estimated_points = (
        ((north - south) * 60 / stride + 2)
        * ((east - west) * 60 / stride + 2)
    )

    if estimated_points > 500000:
        raise ValueError("Requested grid is too large")

    query = (
        f"z[({south}):{stride}:({north})]"
        f"[({west}):{stride}:({east})]"
    )

    cache_key = hashlib.sha256(
        query.encode()
    ).hexdigest()[:20]

    cache_file = CACHE_DIR / f"{cache_key}.csv"

    if cache_file.exists():
        return pd.read_csv(cache_file)

    response = requests.get(
        f"{BASE_URL}?{query}",
        timeout=120
    )

    response.raise_for_status()

    df = pd.read_csv(
        StringIO(response.text),
        skiprows=[1]
    )

    df = df.rename(
        columns={"z": "elevation_m"}
    )

    required = [
        "latitude",
        "longitude",
        "elevation_m"
    ]

    df = df[required].apply(
        pd.to_numeric,
        errors="coerce"
    )

    df = df.replace(-99999, np.nan)
    df = df.dropna()

    if df.empty:
        raise ValueError("Empty bathymetry grid")

    df["longitude"] = (
        (df["longitude"] + 180) % 360
    ) - 180

    df["is_ocean"] = (
        (df["elevation_m"] < 0)
        & globe.is_ocean(
            df["latitude"].to_numpy(),
            df["longitude"].to_numpy()
        )
    )

    df["ocean_depth_m"] = np.where(
        df["is_ocean"],
        -df["elevation_m"],
        0.0
    )

    df["wave_speed_kmph"] = (
        np.sqrt(9.81 * df["ocean_depth_m"])
        * 3.6
    )

    df.to_csv(cache_file, index=False)

    return df


def get_point_depth(latitude, longitude):
    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude")

    normalized_lon = longitude % 360

    query = (
        f"z[({latitude})]"
        f"[({normalized_lon})]"
    )

    response = requests.get(
        f"{BASE_URL}?{query}",
        timeout=30
    )

    response.raise_for_status()

    df = pd.read_csv(
        StringIO(response.text),
        skiprows=[1]
    )

    elevation = float(df.iloc[0]["z"])

    if not math.isfinite(elevation) or elevation == -99999:
        raise ValueError("Elevation unavailable")

    sampled_lat = float(df.iloc[0]["latitude"])
    sampled_lon = (
        (float(df.iloc[0]["longitude"]) + 180) % 360
    ) - 180

    is_ocean = bool(
        elevation < 0
        and globe.is_ocean(sampled_lat, sampled_lon)
    )

    depth = -elevation if is_ocean else 0.0

    return {
        "latitude": latitude,
        "longitude": longitude,
        "sampled_latitude": sampled_lat,
        "sampled_longitude": sampled_lon,
        "elevation_m": elevation,
        "ocean_depth_m": depth,
        "is_ocean": is_ocean,
        "wave_speed_kmph": (
            math.sqrt(9.81 * depth) * 3.6
        ),
        "source": "NOAA ETOPO 2022"
    }


if __name__ == "__main__":
    result = get_point_depth(0, 80)

    for key, value in result.items():
        print(f"{key}: {value}")
