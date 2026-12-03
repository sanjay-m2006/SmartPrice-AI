"""Smartphone comparison endpoint (2-3 real variants, side by side)."""
from flask import Blueprint, jsonify, request

from services import compare_service

bp = Blueprint("compare", __name__)


@bp.post("/compare")
def compare():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON body required"}), 400
    variant_ids = payload.get("variant_ids") or []
    if not isinstance(variant_ids, list) or not (2 <= len(variant_ids) <= 3):
        return jsonify({"error": "provide 2 or 3 variant_ids"}), 422
    try:
        ids = [int(v) for v in variant_ids]
    except (TypeError, ValueError):
        return jsonify({"error": "variant_ids must be integers"}), 422
    return jsonify(compare_service.compare(ids))
