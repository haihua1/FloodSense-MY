"""Quick XGBoost hyperparameter sweep with early stopping."""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score
from xgboost import XGBClassifier

FEATURES = [
    "precipitation", "rain", "temperature_2m", "relative_humidity_2m", "pressure_msl",
    "cloud_cover", "wind_speed_10m", "soil_moisture_0_to_7cm", "rain_3h", "rain_6h", "rain_12h", "rain_24h",
]
TARGET = "target_binary_t_plus_1h"
DATA = "output/final_train_dataset_jps_events.csv"


def load():
    df = pd.read_csv(DATA, parse_dates=["timestamp"]).sort_values(["location_name", "timestamp"])
    if "rain_12h" not in df.columns:
        df["rain_12h"] = df.groupby("location_name", group_keys=False)["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    feats = [c for c in FEATURES if c in df.columns]
    df = df.dropna(subset=feats + [TARGET]).reset_index(drop=True)
    X, y = df[feats], df[TARGET].astype(int)
    t, v = int(len(X) * 0.7), int(len(X) * 0.8)
    return X.iloc[:t], X.iloc[t:v], X.iloc[v:], y.iloc[:t], y.iloc[t:v], y.iloc[v:], feats


def f2(y, p):
    pr = precision_score(y, p, zero_division=0)
    rc = recall_score(y, p, zero_division=0)
    return 0 if pr + rc == 0 else 5 * pr * rc / (4 * pr + rc)


def pick_threshold(y, prob, floor=0.15):
    _, _, thresholds = precision_recall_curve(y, prob)
    best_t, best = 0.5, {"f2": -1, "recall": 0, "precision": 0}
    for t in np.unique(np.concatenate(([0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7], thresholds))):
        pred = (prob >= t).astype(int)
        p = precision_score(y, pred, zero_division=0)
        r = recall_score(y, pred, zero_division=0)
        score = f2(y, pred)
        if p >= floor and (score > best["f2"] or (score == best["f2"] and r > best["recall"])):
            best_t, best = float(t), {"f2": score, "recall": r, "precision": p}
    return best_t, best


def main():
    X_train, X_valid, X_test, y_train, y_valid, y_test, _ = load()
    auto_w = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    configs = [
        {"max_depth": 6, "learning_rate": 0.08, "n_estimators": 800, "scale_pos_weight": auto_w},
        {"max_depth": 8, "learning_rate": 0.05, "n_estimators": 600, "scale_pos_weight": 20},
        {"max_depth": 10, "learning_rate": 0.04, "n_estimators": 800, "scale_pos_weight": 20},
        {"max_depth": 8, "learning_rate": 0.05, "n_estimators": 600, "scale_pos_weight": 30},
    ]

    rows = []
    for cfg in configs:
        t0 = time.time()
        model = XGBClassifier(
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=1,
            reg_lambda=1.0,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
            verbosity=0,
            early_stopping_rounds=30,
            **cfg,
        )
        model.fit(X_train, y_train, eval_set=[(X_valid, y_valid)], verbose=False)
        valid_prob = model.predict_proba(X_valid)[:, 1]
        thr, _ = pick_threshold(y_valid, valid_prob, floor=0.15)
        test_prob = model.predict_proba(X_test)[:, 1]
        pred = (test_prob >= thr).astype(int)
        row = {
            **cfg,
            "best_iteration": int(getattr(model, "best_iteration", cfg["n_estimators"])),
            "seconds": round(time.time() - t0, 1),
            "threshold": round(thr, 4),
            "roc_auc": round(roc_auc_score(y_test, test_prob), 4),
            "pr_auc": round(average_precision_score(y_test, test_prob), 4),
            "precision": round(precision_score(y_test, pred, zero_division=0), 4),
            "recall": round(recall_score(y_test, pred, zero_division=0), 4),
            "f1": round(f1_score(y_test, pred, zero_division=0), 4),
            "f2": round(f2(y_test, pred), 4),
        }
        rows.append(row)
        print(row, flush=True)

    best = max(rows, key=lambda r: (r["f2"], r["recall"], r["pr_auc"]))
    print("BEST:", best, flush=True)


if __name__ == "__main__":
    main()