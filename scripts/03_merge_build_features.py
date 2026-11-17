from __future__ import annotations

import argparse

import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge weather features and Malaysia flood labels, then build lag features.")
    parser.add_argument("--weather-csv", required=True)
    parser.add_argument("--labels-csv", required=True)
    parser.add_argument("--out", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    weather = pd.read_csv(args.weather_csv, parse_dates=["timestamp"])
    labels = pd.read_csv(args.labels_csv, parse_dates=["timestamp"])

    required_weather = {
        "timestamp", "location_name", "precipitation", "rain", "temperature_2m",
        "relative_humidity_2m", "pressure_msl", "cloud_cover", "wind_speed_10m",
        "soil_moisture_0_to_7cm"
    }
    missing_weather = required_weather - set(weather.columns)
    if missing_weather:
        raise ValueError(f"Missing weather columns: {sorted(missing_weather)}")

    required_labels = {"timestamp", "location_name", "water_level_m", "flood_risk_binary", "flood_risk_4class"}
    missing_labels = required_labels - set(labels.columns)
    if missing_labels:
        raise ValueError(f"Missing label columns: {sorted(missing_labels)}")

    df = pd.merge(
        weather,
        labels[["timestamp", "location_name", "water_level_m", "flood_risk_binary", "flood_risk_4class"]],
        on=["timestamp", "location_name"],
        how="inner",
    )

    df.sort_values(["location_name", "timestamp"], inplace=True)

    by_loc = df.groupby("location_name", group_keys=False)
    df["rain_3h"] = by_loc["precipitation"].rolling(3).sum().reset_index(level=0, drop=True)
    df["rain_6h"] = by_loc["precipitation"].rolling(6).sum().reset_index(level=0, drop=True)
    df["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    df["rain_24h"] = by_loc["precipitation"].rolling(24).sum().reset_index(level=0, drop=True)
    df["water_level_change_1h"] = by_loc["water_level_m"].diff()
    df["water_level_change_3h"] = by_loc["water_level_m"].diff(3)
    df["target_binary_t_plus_1h"] = by_loc["flood_risk_binary"].shift(-1)
    df["target_4class_t_plus_1h"] = by_loc["flood_risk_4class"].shift(-1)

    df = df.dropna(subset=[
        "rain_3h", "rain_6h", "rain_12h", "rain_24h",
        "water_level_change_1h", "water_level_change_3h",
        "target_binary_t_plus_1h", "target_4class_t_plus_1h"
    ])

    df.to_csv(args.out, index=False)
    print(f"Saved {args.out} with {len(df):,} rows")
    print("Binary flood rate:", round(float(df["target_binary_t_plus_1h"].mean()), 4))


if __name__ == "__main__":
    main()
