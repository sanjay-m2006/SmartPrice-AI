#!/usr/bin/env python3
"""
SmartPrice AI — Prediction service
================================================================
Loads the trained pipeline (ml/models/best_model.joblib) once, validates and
transforms user inputs with the SAME feature engineering used at training
time, and returns predicted class + probabilities + SHAP contribution data.

The model artifact is the ONLY source of predictions; nothing here is
hardcoded. Saved predictions go to the prediction_history table.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.feature_engineering import derive_features, validate_input, FEATURE_ORDER  # noqa: E402
from ml.preprocessing import readable_name, transformed_feature_names  # noqa: E402

import config as cfg  # noqa: E402
from database import db  # noqa: E402


class PredictionService:
    def __init__(self):
        self.pipeline = None
        self.metadata = None
        self.explainer = None
        self.background = None
        self.out_names = None
        self._load()

    def _load(self) -> None:
        import joblib
        if not os.path.exists(cfg.MODEL_PATH):
            raise FileNotFoundError(
                f"Trained model not found at {cfg.MODEL_PATH}. Run ml/train.py first.")
        self.pipeline = joblib.load(cfg.MODEL_PATH)
        with open(cfg.METADATA_PATH, encoding="utf-8") as f:
            self.metadata = json.load(f)
        self.class_labels = self.metadata["class_labels"]
        pre = self.pipeline.named_steps["preprocessor"]
        clf = self.pipeline.named_steps["classifier"]
        self.out_names = transformed_feature_names(pre)

        # Background for SHAP: the training data's transformed mean
        import shap
        raw = pd.read_csv(cfg.DATASET_CSV)
        X = pd.DataFrame([derive_features(r) for r in raw.to_dict("records")])[FEATURE_ORDER]
        Xt = pre.transform(X)
        self.background = Xt.mean(axis=0)
        self.explainer = shap.LinearExplainer(clf, Xt)
        self.clf = clf
        self.pre = pre

    # ------------------------------------------------------------------ #
    def predict(self, user_input: dict, save: bool = False) -> dict:
        """Validate -> preprocess -> predict -> explain. Never invents values."""
        errors = validate_input(user_input)
        if errors:
            return {"ok": False, "errors": errors}

        features = derive_features(user_input)
        row = pd.DataFrame([features])[FEATURE_ORDER]

        proba = self.pipeline.predict_proba(row)[0]
        classes = list(self.pipeline.classes_)
        predicted_idx = int(classes[int(np.argmax(proba))])
        distribution = {self.class_labels[c]: round(float(proba[i]), 4)
                        for i, c in enumerate(classes)}

        contributions = self._shap_contributions(row, predicted_idx)
        result = {
            "ok": True,
            "predicted_class": predicted_idx,
            "predicted_category": self.class_labels[predicted_idx],
            "price_range": self._band(predicted_idx),
            "model_name": self.metadata["model_name"],
            "model_params": self.metadata.get("best_params", {}),
            "probabilities": distribution,
            "top_contributors": contributions,
            "explanation_text": self._explain_text(predicted_idx, contributions),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "disclaimer": ("Prediction is a machine-learning estimate of a PRICE "
                           "CATEGORY, not an actual selling price. Live prices come "
                           "from retailer listings."),
        }

        if save:
            result["prediction_id"] = self._save(user_input, result)
        return result

    def _band(self, class_id: int) -> dict:
        band = cfg.PRICE_BANDS[class_id]
        return {"lo": band["lo"], "hi": band["hi"]}

    def _shap_contributions(self, row: pd.DataFrame, top_n: int = 6) -> list[dict]:
        """Aggregate per-class SHAP values back to human-readable features."""
        Xt = self.pre.transform(row)
        raw = self.explainer.shap_values(Xt)
        if isinstance(raw, list):
            sv = [np.asarray(s)[0] for s in raw]
        else:
            arr = np.asarray(raw)
            sv = [arr[0][:, c] for c in range(arr.shape[-1])] if arr.ndim == 3 \
                else [np.asarray(arr)[0]] * len(self.class_labels)

    def _shap_contributions(self, row: pd.DataFrame, predicted_idx: int,
                            top_n: int = 6) -> list[dict]:
        """Aggregate per-class SHAP values back to human-readable features."""
        Xt = self.pre.transform(row)
        raw = self.explainer.shap_values(Xt)
        if isinstance(raw, list):
            sv = [np.asarray(s)[0] for s in raw]
        else:
            arr = np.asarray(raw)
            sv = [arr[0][:, c] for c in range(arr.shape[-1])] if arr.ndim == 3 \
                else [np.asarray(arr)[0]] * len(self.class_labels)

        # signed contribution toward the predicted class, aggregated per label
        agg: dict[str, float] = {}
        for j, col in enumerate(self.out_names):
            label = readable_name(col)
            agg[label] = agg.get(label, 0.0) + float(sv[predicted_idx][j])

        ranked = sorted(agg.items(), key=lambda kv: -abs(kv[1]))[:top_n]
        return [{"feature": k, "contribution": round(v, 4),
                 "direction": "toward" if v > 0 else "away"} for k, v in ranked]

    def _explain_text(self, predicted_idx: int, contributions: list[dict]) -> str:
        if not contributions:
            return "No significant specification contributions were identified."
        pos = [c["feature"] for c in contributions if c["contribution"] > 0][:3]
        neg = [c["feature"] for c in contributions if c["contribution"] < 0][:3]
        parts = []
        if pos:
            parts.append(f"{', '.join(pos)} pushed the prediction toward the "
                         f"'{self.class_labels[predicted_idx]}' category")
        if neg:
            parts.append(f"{', '.join(neg)} pulled it away from higher categories")
        return ("Based on SHAP values from the trained model, "
                + "; ".join(parts) + ".") if parts else \
               "Specifications had a balanced influence on the prediction."

    def _save(self, user_input: dict, result: dict) -> int:
        return db.execute(
            """INSERT INTO prediction_history
               (input_features, predicted_class, model_name,
                prediction_probability, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (json.dumps(user_input, ensure_ascii=False),
             result["predicted_class"],
             result["model_name"],
             json.dumps(result["probabilities"], ensure_ascii=False),
             datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")))

    # ------------------------------------------------------------------ #
    def explain_saved(self, prediction_id: int) -> dict | None:
        row = db.query_one(
            "SELECT * FROM prediction_history WHERE prediction_id = ?", (prediction_id,))
        if not row:
            return None
        stored = db.loads(row["input_features"], {})
        outcome = self.predict(stored, save=False)
        return {
            "prediction_id": prediction_id,
            "created_at": row["created_at"],
            "stored_predicted_class": row["predicted_class"],
            "model_name": row["model_name"],
            "input_features": stored,
            "recomputed": outcome,
        }

    def history(self, limit: int = 50) -> list[dict]:
        rows = db.query_all(
            "SELECT prediction_id, input_features, predicted_class, model_name, "
            "prediction_probability, created_at FROM prediction_history "
            "ORDER BY created_at DESC LIMIT ?", (limit,))
        for r in rows:
            r["input_features"] = db.loads(r["input_features"], {})
            r["prediction_probability"] = db.loads(r["prediction_probability"], {})
            r["predicted_category"] = self.class_labels[r["predicted_class"]] \
                if r["predicted_class"] < len(self.class_labels) else str(r["predicted_class"])
        return rows


_singleton: PredictionService | None = None


def get_prediction_service() -> PredictionService:
    global _singleton
    if _singleton is None:
        _singleton = PredictionService()
    return _singleton
