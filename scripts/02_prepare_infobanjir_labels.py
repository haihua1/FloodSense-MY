from __future__ import annotations

import argparse
import re
from typing import Iterable

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare Public Infobanjir rainfall/water-level exports into a label table.")
    parser.add_argument("--rainfall-csv", required=True)
    parser.add_argument("--waterlevel-csv", required=True)
    parser.add_argument("--thresholds-csv", required=True)
    parser.add_argument("--station-map-csv", required=True)
    parser.add_argument("--out", required=True)
    return parser.parse_args()


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", str(name).strip().lower())


def find_first_column(columns: Iterable[str], keywords: list[str]) -> str:
    lowered = {str(c).strip().lower(): c for c in columns}
    for candidate_lower, original in lowered.items():
        if all(k in candidate_lower for k in keywords):
            return original
    raise ValueError(f"Could not find a column containing keywords {keywords} in {list(columns)}")


def parse_datetime(df: pd.DataFrame, date_col: str, time_col: str) -> pd.Series:
    return pd.to_datetime(df[date_col].astype(str).str.strip() + " " + df[time_col].astype(str).str.strip(), errors="coerce", dayfirst=True)


def load_infobanjir_rainfall(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    station_col = find_first_column(df.columns, ["station"])
    date_col = find_first_column(df.columns, ["date"])
    time_col = find_first_column(df.columns, ["time"])
    rain_col = find_first_column(df.columns, ["rain"])

    out = pd.DataFrame({
        "station_name": df[station_col].astype(str).str.strip(),
        "timestamp": parse_datetime(df, date_col, time_col),
        "rain_mm": pd.to_numeric(df[rain_col], errors="coerce"),
    })
    out.dropna(subset=["timestamp"], inplace=True)
    out["station_key"] = out["station_name"].map(normalize_name)
    return out


def load_infobanjir_waterlevel(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    station_col = find_first_column(df.columns, ["station"])
    date_col = find_first_column(df.columns, ["date"])
    time_col = find_first_column(df.columns, ["time"])
    wl_col = find_first_column(df.columns, ["water", "level"])

    out = pd.DataFrame({
        "station_name": df[station_col].astype(str).str.strip(),
        "timestamp": parse_datetime(df, date_col, time_col),
        "water_level_m": pd.to_numeric(df[wl_col], errors="coerce"),
    })
    out.dropna(subset=["timestamp"], inplace=True)
    out["station_key"] = out["station_name"].map(normalize_name)
    return out


def load_thresholds(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"station_name", "normal", "alert", "warning", "danger"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Threshold file missing: {sorted(missing)}")
    out = df.copy()
    out["station_key"] = out["station_name"].map(normalize_name)
    return out[["station_key", "normal", "alert", "warning", "danger"]]


def load_station_map(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"location_name", "station_name"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Station map file missing: {sorted(missing)}")
    out = df.copy()
    out["station_key"] = out["station_name"].map(normalize_name)
    return out[["location_name", "station_key"]]


def make_multiclass_label(row: pd.Series) -> int | float:
    wl = row["water_level_m"]
    if pd.isna(wl):
        return np.nan
    if wl >= row["danger"]:
        return 3
    if wl >= row["warning"]:
        return 2
    if wl >= row["alert"]:
        return 1
    return 0


def main() -> None:
    args = parse_args()
    rain = load_infobanjir_rainfall(args.rainfall_csv)
    wl = load_infobanjir_waterlevel(args.waterlevel_csv)
    thresholds = load_thresholds(args.thresholds_csv)
    station_map = load_station_map(args.station_map_csv)

    merged = pd.merge(
        rain,
        wl[["station_key", "timestamp", "water_level_m"]],
        on=["station_key", "timestamp"],
        how="outer",
    )
    merged = pd.merge(merged, thresholds, on="station_key", how="left")
    merged = pd.merge(merged, station_map, on="station_key", how="left")

    merged["flood_risk_4class"] = merged.apply(make_multiclass_label, axis=1)
    merged["flood_risk_binary"] = (merged["flood_risk_4class"] >= 2).astype("float")

    merged.sort_values(["location_name", "station_name", "timestamp"], inplace=True)
    merged.to_csv(args.out, index=False)
    print(f"Saved {args.out} with {len(merged):,} rows")


if __name__ == "__main__":
    main()
