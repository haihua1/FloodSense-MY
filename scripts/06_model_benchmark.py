"""Benchmark classifiers on the JPS flood dataset (weather-only features)."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from lightgbm import LGBMClassifier

    HAS_LIGHTGBM = True
except Exception:
    HAS_LIGHTGBM = False

try:
    from xgboost import XGBClassifier

    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "output" / "final_train_dataset_jps_events.csv"
OUT_DIR = BASE_DIR / "output" / "benchmark"

WEATHER_FEATURES = [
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


@dataclass
class ModelResult:
    name: str
    train_seconds: float
    threshold: float
    val_precision: float
    val_recall: float
    val_f1: float
    val_f2: float
    test_roc_auc: float
    test_pr_auc: float
    test_precision: float
    test_recall: float
    test_f1: float
    test_f2: float


def derive_rain_12h(df: pd.DataFrame) -> pd.DataFrame:
    working = df.copy()
    if "rain_12h" not in working.columns and {"location_name", "precipitation"}.issubset(working.columns):
        by_loc = working.groupby("location_name", group_keys=False)
        working["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    return working


def load_data() -> tuple[pd.DataFrame, pd.Series, list[str]]:
    df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
    df = df.sort_values(["location_name", "timestamp"]).reset_index(drop=True)
    df = derive_rain_12h(df)
    features = [col for col in WEATHER_FEATURES if col in df.columns]
    df = df.dropna(subset=features + [TARGET]).reset_index(drop=True)
    return df[features], df[TARGET].astype(int), features


def time_split(X: pd.DataFrame, y: pd.Series) -> tuple:
    train_end = int(len(X) * 0.7)
    valid_end = int(len(X) * 0.8)
    return (
        X.iloc[:train_end],
        X.iloc[train_end:valid_end],
        X.iloc[valid_end:],
        y.iloc[:train_end],
        y.iloc[train_end:valid_end],
        y.iloc[valid_end:],
    )


def f2_score(y_true, y_pred) -> float:
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    if precision + recall == 0:
        return 0.0
    return float(5 * precision * recall / (4 * precision + recall))


def choose_threshold(y_true: pd.Series, probabilities: np.ndarray, precision_floor: float = 0.20) -> tuple[float, dict[str, float]]:
    _, _, thresholds = precision_recall_curve(y_true, probabilities)
    best_threshold = 0.5
    best_metrics = {"precision": 0.0, "recall": 0.0, "f1": 0.0, "f2": -1.0}

    for threshold in np.unique(np.concatenate(([0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5], thresholds))):
        pred = (probabilities >= float(threshold)).astype(int)
        precision = precision_score(y_true, pred, zero_division=0)
        recall = recall_score(y_true, pred, zero_division=0)
        f1 = f1_score(y_true, pred, zero_division=0)
        f2 = f2_score(y_true, pred)
        candidate = {"precision": float(precision), "recall": float(recall), "f1": float(f1), "f2": float(f2)}

        meets_floor = precision >= precision_floor
        best_meets_floor = best_metrics["precision"] >= precision_floor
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


def undersample_train(X_train: pd.DataFrame, y_train: pd.Series, ratio: float = 3.0) -> tuple[pd.DataFrame, pd.Series]:
    positives = y_train[y_train == 1]
    negatives = y_train[y_train == 0]
    negative_keep = min(len(negatives), int(len(positives) * ratio))
    negatives_sampled = negatives.sample(n=negative_keep, random_state=42)
    keep_index = positives.index.union(negatives_sampled.index)
    sampled = X_train.loc[keep_index].copy()
    sampled_y = y_train.loc[keep_index].copy()
    return sampled, sampled_y


def build_models(pos_weight: float, X_train: pd.DataFrame, y_train: pd.Series) -> list[tuple[str, object]]:
    X_under, y_under = undersample_train(X_train, y_train, ratio=4.0)

    models: list[tuple[str, object]] = [
        (
            "RF baseline (balanced, 400 trees)",
            RandomForestClassifier(
                n_estimators=400,
                random_state=42,
                class_weight="balanced",
                n_jobs=-1,
            ),
        ),
        (
            "RF undersampled 1:4 (300 trees)",
            RandomForestClassifier(
                n_estimators=300,
                max_depth=24,
                random_state=42,
                n_jobs=-1,
            ),
        ),
        (
            "RF class_weight 1:12 (400 trees)",
            RandomForestClassifier(
                n_estimators=400,
                max_depth=24,
                random_state=42,
                class_weight={0: 1, 1: 12},
                n_jobs=-1,
            ),
        ),
        (
            "RF class_weight 1:20 (400 trees)",
            RandomForestClassifier(
                n_estimators=400,
                max_depth=24,
                random_state=42,
                class_weight={0: 1, 1: 20},
                n_jobs=-1,
            ),
        ),
        (
            "ExtraTrees (balanced, 250 trees)",
            ExtraTreesClassifier(
                n_estimators=250,
                max_depth=20,
                random_state=42,
                class_weight="balanced",
                n_jobs=-1,
            ),
        ),
        (
            "HistGradientBoosting (balanced)",
            HistGradientBoostingClassifier(
                max_depth=10,
                learning_rate=0.06,
                max_iter=300,
                random_state=42,
                class_weight="balanced",
            ),
        ),
        (
            "LogisticRegression (balanced, saga)",
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            solver="saga",
                            max_iter=250,
                            class_weight="balanced",
                            random_state=42,
                        ),
                    ),
                ]
            ),
        ),
    ]

    if HAS_LIGHTGBM:
        models.append(
            (
                "LightGBM (scale_pos_weight)",
                LGBMClassifier(
                    n_estimators=400,
                    learning_rate=0.05,
                    num_leaves=63,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    scale_pos_weight=pos_weight,
                    random_state=42,
                    n_jobs=-1,
                    verbose=-1,
                ),
            )
        )

    if HAS_XGBOOST:
        models.append(
            (
                "XGBoost (scale_pos_weight)",
                XGBClassifier(
                    n_estimators=400,
                    learning_rate=0.05,
                    max_depth=8,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    scale_pos_weight=pos_weight,
                    eval_metric="logloss",
                    random_state=42,
                    n_jobs=-1,
                    verbosity=0,
                ),
            )
        )

    # Store undersampled data on the undersampled model entry via closure in evaluate loop.
    models[1] = ("RF undersampled 1:4 (300 trees)", (X_under, y_under, RandomForestClassifier(
        n_estimators=300,
        max_depth=24,
        random_state=42,
        n_jobs=-1,
    )))
    return models


def evaluate_model(
    name: str,
    model,
    X_train,
    y_train,
    X_valid,
    X_test,
    y_valid,
    y_test,
    precision_floor: float = 0.20,
) -> ModelResult:
    start = time.perf_counter()
    model.fit(X_train, y_train)
    train_seconds = time.perf_counter() - start

    valid_prob = model.predict_proba(X_valid)[:, 1]
    threshold, val_metrics = choose_threshold(y_valid, valid_prob, precision_floor=precision_floor)

    test_prob = model.predict_proba(X_test)[:, 1]
    test_pred = (test_prob >= threshold).astype(int)

    return ModelResult(
        name=name,
        train_seconds=round(train_seconds, 2),
        threshold=round(threshold, 4),
        val_precision=round(val_metrics["precision"], 4),
        val_recall=round(val_metrics["recall"], 4),
        val_f1=round(val_metrics["f1"], 4),
        val_f2=round(val_metrics["f2"], 4),
        test_roc_auc=round(roc_auc_score(y_test, test_prob), 4),
        test_pr_auc=round(average_precision_score(y_test, test_prob), 4),
        test_precision=round(precision_score(y_test, test_pred, zero_division=0), 4),
        test_recall=round(recall_score(y_test, test_pred, zero_division=0), 4),
        test_f1=round(f1_score(y_test, test_pred, zero_division=0), 4),
        test_f2=round(f2_score(y_test, test_pred), 4),
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    X, y, features = load_data()
    X_train, X_valid, X_test, y_train, y_valid, y_test = time_split(X, y)
    pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    print(f"Dataset: {DATA_PATH.name}")
    print(f"Rows: {len(X):,} | Features: {len(features)} | Positive rate: {y.mean():.4f}")
    print(f"Train/Valid/Test: {len(X_train):,} / {len(X_valid):,} / {len(X_test):,}")
    print(f"LightGBM available: {HAS_LIGHTGBM} | XGBoost available: {HAS_XGBOOST}")
    print("-" * 80)

    model_catalog = build_models(pos_weight, X_train, y_train)
    results: list[ModelResult] = []
    trained_models: dict[str, object] = {}

    for name, model_entry in model_catalog:
        print(f"Training: {name} ...", flush=True)
        try:
            if isinstance(model_entry, tuple) and len(model_entry) == 3:
                train_x, train_y, model = model_entry
            else:
                train_x, train_y, model = X_train, y_train, model_entry

            result = evaluate_model(name, model, train_x, train_y, X_valid, X_test, y_valid, y_test)
            results.append(result)
            trained_models[name] = model
            print(
                f"  done in {result.train_seconds}s | test F2={result.test_f2:.4f} "
                f"recall={result.test_recall:.4f} precision={result.test_precision:.4f} "
                f"ROC-AUC={result.test_roc_auc:.4f} PR-AUC={result.test_pr_auc:.4f}"
            )
        except Exception as exc:
            print(f"  FAILED: {exc}")

    # Re-evaluate the top ROC-AUC models with a lower precision floor to see recall gains.
    print("-" * 80)
    print("Threshold sensitivity on top models (precision floor = 0.10):")
    for candidate_name in ["RF baseline (balanced, 400 trees)", "RF class_weight 1:12 (400 trees)", "RF undersampled 1:4 (300 trees)"]:
        if candidate_name not in trained_models:
            continue
        model = trained_models[candidate_name]
        if candidate_name == "RF undersampled 1:4 (300 trees)":
            train_x, train_y = undersample_train(X_train, y_train, ratio=4.0)
            model = RandomForestClassifier(n_estimators=300, max_depth=24, random_state=42, n_jobs=-1)
            model.fit(train_x, train_y)
        result = evaluate_model(
            f"{candidate_name} [floor=0.10]",
            model,
            X_train,
            y_train,
            X_valid,
            X_test,
            y_valid,
            y_test,
            precision_floor=0.10,
        )
        if candidate_name == "RF undersampled 1:4 (300 trees)":
            train_x, train_y = undersample_train(X_train, y_train, ratio=4.0)
            result = evaluate_model(
                f"{candidate_name} [floor=0.10]",
                model,
                train_x,
                train_y,
                X_valid,
                X_test,
                y_valid,
                y_test,
                precision_floor=0.10,
            )
        print(
            f"  {result.name} | F2={result.test_f2:.4f} recall={result.test_recall:.4f} "
            f"precision={result.test_precision:.4f}"
        )
        results.append(result)

    ranked = sorted(results, key=lambda row: (row.test_f2, row.test_recall, row.test_pr_auc), reverse=True)
    summary_df = pd.DataFrame([asdict(row) for row in ranked])
    summary_path = OUT_DIR / "model_benchmark_results.csv"
    summary_df.to_csv(summary_path, index=False)

    best = ranked[0]
    best_model = trained_models.get(best.name.split(" [")[0], trained_models.get(best.name))
    if best.name.startswith("RF undersampled"):
        train_x, train_y = undersample_train(X_train, y_train, ratio=4.0)
        best_model = RandomForestClassifier(n_estimators=300, max_depth=24, random_state=42, n_jobs=-1)
        best_model.fit(pd.concat([train_x, X_valid]), pd.concat([train_y, y_valid]))
        valid_prob = best_model.predict_proba(X_valid)[:, 1]
        threshold, _ = choose_threshold(y_valid, valid_prob, precision_floor=0.10 if "[floor=0.10]" in best.name else 0.20)
    else:
        best_model.fit(pd.concat([X_train, X_valid]), pd.concat([y_train, y_valid]))
        valid_prob = best_model.predict_proba(X_valid)[:, 1]
        threshold, _ = choose_threshold(
            y_valid,
            valid_prob,
            precision_floor=0.10 if "[floor=0.10]" in best.name else 0.20,
        )

    model_path = OUT_DIR / "best_model.joblib"
    joblib.dump({"model": best_model, "features": features, "threshold": threshold}, model_path)
    model_size_mb = model_path.stat().st_size / (1024 * 1024)

    report = {
        "dataset": str(DATA_PATH),
        "features": features,
        "best_model": asdict(best),
        "best_model_size_mb": round(model_size_mb, 2),
        "ranking": [asdict(row) for row in ranked],
    }
    (OUT_DIR / "model_benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("-" * 80)
    print("RANKING (by test F2, then recall, then PR-AUC):")
    for idx, row in enumerate(ranked[:10], start=1):
        print(
            f"{idx}. {row.name} | F2={row.test_f2:.4f} recall={row.test_recall:.4f} "
            f"precision={row.test_precision:.4f} ROC-AUC={row.test_roc_auc:.4f} PR-AUC={row.test_pr_auc:.4f}"
        )
    print(f"\nBest model saved to {model_path} ({model_size_mb:.1f} MB)")
    print(f"Full results: {summary_path}")


if __name__ == "__main__":
    main()