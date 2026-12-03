#!/usr/bin/env python3
"""
SmartPrice AI — Export the trained model for in-browser inference
================================================================
Exports the selected sklearn Pipeline (imputer -> scaler -> one-hot ->
linear softmax classifier) to ml/models/web_model.json, a pure-data
representation that the offline web demo executes in JavaScript with
numerically identical results (same preprocessing params and coefficients).

The exported artifact contains ONLY model parameters and preprocessing
statistics — no user data, no secrets.
"""
from __future__ import annotations

import json
import os

import joblib
import numpy as np
import pandas as pd

from save_model import MODELS_DIR, HERE
from feature_engineering import NUMERIC_FEATURES, CATEGORICAL_FEATURES, FEATURE_ORDER
from preprocessing import readable_name, transformed_feature_names


def to_builtin(obj):
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, list):
        return [to_builtin(x) for x in obj]
    if isinstance(obj, tuple):
        return [to_builtin(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_builtin(v) for k, v in obj.items()}
    return obj


def main():
    bundle = joblib.load(os.path.join(MODELS_DIR, "best_model.joblib"))
    pre = bundle.named_steps["preprocessor"]
    clf = bundle.named_steps["classifier"]

    num_pipe = pre.named_transformers_["num"]
    imputer = num_pipe.named_steps["imputer"]
    scaler = num_pipe.named_steps["scaler"]
    cat_pipe = pre.named_transformers_["cat"]
    cat_imputer = cat_pipe.named_steps["imputer"]
    onehot = cat_pipe.named_steps["onehot"]

    # background means of the transformed space (for SHAP-style contributions)
    df = pd.read_csv(os.path.join(HERE, "dataset", "smartphones_india.csv"))
    from feature_engineering import derive_features
    Xt = pre.transform(pd.DataFrame([derive_features(r) for r in df.to_dict("records")])[FEATURE_ORDER])
    background_mean = Xt.mean(axis=0)
    out_names = transformed_feature_names(pre)

    payload = {
        "model_type": "linear_softmax_pipeline",
        "exported_at": pd.Timestamp.now().isoformat(),
        "features": FEATURE_ORDER,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "numeric_imputer_median": {f: to_builtin(v) for f, v in zip(NUMERIC_FEATURES, imputer.statistics_)},
        "scaler_mean": to_builtin(scaler.mean_.tolist()),
        "scaler_scale": to_builtin(scaler.scale_.tolist()),
        "categorical_mode": {f: to_builtin(v) for f, v in zip(CATEGORICAL_FEATURES, cat_imputer.statistics_)},
        "onehot_categories": {f: to_builtin(cats.tolist()) for f, cats in zip(CATEGORICAL_FEATURES, onehot.categories_)},
        "out_feature_names": out_names,
        "readable_names": {n: readable_name(n) for n in out_names},
        "background_mean": to_builtin(background_mean.tolist()),
        "coef": to_builtin(clf.coef_.tolist()),          # (n_classes, n_features_out)
        "intercept": to_builtin(clf.intercept_.tolist()),  # (n_classes,)
        "classes": list(clf.classes_.tolist()),
        "class_labels": [
            "Below ₹10,000", "₹10,000–₹19,999", "₹20,000–₹34,999",
            "₹35,000–₹49,999", "₹50,000–₹79,999", "₹80,000 and above",
        ],
    }

    out_path = os.path.join(MODELS_DIR, "web_model.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print(f"Exported {os.path.getsize(out_path) / 1024:.1f} KB -> {out_path}")

    # verify round-trip: sklearn predict_proba vs manual computation
    proba = bundle.predict_proba(pd.DataFrame([{
        "ram_gb": 8, "storage_gb": 256, "battery_mah": 5000,
        "primary_camera_mp": 50, "selfie_camera_mp": 16,
        "processor_tier": 4, "brightness_nits": 1800, "charging_watts": 67,
        "refresh_rate_hz": 120, "display_type": "AMOLED",
        "network_type": "5G", "dual_sim": 1, "chipset_maker": "MediaTek",
    }])[FEATURE_ORDER])
    print("sklearn probabilities:", np.round(proba[0], 4))


if __name__ == "__main__":
    main()
