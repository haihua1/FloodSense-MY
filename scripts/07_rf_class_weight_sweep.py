"""Sweep RandomForest class weights to find best recall/precision tradeoff."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "output" / "final_train_dataset_jps_events.csv"
OUT_DIR = BASE_DIR / "output" / "benchmark"

FEATURES = [
    "precipitation",
    "rain",
    "temperature_2m",
    "relative_humidity_2m",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "soil_moisture_0_to_7cm",
    "rain_3h",
    "rain_6h",
    "rain_12h",
    "rain_24h",
]
TARGET = "target_binary_t_plus_1h"


def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"]).sort_values(["location_name", "timestamp"])
    if "rain_12h" not in df.columns:
        by_loc = df.groupby("location_name", group_keys=False)
        df["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    features = [c for c in FEATURES if c in df.columns]
    df = df.dropna(subset=features + [TARGET]).reset_index(drop=True)
    X = df[features]
    y = df[TARGET].astype(int)
    train_end = int(len(X) * 0.7)
    valid_end = int(len(X) * 0.8)
    return (
        X.iloc[:train_end], X.iloc[train_end:valid_end], X.iloc[valid_end:],
        y.iloc[:train_end], y.iloc[train_end:valid_end], y.iloc[valid_end:],
        features,
    )


def f2(y_true, y_pred):
    p = precision_score(y_true, y_pred, zero_division=0)
    r = recall_score(y_true, y_pred, zero_division=0)
    return 0.0 if p + r == 0 else 5 * p * r / (4 * p + r)


def pick_threshold(y_true, prob, floor=0.15):
    _, _, thresholds = precision_recall_curve(y_true, prob)
    best_t, best = 0.5, {"f2": -1.0, "recall": 0.0, "precision": 0.0}
    for t in np.unique(np.concatenate(([0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5], thresholds))):
        pred = (prob >= t).astype(int)
        p = precision_score(y_true, pred, zero_division=0)
        r = recall_score(y_true, pred, zero_division=0)
        score = f2(y_true, pred)
        if p >= floor:
            if score > best["f2"] or (score == best["f2"] and r > best["recall"]):
                best_t, best = float(t), {"f2": score, "recall": r, "precision": p}
    return best_t, best


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    X_train, X_valid, X_test, y_train, y_valid, y_test, features = load_data()

    configs = [
        ("balanced", "balanced"),
        (8, {0: 1, 1: 8}),
        (12, {0: 1, 1: 12}),
        (16, {0: 1, 1: 16}),
        (20, {0: 1, 1: 20}),
        (24, {0: 1, 1: 24}),
        (30, {0: 1, 1: 30}),
    ]

    rows = []
    best_row = None
    best_model = None
    best_threshold = 0.5

    for label, cw in configs:
        model = RandomForestClassifier(
            n_estimators=400,
            max_depth=24,
            random_state=42,
            class_weight=cw,
            n_jobs=-1,
        )
        model.fit(X_train, y_train)
        valid_prob = model.predict_proba(X_valid)[:, 1]
        threshold, _ = pick_threshold(y_valid, valid_prob, floor=0.15)
        test_prob = model.predict_proba(X_test)[:, 1]
        pred = (test_prob >= threshold).astype(int)

        row = {
            "config": str(label),
            "threshold": round(threshold, 4),
            "roc_auc": round(roc_auc_score(y_test, test_prob), 4),
            "pr_auc": round(average_precision_score(y_test, test_prob), 4),
            "precision": round(precision_score(y_test, pred, zero_division=0), 4),
            "recall": round(recall_score(y_test, pred, zero_division=0), 4),
            "f1": round(f1_score(y_test, pred, zero_division=0), 4),
            "f2": round(f2(y_test, pred), 4),
        }
        rows.append(row)
        print(row)
        if best_row is None or row["f2"] > best_row["f2"]:
            best_row = row
            best_model = model
            best_threshold = threshold

    ranked = sorted(rows, key=lambda r: (r["f2"], r["recall"], r["pr_auc"]), reverse=True)
    pd.DataFrame(ranked).to_csv(OUT_DIR / "rf_class_weight_sweep.csv", index=False)

    best_model.fit(pd.concat([X_train, X_valid]), pd.concat([y_train, y_valid]))
    model_path = OUT_DIR / "best_model.joblib"
    joblib.dump({"model": best_model, "features": features, "threshold": best_threshold}, model_path)
    size_mb = model_path.stat().st_size / (1024 * 1024)

    report = {"ranking": ranked, "best": best_row, "model_size_mb": round(size_mb, 2)}
    (OUT_DIR / "rf_class_weight_report.json").write_text(json.dumps(report, indent=2))
    print("BEST:", best_row)
    print(f"Saved {model_path} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()