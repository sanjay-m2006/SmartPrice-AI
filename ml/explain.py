#!/usr/bin/env python3
"""
SmartPrice AI — Explainable AI (SHAP)
================================================================
Generates SHAP explanations for the selected model:
  * global feature importance (mean |SHAP|, aggregated back to the original
    specification features, since one-hot encoding splits categoricals)
  * a SHAP summary plot (transformed feature space)
  * a waterfall-style contribution chart for one example prediction
  * shap_global.json — consumed by the Flask /api/ml/explain endpoints and
    the web demo so explanations shown in the UI come from the trained model.

The model selected on this dataset is a linear classifier (Logistic
Regression), for which shap.LinearExplainer is the exact and fast explainer;
feature contributions are computed against the training-data background mean.
"""
from __future__ import annotations

import json
import os
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm

for fp in ("/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feature_engineering import derive_features, FEATURE_ORDER, CATEGORICAL_FEATURES
from preprocessing import readable_name, transformed_feature_names

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "models")
EDA_DIR = os.path.join(HERE, "eda_output")


def load_training_matrix():
    df = pd.read_csv(os.path.join(HERE, "dataset", "smartphones_india.csv"))
    X = pd.DataFrame([derive_features(r) for r in df.to_dict("records")])[FEATURE_ORDER]
    return X


def aggregate_to_features(shap_matrix: np.ndarray, out_names: list[str]) -> dict[str, float]:
    """Sum |SHAP| values of one-hot columns back to the original spec feature."""
    agg: dict[str, float] = {}
    for j, col in enumerate(out_names):
        label = readable_name(col)
        agg[label] = agg.get(label, 0.0) + float(np.abs(shap_matrix[:, j]).mean())
    total = sum(agg.values()) or 1.0
    return dict(sorted(agg.items(), key=lambda kv: -kv[1]))


def main():
    os.makedirs(EDA_DIR, exist_ok=True)
    bundle = joblib.load(os.path.join(MODELS_DIR, "best_model.joblib"))
    with open(os.path.join(MODELS_DIR, "model_metadata.json"), encoding="utf-8") as f:
        meta = json.load(f)
    class_labels = meta["class_labels"]

    X = load_training_matrix()
    pre = bundle.named_steps["preprocessor"]
    clf = bundle.named_steps["classifier"]
    Xt = pre.transform(X)
    out_names = transformed_feature_names(pre)

    explainer = shap.LinearExplainer(clf, Xt)
    shap_values = explainer.shap_values(Xt)
    # Normalise to a list of per-class (rows, features) arrays. Depending on the
    # shap version, LinearExplainer.shap_values returns either a list or a 3D
    # (samples, features, classes) ndarray — feeding the 3D form to
    # shap.summary_plot produces an unreadable interaction-value grid.
    if isinstance(shap_values, list):
        per_class = [np.asarray(sv) for sv in shap_values]
    else:
        arr = np.asarray(shap_values)
        per_class = [arr[:, :, c] for c in range(arr.shape[-1])] if arr.ndim == 3 else [arr]

    # ---- global importance per class (aggregated to original features) ------
    global_importance = {}
    for c in range(len(class_labels)):
        sv = per_class[c]
        global_importance[str(c)] = {
            "label": class_labels[c],
            "features": aggregate_to_features(sv, out_names),
        }

    # mean over classes = overall global importance for charts
    mean_abs = np.mean([np.abs(sv) for sv in per_class], axis=0)
    overall = aggregate_to_features(mean_abs, out_names)

    with open(os.path.join(MODELS_DIR, "shap_global.json"), "w", encoding="utf-8") as f:
        json.dump({
            "explainer": "LinearExplainer (exact for the selected linear model)",
            "background": "training data mean",
            "overall": overall,
            "per_class": global_importance,
        }, f, indent=2, ensure_ascii=False)

    # ---- SHAP summary plot (transformed space) ------------------------------
    # For an ORDINAL target (price bands) the signed per-class values aggregate
    # cleanly: weight each class's contribution by its band index, so the
    # beeswarm shows the push toward more expensive bands (positive) or
    # cheaper bands (negative).
    class_idx = np.arange(len(per_class))
    sv_summary = np.sum(np.stack(per_class, axis=-1) * class_idx, axis=-1)  # (rows, features)
    plt.figure()
    shap.summary_plot(sv_summary, features=Xt,
                      feature_names=[readable_name(n) for n in out_names],
                      class_names=["SHAP (weighted across 6 bands)"],
                      show=False, max_display=12, plot_size=(9, 7))
    fig = plt.gcf()
    fig.suptitle("SHAP summary — contribution toward higher price bands", fontsize=13)
    fig.savefig(os.path.join(EDA_DIR, "shap_summary.png"), dpi=150, bbox_inches="tight")
    plt.close("all")

    # ---- contribution chart for one example (max-spec phone) ----------------
    example = derive_features({
        "ram_gb": 16, "storage_gb": 512, "battery_mah": 6000,
        "primary_camera_mp": 200, "selfie_camera_mp": 50,
        "processor_name": "Snapdragon 8 Elite", "processor_tier": 8,
        "display_type": "AMOLED", "network_type": "5G", "dual_sim": "Yes",
        "brightness_nits": 4500, "charging_watts": 120, "refresh_rate_hz": 144,
    })
    ex_vec = pre.transform(pd.DataFrame([example])[FEATURE_ORDER])
    raw_ex = explainer.shap_values(ex_vec)  # per-class contributions for the sample
    if isinstance(raw_ex, list):
        ex_sv = [np.asarray(sv)[0] for sv in raw_ex]
    else:
        arr = np.asarray(raw_ex)
        if arr.ndim == 3:  # (samples, features, classes)
            ex_sv = [arr[0][:, c] for c in range(arr.shape[-1])]
        else:
            ex_sv = [np.asarray(raw_ex)[0]] * len(class_labels)

    labels = [readable_name(n) for n in out_names]
    vals = ex_sv[0]  # contribution toward class 0 (lowest); opposite sign pushes upward
    order = np.argsort(np.abs(vals))[-10:]
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    colors = ["#dc2626" if v > 0 else "#2563eb" for v in vals[order]]
    ax.barh([labels[i] for i in order], vals[order], color=colors)
    ax.set_title("SHAP contribution for a sample max-spec prediction (class-0 logit)")
    ax.set_xlabel("SHAP value (impact on model output)")
    fig.savefig(os.path.join(EDA_DIR, "shap_waterfall.png"), dpi=150)
    plt.close(fig)

    print("Top global features (aggregated):")
    for k, v in list(overall.items())[:8]:
        print(f"  {k:28s} {v:.4f}")
    print("Saved shap_global.json + SHAP plots ->", EDA_DIR)


if __name__ == "__main__":
    main()
