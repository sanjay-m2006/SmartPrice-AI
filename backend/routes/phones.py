"""Smartphone catalogue endpoints: list / search / details / variants."""
from flask import Blueprint, jsonify, request

from services import smartphone_service

bp = Blueprint("phones", __name__)


@bp.get("/phones")
def list_phones():
    filters = {k: request.args.get(k) for k in (
        "q", "brand", "min_price", "max_price", "min_ram", "min_storage",
        "min_battery", "display_type", "network_type", "min_refresh",
        "sort", "page", "per_page") if request.args.get(k)}
    return jsonify(smartphone_service.list_phones(filters))


@bp.get("/phones/latest")
def latest():
    limit = min(20, request.args.get("limit", default=8, type=int))
    return jsonify({"items": smartphone_service.latest_phones(limit)})


@bp.get("/phones/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "query parameter 'q' is required"}), 400
    return jsonify({"query": q, "items": smartphone_service.search_phones(q)})


@bp.get("/phones/<int:phone_id>")
def details(phone_id: int):
    phone = smartphone_service.phone_details(phone_id)
    if not phone:
        return jsonify({"error": "phone not found"}), 404
    return jsonify(phone)


@bp.get("/phones/<int:phone_id>/variants")
def variants(phone_id: int):
    if not smartphone_service.phone_details(phone_id):
        return jsonify({"error": "phone not found"}), 404
    return jsonify({"phone_id": phone_id,
                    "items": smartphone_service.phone_variants(phone_id)})


@bp.get("/brands")
def brands():
    return jsonify({"items": smartphone_service.brands()})
