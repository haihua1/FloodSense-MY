from __future__ import annotations

import argparse
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests


OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
JPS_FLOOD_URL = (
    "https://archive.data.gov.my/data/dataset/"
    "2852abee-4440-4c98-ba14-105d5388065f/resource/"
    "16ba6d68-d8af-44b4-931a-6a778d7e47a2/download/"
    "rekod-banjir-2000-hingga-2010.csv"
)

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

STATE_NAME_MAP = {
    "WP Kuala Lumpur": "Wilayah Persekutuan Kuala Lumpur",
}

PATTERN_CROSS_MONTH = re.compile(
    r"(?<![\d/])(\d{1,2})/(\d{1,2})\s*-\s*(\d{1,2})/(\d{1,2})(?!/\d)"
)
PATTERN_SAME_MONTH = re.compile(
    r"(?<![\d/])(\d{1,2})\s*-\s*(\d{1,2})/(\d{1,2})(?!/\d)"
)
PATTERN_SINGLE_DAY = re.compile(
    r"(?<![\d/])(\d{1,2})/(\d{1,2})(?!/\d)"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build an hourly flood-event dataset using Open-Meteo weather and "
            "official JPS Malaysia flood-event records from 2000 to 2010."
        )
    )
    parser.add_argument("--locations", required=True, help="CSV with location_name, latitude, longitude, state")
    parser.add_argument("--weather-out", required=True, help="Output CSV for downloaded hourly weather")
    parser.add_argument("--labels-out", required=True, help="Output CSV for parsed daily JPS labels")
    parser.add_argument("--dataset-out", required=True, help="Output CSV for merged final dataset")
    parser.add_argument("--start-date", default="2000-01-01", help="Start date, default 2000-01-01")
    parser.add_argument("--end-date", default="2010-12-31", help="End date, default 2010-12-31")
    return parser.parse_args()


def normalize_state_name(name: str) -> str:
    cleaned = str(name).strip()
    return STATE_NAME_MAP.get(cleaned, cleaned)


