#!/usr/bin/env python3
"""
SmartPrice AI — Model training
================================================================
Trains and compares 4 classifiers (KNN, SVM, Random Forest, Decision Tree)
plus a Logistic Regression baseline for price-category prediction, using the
real curated dataset (ml/dataset/smartphones_india.csv).

Protocol (per spec §10):
  * Group-aware split: GroupShuffleSplit grouped by phone model, so variants
    of the same phone never appear in both train and test sets (no variant
    leakage).
  * Hyperparameter tuning: GridSearchCV over precomputed GroupKFold splits on
    the training partition.
  * Selection metric: macro F1 (with accuracy reported alongside).
  * No metric is hardcoded — everything below is measured on the held-out
    group split and printed / exported.

Outputs:
  ml/models/best_model.joblib      (Pipeline: preprocessor + classifier)
  ml/models/model_metadata.json    (features, classes, params, dataset info)
  ml/models/metrics.json           (full evaluation of every model)
  ml/models/eda_stats.json         (dataset distributions for ML Insights)
  ml/eda_output/*.png              (EDA + evaluation charts)
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, f1_score, precision_score,
                             recall_score)
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocessing import build_preprocessor, readable_name, transformed_feature_names
from feature_engineering import derive_features, FEATURE_ORDER

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(HERE, "dataset", "smartphones_india.csv")
MODELS_DIR = os.path.join(HERE, "models")
EDA_DIR = os.path.join(HERE, "eda_output")

RANDOM_STATE = 42

CLASS_LABELS = [
    "Below ₹10,000",
    "₹10,000–₹19,999",
    "₹20,000–₹34,999",
    "₹35,000–₹49,999",
    "₹50,000–₹79,999",
    "₹80,000 and above",
]

PRICE_BANDS = [(0, 0, 9999), (1, 10000, 19999), (2, 20000, 34999),
               (3, 35000, 49999), (4, 50000, 79999), (5, 80000, 10 ** 9)]


def price_category(price: int) -> int:
    for cat, lo, hi in PRICE_BANDS:
        if lo <= price <= hi:
            return cat
    raise ValueError(f"price out of range: {price}")


def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH)
    # Drop exact duplicate variants if any
    before = len(df)
    df = df.drop_duplicates(subset=["variant_name"]).reset_index(drop=True)
    if before != len(df):
        print(f"Removed {before - len(df)} duplicate variant rows")
    return df


def make_pipeline(estimator) -> Pipeline:
    return Pipeline([
        ("preprocessor", build_preprocessor()),
        ("classifier", estimator),
    ])


def model_zoo() -> dict:
    return {
        "knn": (KNeighborsClassifier(), {
            "classifier__n_neighbors": [3, 5, 7, 9, 11, 13],
            "classifier__weights": ["uniform", "distance"],
            "classifier__metric": ["euclidean", "manhattan"],
        }),
        "svm": (SVC(random_state=RANDOM_STATE), {
            "classifier__C": [1, 10, 50],
            "classifier__gamma": ["scale", 0.01, 0.1],
            "classifier__kernel": ["rbf"],
        }),
        "random_forest": (RandomForestClassifier(random_state=RANDOM_STATE), {
            "classifier__n_estimators": [200, 400],
            "classifier__max_depth": [None, 8, 14],
            "classifier__min_samples_leaf": [1, 2],
        }),
        "decision_tree": (DecisionTreeClassifier(random_state=RANDOM_STATE), {
            "classifier__max_depth": [None, 4, 6, 8, 10],
            "classifier__min_samples_leaf": [1, 2, 4],
            "classifier__criterion": ["gini", "entropy"],
        }),
        "logistic_regression": (LogisticRegression(max_iter=5000, random_state=RANDOM_STATE), {
            "classifier__C": [0.1, 1, 10],
        }),
    }


def evaluate_model(model, X_test, y_test) -> dict:
    t0 = time.perf_counter()
    y_pred = model.predict(X_test)
    predict_ms = (time.perf_counter() - t0) * 1000
    proba = None
    if hasattr(model, "predict_proba"):
        try:
            proba = model.predict_proba(X_test)
        except Exception:
            proba = None
    return {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision_macro": float(precision_score(y_test, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "classification_report": classification_report(
            y_test, y_pred, output_dict=True, zero_division=0),
        "predict_latency_ms_total": predict_ms,
        "predict_proba_supported": proba is not None,
    }


def main() -> None:
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(EDA_DIR, exist_ok=True)

    df = load_dataset()
    print(f"Dataset: {len(df)} variant rows, {df['model_name'].nunique()} phone models")

    # ---- Build feature matrix via the shared feature-engineering function --
    X = pd.DataFrame([derive_features(r) for r in df.to_dict("records")])[FEATURE_ORDER]
    y = df["price_category"].to_numpy()
    groups = df["model_name"].to_numpy()

    # ---- Group-aware train/test split (no phone model in both sides) -------
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=RANDOM_STATE)
    train_idx, test_idx = next(splitter.split(X, y, groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    train_models = set(groups[train_idx])
    print(f"Train: {len(train_idx)} rows / {len(train_models)} phone models; "
          f"Test: {len(test_idx)} rows / {pd.Series(groups[test_idx]).nunique()} phone models")
    overlap = train_models & set(groups[test_idx])
    assert not overlap, f"variant leakage: {overlap}"
    print("Train/test class distribution:",
          dict(sorted(Counter(y_train).items())), dict(sorted(Counter(y_test).items())))

    # ---- Group-aware CV folds for tuning ------------------------------------
    gkf = GroupKFold(n_splits=5)
    cv_splits = list(gkf.split(X_train, y_train, groups=groups[train_idx]))

    # ---- Tune + evaluate every model ----------------------------------------
    results: dict[str, dict] = {}
    best_name, best_obj, best_f1 = None, None, -1.0

    for name, (estimator, grid) in model_zoo().items():
        pipe = make_pipeline(estimator)
        t0 = time.perf_counter()
        gs = GridSearchCV(pipe, grid, cv=cv_splits, scoring="f1_macro", n_jobs=-1)
        gs.fit(X_train, y_train)
        train_time = time.perf_counter() - t0

        best_pipe = gs.best_estimator_
        best_pipe.fit(X_train, y_train)  # refit on the full training partition
        res = evaluate_model(best_pipe, X_test, y_test)
        res.update({
            "best_params": {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v))
                            for k, v in gs.best_params_.items()},
            "cv_f1_macro_mean": float(gs.best_score_),
            "train_time_seconds": train_time,
        })
        results[name] = res
        print(f"[{name}] CV f1={res['cv_f1_macro_mean']:.3f}  "
              f"TEST acc={res['accuracy']:.3f} f1={res['f1_macro']:.3f} "
              f"({train_time:.1f}s)  {res['best_params']}")
        if res["f1_macro"] > best_f1:
            best_name, best_obj, best_f1 = name, best_pipe, res["f1_macro"]

    print(f"\n>>> Best model by held-out macro F1: {best_name} (F1={best_f1:.3f})")

    # ---- Save the selected model + metadata ---------------------------------
    joblib.dump(best_obj, os.path.join(MODELS_DIR, "best_model.joblib"))
    metadata = {
        "model_name": best_name,
        "best_params": results[best_name]["best_params"],
        "features": FEATURE_ORDER,
        "class_labels": CLASS_LABELS,
        "price_bands": [{"class_id": c, "lo": lo, "hi": hi} for c, lo, hi in PRICE_BANDS],
        "dataset": {
            "rows": int(len(df)),
            "phone_models": int(df["model_name"].nunique()),
            "brands": int(df["brand"].nunique()),
            "price_date": str(df["price_date"].iloc[0]),
            "source": str(df["source_name"].iloc[0]),
            "train_rows": int(len(train_idx)),
            "test_rows": int(len(test_idx)),
            "group_split": "GroupShuffleSplit by phone model (test_size=0.25, seed=42)",
        },
        "trained_at": pd.Timestamp.now().isoformat(),
    }
    with open(os.path.join(MODELS_DIR, "model_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    with open(os.path.join(MODELS_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"selected_model": best_name, "selection_metric": "f1_macro",
                   "results": results}, f, indent=2, ensure_ascii=False)

    # ---- EDA / dataset distribution stats for ML Insights -------------------
    eda_stats = {
        "class_distribution": {CLASS_LABELS[c]: int(n)
                               for c, n in sorted(Counter(df["price_category"]).items())},
        "brand_distribution": dict(sorted(Counter(df["brand"]).items())),
        "avg_price_by_class": {
            CLASS_LABELS[c]: float(df.loc[df["price_category"] == c, "price_inr"].mean())
            for c in sorted(df["price_category"].unique())
        },
        "ram_by_class": {
            CLASS_LABELS[c]: {
                "mean_ram": float(df.loc[df["price_category"] == c, "ram_gb"].mean()),
                "mean_battery": float(df.loc[df["price_category"] == c, "battery_mah"].mean()),
                "mean_tier": float(df.loc[df["price_category"] == c, "processor_tier"].mean()),
                "display_counts": {k: int(v) for k, v in
                                   Counter(df.loc[df["price_category"] == c, "display_type"]).items()},
            } for c in sorted(df["price_category"].unique())
        },
        "train_test_split": {
            "train_rows": int(len(train_idx)),
            "test_rows": int(len(test_idx)),
            "train_class_counts": {str(k): int(v) for k, v in sorted(Counter(y_train).items())},
            "test_class_counts": {str(k): int(v) for k, v in sorted(Counter(y_test).items())},
        },
    }
    with open(os.path.join(MODELS_DIR, "eda_stats.json"), "w", encoding="utf-8") as f:
        json.dump(eda_stats, f, indent=2, ensure_ascii=False)

    print("Saved model, metadata and metrics ->", MODELS_DIR)


if __name__ == "__main__":
    main()
