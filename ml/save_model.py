#!/usr/bin/env python3
"""
SmartPrice AI — Save/load model artifacts
================================================================
train.py writes ml/models/best_model.joblib (a full sklearn Pipeline:
preprocessor + classifier). This module provides the loading helpers used by
the Flask prediction service, plus a small CLI to dump a model summary.
"""
from __future__ import annotations

import json
import os

import joblib

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "models")


def load_bundle():
    """Return (pipeline, metadata, metrics, eda_stats) — all real artifacts."""
    pipeline = joblib.load(os.path.join(MODELS_DIR, "best_model.joblib"))
    with open(os.path.join(MODELS_DIR, "model_metadata.json"), encoding="utf-8") as f:
        metadata = json.load(f)
    metrics_path = os.path.join(MODELS_DIR, "metrics.json")
    metrics = None
    if os.path.exists(metrics_path):
        with open(metrics_path, encoding="utf-8") as f:
            metrics = json.load(f)
    eda_stats = None
    eda_path = os.path.join(MODELS_DIR, "eda_stats.json")
    if os.path.exists(eda_path):
        with open(eda_path, encoding="utf-8") as f:
            eda_stats = json.load(f)
    return pipeline, metadata, metrics, eda_stats


if __name__ == "__main__":
    pipeline, metadata, _, _ = load_bundle()
    print("Model:", metadata["model_name"])
    print("Params:", metadata["best_params"])
    print("Features:", metadata["features"])
    print("Trained at:", metadata["trained_at"])
