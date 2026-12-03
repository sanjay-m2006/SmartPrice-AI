"""Synchronisation status + manual trigger endpoints."""
from flask import Blueprint, jsonify

from services import sync_service

bp = Blueprint("sync", __name__)


@bp.get("/sync/status")
def status():
    return jsonify(sync_service.status())


@bp.post("/sync/run")
def run_now():
    body = {}
    from flask import request
    if request.is_json:
        body = request.get_json(silent=True) or {}
    job = body.get("job", "price_check")
    if job == "price_check":
        return jsonify(sync_service.check_prices())
    if job == "catalogue_refresh":
        return jsonify(sync_service.refresh_catalogue())
    if job == "spec_verification":
        return jsonify(sync_service.verify_specifications())
    return jsonify({"error": "job must be price_check | catalogue_refresh | "
                             "spec_verification"}), 400
