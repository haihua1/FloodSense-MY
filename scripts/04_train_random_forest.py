from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score


FEATURES = [
    "precipitation",
    "rain",
    "temperature_2m",
    "relative_humidity_2m",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "soil_moisture_0_to_7cm",
    "water_level_m",
    "rain_3h",
    "rain_6h",
    "rain_12h",
    "rain_24h",
    "water_level_change_1h",
    "water_level_change_3h",
]
TARGET = "target_binary_t_plus_1h"


def prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    working = df.copy()

    # Derive 12-hour rainfall when the merged dataset only contains 3h/6h/24h windows.
    if "rain_12h" not in working.columns and {"location_name", "precipitation"}.issubset(working.columns):
        by_loc = working.groupby("location_name", group_keys=False)
        working["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)

    available_features = [feature for feature in FEATURES if feature in working.columns]
    if not available_features:
        raise ValueError("No supported feature columns found in the training CSV.")

    return working, available_features


def choose_threshold(y_true: pd.Series, probabilities: np.ndarray) -> tuple[float, dict[str, float]]:
    precisions, recalls, thresholds = precision_recall_curve(y_true, probabilities)

    best_threshold = 0.5
    best_metrics = {
        "precision": 0.0,
        "recall": 0.0,
        "f1": 0.0,
        "f2": -1.0,
    }

    # precision_recall_curve returns one fewer threshold than precision/recall points.
    for threshold in np.unique(np.concatenate(([0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5], thresholds))):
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

        # Favor materially better recall while keeping a usable precision floor.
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a baseline Random Forest model for next-hour flood risk.")
    parser.add_argument("--data-csv", required=True)
    parser.add_argument("--model-out", required=True)
    parser.add_argument("--metrics-out", required=True)
    parser.add_argument("--importance-out", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.data_csv, parse_dates=["timestamp"])
    df = df.sort_values(["location_name", "timestamp"]).reset_index(drop=True)
    df, selected_features = prepare_features(df)

    if TARGET not in df.columns:
        raise ValueError(f"Missing target column: {TARGET}")

    df = df.dropna(subset=selected_features + [TARGET]).reset_index(drop=True)
    X = df[selected_features].copy()
    y = df[TARGET].astype(int)

    train_end = int(len(df) * 0.7)
    valid_end = int(len(df) * 0.8)
    X_train, X_valid, X_test = X.iloc[:train_end], X.iloc[train_end:valid_end], X.iloc[valid_end:]
    y_train, y_valid, y_test = y.iloc[:train_end], y.iloc[train_end:valid_end], y.iloc[valid_end:]

    model = RandomForestClassifier(
        n_estimators=400,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    valid_prob = model.predict_proba(X_valid)[:, 1]
    threshold, threshold_metrics = choose_threshold(y_valid, valid_prob)

    test_prob = model.predict_proba(X_test)[:, 1]
    pred = (test_prob >= threshold).astype(int)
    default_pred = (test_prob >= 0.5).astype(int)

    metrics_text = []
    metrics_text.append(f"Rows total: {len(df):,}")
    metrics_text.append(f"Train rows: {len(X_train):,}")
    metrics_text.append(f"Validation rows: {len(X_valid):,}")
    metrics_text.append(f"Test rows: {len(X_test):,}")
    metrics_text.append(f"Features used ({len(selected_features)}): {', '.join(selected_features)}")
    metrics_text.append(f"Selected threshold: {threshold:.4f}")
    metrics_text.append(
        "Validation threshold metrics: "
        f"precision={threshold_metrics['precision']:.4f}, "
        f"recall={threshold_metrics['recall']:.4f}, "
        f"f1={threshold_metrics['f1']:.4f}, "
        f"f2={threshold_metrics['f2']:.4f}"
    )
    metrics_text.append(f"Accuracy: {accuracy_score(y_test, pred):.4f}")
    metrics_text.append(f"Precision: {precision_score(y_test, pred, zero_division=0):.4f}")
    metrics_text.append(f"Recall: {recall_score(y_test, pred, zero_division=0):.4f}")
    metrics_text.append(f"F1: {f1_score(y_test, pred, zero_division=0):.4f}")
    metrics_text.append(f"ROC-AUC: {roc_auc_score(y_test, test_prob):.4f}")
    metrics_text.append(f"Default 0.5 threshold recall: {recall_score(y_test, default_pred, zero_division=0):.4f}")
    metrics_text.append(f"Default 0.5 threshold F1: {f1_score(y_test, default_pred, zero_division=0):.4f}")
    metrics_text.append("")
    metrics_text.append("Confusion Matrix")
    metrics_text.append(str(confusion_matrix(y_test, pred)))
    metrics_text.append("")
    metrics_text.append("Classification Report")
    metrics_text.append(classification_report(y_test, pred, zero_division=0))

    Path(args.metrics_out).write_text("\n".join(metrics_text), encoding="utf-8")
    artifact = {
        "model": model,
        "features": selected_features,
        "threshold": threshold,
    }
    joblib.dump(artifact, args.model_out)

    importance = pd.DataFrame({
        "feature": selected_features,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)
    importance.to_csv(args.importance_out, index=False)

    metadata_out = Path(args.model_out).with_name("rf_model_metadata.json")
    metadata_out.write_text(
        json.dumps(
            {
                "threshold": threshold,
                "features": selected_features,
                "validation_metrics": threshold_metrics,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Saved model, metrics, and feature importances.")


if __name__ == "__main__":
    main()
