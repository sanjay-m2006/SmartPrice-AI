"""Health + dashboard statistics endpoints (all values from the database)."""
from flask import Blueprint, jsonify

from services import smartphone_service
from database import engine_description

bp = Blueprint("dashboard", __name__)


@bp.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "SmartPrice AI API",
        "database": engine_description(),
        "scheduler": None,
    })


@bp.get("/dashboard")
def dashboard():
    stats = smartphone_service.dashboard_stats()
    return jsonify({
        "stats": stats,
        "latest_phones": smartphone_service.latest_phones(8),
        "brands": smartphone_service.brands(),
        "price_band_labels": [
            "Below ₹10,000", "₹10,000–₹19,999", "₹20,000–₹34,999",
            "₹35,000–₹49,999", "₹50,000–₹79,999", "₹80,000 and above"],
    })
