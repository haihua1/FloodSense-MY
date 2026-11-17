"""Build and evaluate an honest daily-label flood-risk classification dataset.

The JPS source in this project records flood events by state and calendar day.
It does not identify the exact hour or a station-specific event. Therefore,
every hourly weather row is assigned its state's daily flood-event condition;
this workflow deliberately does not describe the target as next-hour flooding.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_WEATHER = BASE_DIR / "output" / "openmeteo_hourly_2000_2010_klang_valley.csv"
DEFAULT_LABELS = BASE_DIR / "output" / "jps_daily_state_labels_2000_2010.csv"
DEFAULT_OUTPUT_DIR = BASE_DIR / "output" / "flood_risk_workflow"

WEATHER_COLUMNS = {
    "timestamp", "location_name", "state", "precipitation", "rain", "temperature_2m",
    "relative_humidity_2m", "pressure_msl", "cloud_cover", "wind_speed_10m",
    "soil_moisture_0_to_7cm",
}
LABEL_COLUMNS = {"state", "date", "flood_event"}
NUMERIC_WEATHER_COLUMNS = WEATHER_COLUMNS - {"timestamp", "location_name", "state"}
LOCATION_STATE = {
    "Kajang": "Selangor",
    "Klang": "Selangor",
    "Kuala Lumpur": "Wilayah Persekutuan Kuala Lumpur",
    "Subang Jaya": "Selangor",
}
STATE_ALIASES = {"WP Kuala Lumpur": "Wilayah Persekutuan Kuala Lumpur"}
TARGET = "daily_flood_event_condition"
FEATURES = [
    "precipitation", "rain", "rain_3h", "rain_6h", "rain_12h", "rain_24h",
    "rain_lag_1h", "rain_lag_3h", "rain_lag_6h", "temperature_2m",
    "relative_humidity_2m", "pressure_msl", "cloud_cover", "wind_speed_10m",
    "soil_moisture_0_to_7cm",
]


@dataclass
class Evaluation:
    model: str
    threshold: float
    validation_recall: float
    validation_f2: float
    accuracy: float
    precision: float
    recall: float
    f1: float
    f2: float
    roc_auc: float
    true_negatives: int
    false_positives: int
    false_negatives: int
    true_positives: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate, build, and train the daily-label flood-risk prototype.")
    parser.add_argument("--weather-csv", type=Path, default=DEFAULT_WEATHER)
    parser.add_argument("--labels-csv", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--random-state", type=int, default=42)
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def require_file(path: Path, purpose: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"{purpose} file does not exist: {path}")


def normalize_state(value: object) -> str:
    cleaned = " ".join(str(value).strip().split())
    return STATE_ALIASES.get(cleaned, cleaned)


def normalize_location(value: object) -> str:
    cleaned = " ".join(str(value).strip().split())
    canonical = {name.casefold(): name for name in LOCATION_STATE}.get(cleaned.casefold())
    if canonical is None:
        raise ValueError(f"Unexpected location name {cleaned!r}. Expected: {sorted(LOCATION_STATE)}")
    return canonical


def validate_weather(path: Path) -> tuple[pd.DataFrame, dict[str, object]]:
    require_file(path, "Weather")
    logging.info("Loading weather data: %s", path)
    raw = pd.read_csv(path)
    missing = WEATHER_COLUMNS - set(raw.columns)
    if missing:
        raise ValueError(f"Weather CSV is missing required columns: {sorted(missing)}")

    report: dict[str, object] = {"rows_read": len(raw), "exact_duplicate_rows": int(raw.duplicated().sum())}
    raw["timestamp"] = pd.to_datetime(raw["timestamp"], errors="coerce")
    if invalid_timestamps := int(raw["timestamp"].isna().sum()):
        raise ValueError(f"Weather CSV contains {invalid_timestamps} invalid timestamps.")
    raw["location_name"] = raw["location_name"].map(normalize_location)
    raw["state"] = raw["state"].map(normalize_state)
    inconsistent = raw.apply(lambda row: row["state"] != LOCATION_STATE[row["location_name"]], axis=1)
    if inconsistent.any():
        examples = raw.loc[inconsistent, ["location_name", "state"]].drop_duplicates().to_dict("records")
        raise ValueError(f"Weather location/state pairs are inconsistent: {examples}")

    for column in NUMERIC_WEATHER_COLUMNS:
        raw[column] = pd.to_numeric(raw[column], errors="coerce")
    missing_numeric = {column: int(raw[column].isna().sum()) for column in NUMERIC_WEATHER_COLUMNS}
    missing_numeric = {column: count for column, count in missing_numeric.items() if count}
    if missing_numeric:
        raise ValueError(f"Weather CSV contains missing or non-numeric values: {missing_numeric}")
    negative_rain = {column: int((raw[column] < 0).sum()) for column in ("precipitation", "rain")}
    if any(negative_rain.values()):
        raise ValueError(f"Weather CSV contains negative rainfall values: {negative_rain}")
    duplicate_keys = raw.duplicated(["location_name", "timestamp"], keep=False)
    if duplicate_keys.any():
        examples = raw.loc[duplicate_keys, ["location_name", "timestamp"]].head(10).to_dict("records")
        raise ValueError(f"Weather CSV contains duplicate location/timestamp records: {examples}")

    raw.sort_values(["location_name", "timestamp"], inplace=True)
    raw.reset_index(drop=True, inplace=True)
    gaps = raw.groupby("location_name")["timestamp"].diff().dropna().ne(pd.Timedelta(hours=1)).sum()
    report.update({
        "rows_valid": len(raw),
        "date_range": [raw["timestamp"].min().isoformat(), raw["timestamp"].max().isoformat()],
        "locations": sorted(raw["location_name"].unique().tolist()),
        "hourly_gaps": int(gaps),
        "missing_numeric_values": missing_numeric,
        "negative_rainfall_values": negative_rain,
    })
    logging.info("Weather validation passed: %s rows across %s locations.", len(raw), raw["location_name"].nunique())
    return raw, report


def validate_labels(path: Path) -> tuple[pd.DataFrame, dict[str, object]]:
    require_file(path, "Flood-event labels")
    logging.info("Loading daily JPS flood-event labels: %s", path)
    rows_read = len(pd.read_csv(path))
    raw = pd.read_csv(path)
    missing = LABEL_COLUMNS - set(raw.columns)
    if missing:
        raise ValueError(f"Flood-event CSV is missing required columns: {sorted(missing)}")
    raw["state"] = raw["state"].map(normalize_state)
    raw["date"] = pd.to_datetime(raw["date"], errors="coerce").dt.normalize()
    if invalid_dates := int(raw["date"].isna().sum()):
        raise ValueError(f"Flood-event CSV contains {invalid_dates} invalid dates.")
    raw["flood_event"] = pd.to_numeric(raw["flood_event"], errors="coerce")
    invalid_targets = raw["flood_event"].isna() | ~raw["flood_event"].isin([0, 1])
    if invalid_targets.any():
        examples = raw.loc[invalid_targets, ["state", "date", "flood_event"]].head(10).to_dict("records")
        raise ValueError(f"Flood-event CSV contains invalid binary labels: {examples}")
    raw["flood_event"] = raw["flood_event"].astype(int)
    duplicate_keys = raw.duplicated(["state", "date"], keep=False)
    if duplicate_keys.any():
        duplicates = raw.loc[duplicate_keys, ["state", "date", "flood_event"]]
        if duplicates.groupby(["state", "date"])["flood_event"].nunique().gt(1).any():
            raise ValueError("Flood-event CSV has conflicting labels for the same state and date.")
        raw = raw.drop_duplicates(["state", "date"]).copy()
        logging.warning("Removed exact duplicate state/date flood labels.")
    raw.sort_values(["state", "date"], inplace=True)
    raw.reset_index(drop=True, inplace=True)
    report = {
        "rows_read": rows_read, "rows_valid": len(raw),
        "date_range": [raw["date"].min().date().isoformat(), raw["date"].max().date().isoformat()],
        "states": sorted(raw["state"].unique().tolist()), "invalid_dates": 0,
        "event_rows": int((raw["flood_event"] == 1).sum()),
    }
    logging.info("Flood-event label validation passed: %s state/day event rows.", len(raw))
    return raw, report


def build_modelling_dataset(weather: pd.DataFrame, labels: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    working = weather.copy()
    working["date"] = working["timestamp"].dt.normalize()
    # A missing state/day row in the event-only JPS register means no recorded event.
    merged = working.merge(labels, on=["state", "date"], how="left", validate="many_to_one")
    merged["flood_event"] = merged["flood_event"].fillna(0).astype(int)
    grouped_rain = merged.groupby("location_name", group_keys=False)["precipitation"]
    for hours in (3, 6, 12, 24):
        merged[f"rain_{hours}h"] = grouped_rain.transform(
            lambda series, window=hours: series.rolling(window=window, min_periods=window).sum()
        )
    for hours in (1, 3, 6):
        merged[f"rain_lag_{hours}h"] = grouped_rain.shift(hours)
    merged[TARGET] = merged["flood_event"]
    rows_before_warmup = len(merged)
    # Only the first 23 rows per location lack a complete 24-hour rainfall history.
    merged = merged.dropna(subset=FEATURES).copy()
    merged.sort_values(["timestamp", "location_name"], inplace=True)
    merged.reset_index(drop=True, inplace=True)
    counts = merged[TARGET].value_counts().reindex([0, 1], fill_value=0)
    report = {
        "rows_before_feature_warmup": rows_before_warmup,
        "rows_after_preprocessing": len(merged),
        "rows_dropped_for_incomplete_rolling_history": rows_before_warmup - len(merged),
        "target_definition": "State/day flood-event condition assigned to hourly weather records; not exact hourly occurrence or operational warning.",
        "daily_label_assignment": "Join by normalized state and calendar date. JPS event-register days are 1; absent state/day rows are 0 (no recorded event).",
        "non_flood_records": int(counts[0]), "flood_event_records": int(counts[1]),
        "non_flood_percent": round(float(counts[0] / len(merged) * 100), 4),
        "flood_event_percent": round(float(counts[1] / len(merged) * 100), 4),
        "is_imbalanced": bool(counts[1] / len(merged) < 0.2), "features": FEATURES,
    }
    logging.info("Built modelling dataset: %s rows (%s flood-event, %.2f%%).", len(merged), counts[1], report["flood_event_percent"])
    return merged, report


def split_by_date(dataset: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    dates = pd.Index(sorted(dataset["date"].unique()))
    if len(dates) < 10:
        raise ValueError("At least ten distinct dates are required for a temporal split.")
    train_end, validation_end = int(len(dates) * 0.70), int(len(dates) * 0.85)
    splits = (dates[:train_end], dates[train_end:validation_end], dates[validation_end:])
    frames = tuple(dataset[dataset["date"].isin(split_dates)].copy() for split_dates in splits)
    names = ("train", "validation", "test")
    report = {
        name: {"start": str(split_dates.min().date()), "end": str(split_dates.max().date()), "rows": len(frame)}
        for name, split_dates, frame in zip(names, splits, frames)
    }
    for name, frame in zip(names, frames):
        if frame[TARGET].nunique() < 2:
            raise ValueError(f"The {name} date range has only one target class; adjust the split.")
    logging.info("Temporal split: %s", report)
    return (*frames, report)


def f2_score(y_true: pd.Series, y_pred: np.ndarray) -> float:
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    return float(5 * precision * recall / (4 * precision + recall)) if precision + recall else 0.0


def choose_threshold(y_true: pd.Series, probabilities: np.ndarray) -> float:
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    # Each threshold maps to precision/recall at the same index. Computing F2
    # from those vectors avoids repeatedly rescoring every validation row.
    f2_values = np.divide(
        5 * precision[:-1] * recall[:-1],
        4 * precision[:-1] + recall[:-1],
        out=np.zeros_like(precision[:-1]),
        where=(4 * precision[:-1] + recall[:-1]) != 0,
    )
    return float(thresholds[int(np.argmax(f2_values))])


def score_model(name: str, model: object, train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame, sample_weight: np.ndarray | None = None) -> tuple[Evaluation, object]:
    model.fit(train[FEATURES], train[TARGET], **({"sample_weight": sample_weight} if sample_weight is not None else {}))
    validation_probabilities = model.predict_proba(validation[FEATURES])[:, 1]
    threshold = choose_threshold(validation[TARGET], validation_probabilities)
    validation_predictions = (validation_probabilities >= threshold).astype(int)
    combined_x = pd.concat([train[FEATURES], validation[FEATURES]])
    combined_y = pd.concat([train[TARGET], validation[TARGET]])
    combined_weight = None if sample_weight is None else np.where(combined_y.to_numpy() == 1, 20.0, 1.0)
    model.fit(combined_x, combined_y, **({"sample_weight": combined_weight} if combined_weight is not None else {}))
    probabilities = model.predict_proba(test[FEATURES])[:, 1]
    predictions = (probabilities >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(test[TARGET], predictions, labels=[0, 1]).ravel()
    return Evaluation(name, round(threshold, 6), round(float(recall_score(validation[TARGET], validation_predictions, zero_division=0)), 6), round(f2_score(validation[TARGET], validation_predictions), 6), round(float(accuracy_score(test[TARGET], predictions)), 6), round(float(precision_score(test[TARGET], predictions, zero_division=0)), 6), round(float(recall_score(test[TARGET], predictions, zero_division=0)), 6), round(float(f1_score(test[TARGET], predictions, zero_division=0)), 6), round(f2_score(test[TARGET], predictions), 6), round(float(roc_auc_score(test[TARGET], probabilities)), 6), int(tn), int(fp), int(fn), int(tp)), model


def build_models(random_state: int) -> list[tuple[str, object, bool]]:
    return [
        ("Logistic Regression (balanced)", Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(solver="saga", max_iter=20, tol=1e-2, class_weight="balanced", random_state=random_state))]), False),
        ("Decision Tree (balanced)", DecisionTreeClassifier(max_depth=16, min_samples_leaf=20, class_weight="balanced", random_state=random_state), False),
        ("Random Forest (class weight 1:20)", RandomForestClassifier(n_estimators=350, max_depth=24, min_samples_leaf=2, class_weight={0: 1, 1: 20}, random_state=random_state, n_jobs=-1), False),
        ("Histogram Gradient Boosting (weighted)", HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=31, random_state=random_state), True),
    ]


def train_models(train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame, random_state: int) -> tuple[pd.DataFrame, object, Evaluation]:
    results: list[Evaluation] = []
    fitted: dict[str, object] = {}
    for name, model, weighted in build_models(random_state):
        logging.info("Training %s", name)
        train_weight = np.where(train[TARGET].to_numpy() == 1, 20.0, 1.0) if weighted else None
        result, fitted_model = score_model(name, model, train, validation, test, train_weight)
        results.append(result)
        fitted[name] = fitted_model
        logging.info("%s: recall=%.3f, false negatives=%s, F2=%.3f", name, result.recall, result.false_negatives, result.f2)
    results_df = pd.DataFrame([asdict(result) for result in results]).sort_values(["validation_f2", "validation_recall"], ascending=[False, False]).reset_index(drop=True)
    selected = next(result for result in results if result.model == results_df.iloc[0]["model"])
    return results_df, fitted[selected.model], selected


def main() -> None:
    args = parse_args()
    configure_logging()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    weather, weather_report = validate_weather(args.weather_csv)
    labels, label_report = validate_labels(args.labels_csv)
    dataset, dataset_report = build_modelling_dataset(weather, labels)
    train, validation, test, split_report = split_by_date(dataset)

    dataset.to_csv(args.output_dir / "cleaned_daily_label_flood_risk_dataset.csv", index=False)
    (args.output_dir / "feature_list.json").write_text(json.dumps(FEATURES, indent=2), encoding="utf-8")
    preprocessing = {
        "weather_csv": str(args.weather_csv), "labels_csv": str(args.labels_csv),
        "sort_order": ["location_name", "timestamp"], "feature_windows_hours": [3, 6, 12, 24],
        "lag_hours": [1, 3, 6],
        "missing_feature_handling": "Drop first 23 records per location with incomplete 24-hour history; do not impute rainfall totals.",
        "target": TARGET, "target_resolution": "state/day; assigned to hourly rows only for modelling convenience",
        "leakage_controls": "No flood label or future weather feature is used; splits use non-overlapping calendar dates.",
    }
    (args.output_dir / "preprocessing_config.json").write_text(json.dumps(preprocessing, indent=2), encoding="utf-8")
    results, selected_model, selected_evaluation = train_models(train, validation, test, args.random_state)
    results.to_csv(args.output_dir / "model_comparison.csv", index=False)
    artifact = {
        "model": selected_model, "features": FEATURES, "threshold": selected_evaluation.threshold,
        "target": TARGET, "target_resolution": preprocessing["target_resolution"],
        "warning": "Academic prototype only; not station-specific, real-time, or an operational flood warning system.",
    }
    joblib.dump(artifact, args.output_dir / "selected_flood_risk_model.joblib", compress=3)
    report = {
        "source_validation": {"weather": weather_report, "flood_event_labels": label_report},
        "dataset": dataset_report, "temporal_split": split_report,
        "model_selection": {
            "selection_rule": "Highest validation F2, then validation recall. The test set is evaluated once after model selection; thresholds are selected on validation data only.",
            "selected_model": asdict(selected_evaluation),
            "class_imbalance_handling": "Class weights/sample weights are training-only; no resampling is applied.",
        },
        "methodological_limitations": artifact["warning"],
    }
    (args.output_dir / "workflow_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    logging.info("Saved dataset, configuration, comparison, model, and report to %s", args.output_dir)


if __name__ == "__main__":
    main()