def load_locations(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"location_name", "latitude", "longitude", "state"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Locations CSV missing columns: {sorted(missing)}")
    return df


def download_weather(locations: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []

    for _, row in locations.iterrows():
        params = {
            "latitude": float(row["latitude"]),
            "longitude": float(row["longitude"]),
            "start_date": start_date,
            "end_date": end_date,
            "hourly": ",".join(HOURLY_VARS),
            "timezone": "Asia/Kuala_Lumpur",
        }
        response = requests.get(OPEN_METEO_URL, params=params, timeout=120)
        response.raise_for_status()
        payload = response.json()

        hourly = pd.DataFrame(payload["hourly"])
        hourly.rename(columns={"time": "timestamp"}, inplace=True)
        hourly["timestamp"] = pd.to_datetime(hourly["timestamp"])
        hourly["location_name"] = row["location_name"]
        hourly["latitude"] = row["latitude"]
        hourly["longitude"] = row["longitude"]
        hourly["state"] = row["state"]

        frames.append(hourly)
        print(f"Downloaded {row['location_name']}: {len(hourly):,} rows")

    result = pd.concat(frames, ignore_index=True)
    result.sort_values(["location_name", "timestamp"], inplace=True)
    result.reset_index(drop=True, inplace=True)
    return result


def add_date_if_valid(year: int, month: int, day: int, out: list[date]) -> None:
    try:
        out.append(date(year, month, day))
    except ValueError:
        return


def expand_dates_from_text(year: int, text: str) -> list[date]:
    text = str(text)
    found: list[date] = []

    for match in PATTERN_CROSS_MONTH.finditer(text):
        start_day, start_month, end_day, end_month = map(int, match.groups())
        try:
            current = date(year, start_month, start_day)
            end_date = date(year, end_month, end_day)
        except ValueError:
            continue
        while current <= end_date:
            found.append(current)
            current += timedelta(days=1)

    text = PATTERN_CROSS_MONTH.sub(" ", text)

    for match in PATTERN_SAME_MONTH.finditer(text):
        start_day, end_day, month = map(int, match.groups())
        for day_value in range(start_day, end_day + 1):
            add_date_if_valid(year, month, day_value, found)

    text = PATTERN_SAME_MONTH.sub(" ", text)

    for match in PATTERN_SINGLE_DAY.finditer(text):
        day_value, month = map(int, match.groups())
        add_date_if_valid(year, month, day_value, found)

    return sorted(set(found))


def parse_jps_daily_labels() -> pd.DataFrame:
    # The official JPS CSV is a report-style table, not a clean row dataset.
    raw = pd.read_csv(JPS_FLOOD_URL, encoding="latin1", header=None)
    year_columns = {column_index: int(raw.iloc[2, column_index]) for column_index in range(2, 13)}

    rows: list[dict[str, object]] = []
    current_state: str | None = None
    reading_flood_detail = False

    for row_index in range(3, len(raw)):
        item_cell = "" if pd.isna(raw.iloc[row_index, 1]) else str(raw.iloc[row_index, 1]).strip()
        state_cell = "" if pd.isna(raw.iloc[row_index, 14]) else str(raw.iloc[row_index, 14]).strip()

        if state_cell and state_cell != "Negeri":
            current_state = normalize_state_name(state_cell)

        if "River" in item_cell and "Flood" in item_cell:
            reading_flood_detail = True
        elif item_cell and reading_flood_detail:
            reading_flood_detail = False

        if not current_state or not reading_flood_detail:
            continue

        for column_index, year_value in year_columns.items():
            cell_value = raw.iloc[row_index, column_index]
            if pd.isna(cell_value):
                continue

            for parsed_date in expand_dates_from_text(year_value, str(cell_value)):
                rows.append(
                    {
                        "state": current_state,
                        "date": parsed_date.isoformat(),
                        "flood_event": 1,
                    }
                )

    labels = pd.DataFrame(rows).drop_duplicates()
    labels["date"] = pd.to_datetime(labels["date"])
    labels.sort_values(["state", "date"], inplace=True)
    labels.reset_index(drop=True, inplace=True)
    return labels


def build_dataset(weather: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    weather = weather.copy()
    weather["state"] = weather["state"].map(normalize_state_name)
    weather["date"] = weather["timestamp"].dt.normalize()

    df = weather.merge(labels, on=["state", "date"], how="left")
    df["flood_event"] = df["flood_event"].fillna(0).astype(int)

    by_location = df.groupby("location_name", group_keys=False)
    df["rain_3h"] = by_location["precipitation"].transform(
        lambda series: series.rolling(window=3, min_periods=1).sum()
    )
    df["rain_6h"] = by_location["precipitation"].transform(
        lambda series: series.rolling(window=6, min_periods=1).sum()
    )
    df["rain_24h"] = by_location["precipitation"].transform(
        lambda series: series.rolling(window=24, min_periods=1).sum()
    )

    # This fallback uses daily official flood events, so the next-hour target is
    # the next record's event flag within the same location time series.
    df["target_binary_t_plus_1h"] = by_location["flood_event"].shift(-1)
    df = df.dropna(subset=["target_binary_t_plus_1h"]).copy()
    df["target_binary_t_plus_1h"] = df["target_binary_t_plus_1h"].astype(int)

    df.sort_values(["location_name", "timestamp"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def main() -> None:
    args = parse_args()

    Path(args.weather_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.labels_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.dataset_out).parent.mkdir(parents=True, exist_ok=True)

    locations = load_locations(args.locations)
    weather = download_weather(locations, args.start_date, args.end_date)
    weather.to_csv(args.weather_out, index=False)
    print(f"Saved weather CSV to {args.weather_out}")

    labels = parse_jps_daily_labels()
    labels.to_csv(args.labels_out, index=False)
    print(f"Saved daily JPS labels to {args.labels_out}")

    dataset = build_dataset(weather, labels)
    dataset.to_csv(args.dataset_out, index=False)
    print(f"Saved final dataset to {args.dataset_out}")
    print(f"Rows: {len(dataset):,}")
    print(f"Positive rate: {dataset['target_binary_t_plus_1h'].mean():.4f}")


if __name__ == "__main__":
    main()
