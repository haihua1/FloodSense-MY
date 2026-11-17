"""Train the production high-recall Random Forest (class_weight 1:20)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "output" / "final_train_dataset_jps_events.csv"
MODEL_PATH = BASE_DIR / "output" / "rf_model.joblib"
BACKUP_PATH = BASE_DIR / "output" / "rf_model_balanced_backup.joblib"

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


def choose_threshold(y_true: pd.Series, probabilities: np.ndarray) -> tuple[float, dict[str, float]]:
    _, _, thresholds = precision_recall_curve(y_true, probabilities)
    best_threshold = 0.5
    best_metrics = {"precision": 0.0, "recall": 0.0, "f1": 0.0, "f2": -1.0}

    for threshold in np.unique(np.concatenate(([0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5], thresholds))):
        pred = (probabilities >= float(threshold)).astype(int)
        precision = precision_score(y_true, pred, zero_division=0)
        recall = recall_score(y_true, pred, zero_division=0)
        f1 = f1_score(y_true, pred, zero_division=0)
        f2 = (5 * precision * recall / (4 * precision + recall)) if (precision + recall) > 0 else 0.0
        candidate = {
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
            "f2": float(f2),
        }

        meets_floor = precision >= 0.20
        best_meets_floor = best_metrics["precision"] >= 0.20
        if meets_floor and not best_meets_floor:
            best_threshold = float(threshold)
            best_metrics = candidate
        elif meets_floor == best_meets_floor:
            if candidate["f2"] > best_metrics["f2"] or (
                candidate["f2"] == best_metrics["f2"] and candidate["recall"] > best_metrics["recall"]
            ):
                best_threshold = float(threshold)
                best_metrics = candidate

    return best_threshold, best_metrics


def main() -> None:
    df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"]).sort_values(["location_name", "timestamp"])
    if "rain_12h" not in df.columns:
        df["rain_12h"] = (
            df.groupby("location_name", group_keys=False)["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
        )

    features = [col for col in FEATURES if col in df.columns]
    df = df.dropna(subset=features + [TARGET]).reset_index(drop=True)
    X = df[features]
    y = df[TARGET].astype(int)

    train_end = int(len(df) * 0.7)
    valid_end = int(len(df) * 0.8)
    X_train, X_valid, X_test = X.iloc[:train_end], X.iloc[train_end:valid_end], X.iloc[valid_end:]
    y_train, y_valid, y_test = y.iloc[:train_end], y.iloc[train_end:valid_end], y.iloc[valid_end:]

    model = RandomForestClassifier(
        n_estimators=400,
        max_depth=24,
        random_state=42,
        class_weight={0: 1, 1: 20},
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    valid_prob = model.predict_proba(X_valid)[:, 1]
    threshold, val_metrics = choose_threshold(y_valid, valid_prob)

    model.fit(pd.concat([X_train, X_valid]), pd.concat([y_train, y_valid]))
    test_prob = model.predict_proba(X_test)[:, 1]
    pred = (test_prob >= threshold).astype(int)

    if MODEL_PATH.exists():
        shutil.copy2(MODEL_PATH, BACKUP_PATH)
        print(f"Backed up previous model to {BACKUP_PATH}")

    artifact = {
        "model": model,
        "features": features,
        "threshold": threshold,
        "model_type": "random_forest_high_recall",
        "class_weight": {0: 1, 1: 20},
    }
    joblib.dump(artifact, MODEL_PATH, compress=3)
    size_mb = MODEL_PATH.stat().st_size / (1024 * 1024)

    metrics = [
        "Model: Random Forest high-recall (class_weight 1:20)",
        f"Rows total: {len(df):,}",
        f"Test rows: {len(X_test):,}",
        f"Features used ({len(features)}): {', '.join(features)}",
        f"Selected threshold: {threshold:.4f}",
        f"Validation F2: {val_metrics['f2']:.4f}",
        f"Test Precision: {precision_score(y_test, pred, zero_division=0):.4f}",
        f"Test Recall: {recall_score(y_test, pred, zero_division=0):.4f}",
        f"Test F1: {f1_score(y_test, pred, zero_division=0):.4f}",
        f"Test ROC-AUC: {roc_auc_score(y_test, test_prob):.4f}",
        f"Test PR-AUC: {average_precision_score(y_test, test_prob):.4f}",
        "",
        str(confusion_matrix(y_test, pred)),
        "",
        classification_report(y_test, pred, zero_division=0),
    ]
    (BASE_DIR / "output" / "model_metrics.txt").write_text("\n".join(metrics), encoding="utf-8")

    pd.DataFrame(
        {"feature": features, "importance": model.feature_importances_}
    ).sort_values("importance", ascending=False).to_csv(BASE_DIR / "output" / "feature_importance.csv", index=False)

    metadata = {
        "model_type": "random_forest_high_recall",
        "threshold": threshold,
        "features": features,
        "class_weight": {"0": 1, "1": 20},
        "validation_metrics": val_metrics,
        "test_metrics": {
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "f1": float(f1_score(y_test, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, test_prob)),
            "pr_auc": float(average_precision_score(y_test, test_prob)),
        },
    }
    (BASE_DIR / "output" / "rf_model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Saved {MODEL_PATH} ({size_mb:.1f} MB)")
    print(f"Threshold: {threshold:.4f}")
    print(f"Test recall: {metadata['test_metrics']['recall']:.4f}")
    print(f"Test precision: {metadata['test_metrics']['precision']:.4f}")


if __name__ == "__main__":
    main()