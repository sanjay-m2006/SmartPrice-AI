#!/usr/bin/env python3
"""
SmartPrice AI — Evaluation report generator
================================================================
Reads ml/models/metrics.json (produced by train.py) and renders:
  * model comparison chart (accuracy / macro P / R / F1)
  * confusion matrix heatmap of the selected model
  * per-class F1 chart of the selected model
All values come from the real evaluation — nothing is hardcoded.
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm

for fp in ("/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "models")
EDA_DIR = os.path.join(HERE, "eda_output")

PRETTY = {
    "logistic_regression": "Logistic Regression",
    "knn": "KNN",
    "svm": "SVM",
    "random_forest": "Random Forest",
    "decision_tree": "Decision Tree",
}


def main():
    os.makedirs(EDA_DIR, exist_ok=True)
    with open(os.path.join(MODELS_DIR, "metrics.json"), encoding="utf-8") as f:
        data = json.load(f)
    results = data["results"]
    selected = data["selected_model"]

    names = list(results.keys())
    pretty = [PRETTY.get(n, n) for n in names]
    metrics = [("accuracy", "Accuracy"), ("precision_macro", "Precision (macro)"),
               ("recall_macro", "Recall (macro)"), ("f1_macro", "F1 (macro)")]

    # ---- 1. model comparison ----
    x = np.arange(len(names))
    w = 0.2
    fig, ax = plt.subplots(figsize=(11, 5.5), constrained_layout=True)
    cmap = ["#7c3aed", "#3b82f6", "#06b6d4", "#f59e0b"]
    for i, (key, label) in enumerate(metrics):
        vals = [results[n][key] for n in names]
        bars = ax.bar(x + (i - 1.5) * w, vals, w, label=label, color=cmap[i], zorder=3)
        ax.bar_label(bars, fmt="%.2f", fontsize=8, padding=1)
    ax.set_xticks(x, pretty, fontsize=10)
    ax.set_ylim(0, 1.05)
    ax.set_title("Model comparison on the held-out group split (real evaluation values)")
    ax.grid(axis="y", alpha=0.25, zorder=0)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    fig.savefig(os.path.join(EDA_DIR, "model_comparison.png"), dpi=150)
    plt.close(fig)

    # ---- 2. confusion matrix of the selected model ----
    cm = np.array(results[selected]["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(6.8, 5.6), constrained_layout=True)
    im = ax.imshow(cm, cmap="Purples")
    classes = ["C0", "C1", "C2", "C3", "C4", "C5"]
    ax.set_xticks(range(6), classes)
    ax.set_yticks(range(6), classes)
    for i in range(6):
        for j in range(6):
            color = "white" if cm[i, j] > cm.max() / 2 else "#1e1b4b"
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color=color, fontsize=11)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("True class")
    ax.set_title(f"Confusion matrix — {PRETTY.get(selected, selected)} (test set)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(os.path.join(EDA_DIR, "confusion_matrix.png"), dpi=150)
    plt.close(fig)

    # ---- 3. per-class F1 of the selected model ----
    report = results[selected]["classification_report"]
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    per_class = [(k, v["f1-score"], v["support"]) for k, v in report.items()
                 if k in [str(i) for i in range(6)]]
    labels = [f"Class {k}\n(n={int(s)})" for k, _, s in per_class]
    f1s = [f for _, f, _ in per_class]
    bars = ax.bar(labels, f1s, color=["#8b5cf6", "#6366f1", "#3b82f6", "#0ea5e9", "#06b6d4", "#f59e0b"])
    ax.bar_label(bars, fmt="%.2f", fontsize=9)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("F1 score")
    ax.set_title(f"Per-class F1 — {PRETTY.get(selected, selected)}")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "per_class_f1.png"), dpi=150)
    plt.close(fig)

    # ---- 4. train/predict latency comparison ----
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    tt = [results[n]["train_time_seconds"] for n in names]
    pl = [results[n]["predict_latency_ms_total"] / max(1, sum(
        1 for _ in results[n].get("classification_report", {}).items())) for n in names]
    bars = ax.bar(pretty, tt, color="#7c3aed")
    ax.bar_label(bars, fmt="%.1f s", fontsize=9)
    ax.set_ylabel("Training time (seconds)")
    ax.set_title("Training time per model (tuning included)")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "train_time.png"), dpi=150)
    plt.close(fig)

    print("Charts saved to", EDA_DIR)


if __name__ == "__main__":
    main()
