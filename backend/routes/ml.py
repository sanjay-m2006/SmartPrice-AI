"""ML insights endpoints: real evaluation metrics and dataset statistics."""
from flask import Blueprint, jsonify

import config as cfg
import json
import os

bp = Blueprint("ml", __name__)


def _load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@bp.get("/ml/metrics")
def metrics():
    data = _load(cfg.METRICS_PATH)
    if not data:
        return jsonify({"error": "metrics not found — run ml/train.py"}), 404
    data["eda_stats"] = _load(cfg.EDA_STATS_PATH)
    data["recommendation_weights"] = cfg.RECOMMENDATION_WEIGHTS
    return jsonify(data)
