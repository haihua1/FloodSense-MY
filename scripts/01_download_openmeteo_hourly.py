from __future__ import annotations

import argparse
import io
from dataclasses import dataclass
from typing import Iterable

import pandas as pd
import requests

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_VARS = [
    "precipitation",
    "rain",
    "temperature_2m",
    "relative_humidity_2m",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "soil_moisture_0_to_7cm",
]
TIMEZONE = "Asia/Kuala_Lumpur"


@dataclass
class Location:
    location_name: str
    latitude: float
    longitude: float
    state: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download hourly weather features from Open-Meteo.")
    parser.add_argument("--locations", required=True, help="CSV with columns: location_name, latitude, longitude, state(optional)")
    parser.add_argument("--start-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--out", required=True, help="Output CSV path")
    return parser.parse_args()


def load_locations(path: str) -> list[Location]:
    df = pd.read_csv(path)
    required = {"location_name", "latitude", "longitude"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Locations CSV is missing columns: {sorted(missing)}")
    locations: list[Location] = []
    for _, row in df.iterrows():
        locations.append(
            Location(
                location_name=str(row["location_name"]),
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                state=str(row["state"]) if "state" in df.columns and pd.notna(row.get("state")) else None,
            )
        )
    return locations


def download_location(loc: Location, start_date: str, end_date: str) -> pd.DataFrame:
    params = {
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARS),
        "timezone": TIMEZONE,
    }
    response = requests.get(BASE_URL, params=params, timeout=120)
    response.raise_for_status()
    payload = response.json()

    if "hourly" not in payload:
        raise ValueError(f"No hourly data returned for {loc.location_name}")

    hourly = pd.DataFrame(payload["hourly"])
    if hourly.empty:
        raise ValueError(f"Empty hourly data returned for {loc.location_name}")

    hourly.rename(columns={"time": "timestamp"}, inplace=True)
    hourly["timestamp"] = pd.to_datetime(hourly["timestamp"])
    hourly["location_name"] = loc.location_name
    hourly["latitude"] = loc.latitude
    hourly["longitude"] = loc.longitude
    if loc.state:
        hourly["state"] = loc.state
    return hourly


def main() -> None:
    args = parse_args()
    locations = load_locations(args.locations)

    frames: list[pd.DataFrame] = []
    for loc in locations:
        print(f"Downloading {loc.location_name} ...")
        df = download_location(loc, args.start_date, args.end_date)
        frames.append(df)
        print(f"  rows: {len(df):,}")

    result = pd.concat(frames, ignore_index=True)
    result.sort_values(["location_name", "timestamp"], inplace=True)
    result.to_csv(args.out, index=False)
    print(f"Saved {args.out} with {len(result):,} rows")


if __name__ == "__main__":
    main()
