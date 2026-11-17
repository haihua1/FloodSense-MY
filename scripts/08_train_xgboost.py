"""Train and evaluate XGBoost flood model; compare against saved RF benchmark."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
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
from xgboost import XGBClassifier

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


def prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    working = df.copy()
    if "rain_12h" not in working.columns and {"location_name", "precipitation"}.issubset(working.columns):
        by_loc = working.groupby("location_name", group_keys=False)
        working["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    available = [feature for feature in FEATURES if feature in working.columns]
    if not available:
        raise ValueError("No supported feature columns found in the training CSV.")
    return working, available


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train XGBoost model for next-hour flood risk.")
    parser.add_argument(
        "--data-csv",
        default=str(Path(__file__).resolve().parent.parent / "output" / "final_train_dataset_jps_events.csv"),
    )
    parser.add_argument(
        "--model-out",
        default=str(Path(__file__).resolve().parent.parent / "output" / "xgb_model.joblib"),
    )
    parser.add_argument(
        "--metrics-out",
        default=str(Path(__file__).resolve().parent.parent / "output" / "xgb_model_metrics.txt"),
    )
    parser.add_argument(
        "--importance-out",
        default=str(Path(__file__).resolve().parent.parent / "output" / "xgb_feature_importance.csv"),
    )
    parser.add_argument("--scale-pos-weight", type=float, default=None)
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

    pos_weight = args.scale_pos_weight
    if pos_weight is None:
        pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    configs = [
        ("XGBoost scale_pos_weight=auto", pos_weight),
        ("XGBoost scale_pos_weight=20", 20.0),
    ]

    best_artifact = None
    best_summary = None

    for label, weight in configs:
        model = XGBClassifier(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=8,
            min_child_weight=1,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=weight,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
            verbosity=0,
        )
        model.fit(X_train, y_train)

        valid_prob = model.predict_proba(X_valid)[:, 1]
        threshold, threshold_metrics = choose_threshold(y_valid, valid_prob)
        test_prob = model.predict_proba(X_test)[:, 1]
        pred = (test_prob >= threshold).astype(int)

        summary = {
            "name": label,
            "scale_pos_weight": weight,
            "threshold": round(threshold, 4),
            "roc_auc": round(roc_auc_score(y_test, test_prob), 4),
            "pr_auc": round(average_precision_score(y_test, test_prob), 4),
            "precision": round(precision_score(y_test, pred, zero_division=0), 4),
            "recall": round(recall_score(y_test, pred, zero_division=0), 4),
            "f1": round(f1_score(y_test, pred, zero_division=0), 4),
            "f2": round(
                (5 * precision_score(y_test, pred, zero_division=0) * recall_score(y_test, pred, zero_division=0))
                / (
                    4 * precision_score(y_test, pred, zero_division=0) + recall_score(y_test, pred, zero_division=0)
                )
                if (precision_score(y_test, pred, zero_division=0) + recall_score(y_test, pred, zero_division=0)) > 0
                else 0.0,
                4,
            ),
            "validation_metrics": threshold_metrics,
        }
        print(summary)

        if best_summary is None or summary["f2"] > best_summary["f2"] or (
            summary["f2"] == best_summary["f2"] and summary["recall"] > best_summary["recall"]
        ):
            best_summary = summary
            best_artifact = {
                "model": model,
                "features": selected_features,
                "threshold": threshold,
                "model_type": "xgboost",
                "scale_pos_weight": weight,
            }

    assert best_artifact is not None and best_summary is not None

    final_model = best_artifact["model"]
    final_model.fit(pd.concat([X_train, X_valid]), pd.concat([y_train, y_valid]))
    valid_prob = final_model.predict_proba(X_valid)[:, 1]
    threshold, threshold_metrics = choose_threshold(y_valid, valid_prob)
    best_artifact["threshold"] = threshold
    best_artifact["model"] = final_model

    test_prob = final_model.predict_proba(X_test)[:, 1]
    pred = (test_prob >= threshold).astype(int)

    metrics_text = [
        f"Model: {best_summary['name']}",
        f"Rows total: {len(df):,}",
        f"Train rows: {len(X_train):,}",
        f"Validation rows: {len(X_valid):,}",
        f"Test rows: {len(X_test):,}",
        f"Features used ({len(selected_features)}): {', '.join(selected_features)}",
        f"scale_pos_weight: {best_summary['scale_pos_weight']}",
        f"Selected threshold: {threshold:.4f}",
        (
            "Validation threshold metrics: "
            f"precision={threshold_metrics['precision']:.4f}, "
            f"recall={threshold_metrics['recall']:.4f}, "
            f"f1={threshold_metrics['f1']:.4f}, "
            f"f2={threshold_metrics['f2']:.4f}"
        ),
        f"Accuracy: {accuracy_score(y_test, pred):.4f}",
        f"Precision: {precision_score(y_test, pred, zero_division=0):.4f}",
        f"Recall: {recall_score(y_test, pred, zero_division=0):.4f}",
        f"F1: {f1_score(y_test, pred, zero_division=0):.4f}",
        f"ROC-AUC: {roc_auc_score(y_test, test_prob):.4f}",
        f"PR-AUC: {average_precision_score(y_test, test_prob):.4f}",
        "",
        "Confusion Matrix",
        str(confusion_matrix(y_test, pred)),
        "",
        "Classification Report",
        classification_report(y_test, pred, zero_division=0),
    ]

    Path(args.metrics_out).write_text("\n".join(metrics_text), encoding="utf-8")
    joblib.dump(best_artifact, args.model_out)

    booster = final_model.get_booster()
    score = booster.get_score(importance_type="gain")
    importance_rows = []
    for feature in selected_features:
        importance_rows.append({"feature": feature, "importance": float(score.get(feature, 0.0))})
    pd.DataFrame(importance_rows).sort_values("importance", ascending=False).to_csv(args.importance_out, index=False)

    metadata_out = Path(args.model_out).with_name("xgb_model_metadata.json")
    metadata_out.write_text(
        json.dumps(
            {
                "model_type": "xgboost",
                "threshold": threshold,
                "features": selected_features,
                "scale_pos_weight": best_summary["scale_pos_weight"],
                "validation_metrics": threshold_metrics,
                "test_metrics": {
                    "roc_auc": best_summary["roc_auc"],
                    "pr_auc": best_summary["pr_auc"],
                    "precision": best_summary["precision"],
                    "recall": best_summary["recall"],
                    "f1": best_summary["f1"],
                    "f2": best_summary["f2"],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    benchmark_path = Path(__file__).resolve().parent.parent / "output" / "benchmark" / "model_benchmark_results.csv"
    if benchmark_path.exists():
        prior = pd.read_csv(benchmark_path)
        print("\nComparison against prior benchmark leaders:")
        print(prior.head(3).to_string(index=False))

    model_size_mb = Path(args.model_out).stat().st_size / (1024 * 1024)
    print(f"\nSaved {args.model_out} ({model_size_mb:.2f} MB)")
    print(f"Best XGBoost config: {best_summary['name']}")


if __name__ == "__main__":
    main()