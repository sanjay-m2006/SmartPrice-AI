"""Price tracking endpoints: current listings + historical prices."""
from flask import Blueprint, jsonify

from services import price_service

bp = Blueprint("prices", __name__)


@bp.get("/prices/<int:variant_id>")
def current(variant_id: int):
    data = price_service.variant_prices(variant_id)
    if not data:
        return jsonify({"error": "variant not found"}), 404
    return jsonify(data)


@bp.get("/prices/history/<int:variant_id>")
def history(variant_id: int):
    data = price_service.price_history(variant_id)
    if not data:
        return jsonify({"error": "variant not found"}), 404
    return jsonify(data)
