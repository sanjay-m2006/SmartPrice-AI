#!/usr/bin/env python3
"""
SmartPrice AI — Flask application
================================================================
REST API for the SmartPrice AI platform. Run:

    cd backend && python3 app.py            # http://localhost:5000

Key design points:
  * All external API access happens here (never in the frontend).
  * API keys come from backend/.env (see .env.example) — never in code.
  * Parameterised SQL everywhere.
  * CORS restricted to the configured frontend origins.
  * APScheduler background jobs for price checks / catalogue refresh.
"""
from __future__ import annotations

import os
import sys

from flask import Flask, jsonify
from flask_cors import CORS

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg  # noqa: E402
from database import db  # noqa: E402


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": cfg.CORS_ORIGINS}})

    # ---- blueprints ------------------------------------------------------
    from routes.dashboard_routes import bp as dashboard_bp
    from routes.phones import bp as phones_bp
    from routes.predict import bp as predict_bp
    from routes.recommend import bp as recommend_bp
    from routes.compare import bp as compare_bp
    from routes.prices import bp as prices_bp
    from routes.ml import bp as ml_bp
    from routes.sync import bp as sync_bp
    from routes.assistant import bp as assistant_bp

    for bp in (dashboard_bp, phones_bp, predict_bp, recommend_bp, compare_bp,
               prices_bp, ml_bp, sync_bp, assistant_bp):
        app.register_blueprint(bp, url_prefix="/api")

    # ---- error handlers --------------------------------------------------
    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "resource not found"}), 404

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": str(e.description or "bad request")}), 400

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "internal server error"}), 500

    # ---- scheduler -------------------------------------------------------
    started = None
    if os.environ.get("START_SCHEDULER", "1").lower() not in ("0", "false"):
        try:
            from services.sync_service import start_scheduler
            started = start_scheduler()
        except Exception as exc:  # noqa: BLE001
            app.logger.warning("scheduler not started: %s", exc)
    app.config["scheduler_started"] = bool(started)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")
