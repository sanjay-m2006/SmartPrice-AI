"""Smart recommendation endpoints (real catalogue + verified prices)."""
from flask import Blueprint, jsonify, request

from services import recommendation_service

bp = Blueprint("recommend", __name__)

_ALLOWED = ("min_budget", "max_budget", "min_ram", "min_storage", "min_battery",
            "preferred_processor_tier", "display_type", "min_primary_camera_mp",
            "min_charging_watts", "prefer_5g", "min_refresh_rate")


@bp.post("/recommend")
def recommend():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON body with preference fields required"}), 400
    prefs = {k: payload[k] for k in _ALLOWED if payload.get(k) is not None}
    if not prefs:
        return jsonify({"error": "at least one preference is required "
                                 "(min_budget / max_budget recommended)"}), 422
    return jsonify(recommendation_service.recommend(prefs))


@bp.get("/recommend/categories")
def categories():
    return jsonify(recommendation_service.category_best())
