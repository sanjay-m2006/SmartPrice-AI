"""ML prediction endpoints: predict (optionally save), history, explanations."""
from flask import Blueprint, jsonify, request

from services.prediction_service import get_prediction_service

bp = Blueprint("predict", __name__)


@bp.post("/predict")
def predict():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON body with specification fields required"}), 400
    save = bool(payload.pop("save", False))
    svc = get_prediction_service()
    result = svc.predict(payload, save=save)
    if not result.get("ok"):
        return jsonify({"error": "validation failed", "details": result["errors"]}), 422
    return jsonify(result), (200 if not save else 201)


@bp.get("/predictions")
def history():
    limit = min(100, request.args.get("limit", default=50, type=int))
    return jsonify({"items": get_prediction_service().history(limit)})


@bp.get("/ml/explain/<int:prediction_id>")
def explain(prediction_id: int):
    result = get_prediction_service().explain_saved(prediction_id)
    if not result:
        return jsonify({"error": "prediction not found"}), 404
    return jsonify(result)
