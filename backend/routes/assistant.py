"""AI mobile assistant — context-aware, rule-based, powered by project data.
Works fully offline; an external LLM can optionally be plugged in later."""
from flask import Blueprint, jsonify, request

from services import assistant_service

bp = Blueprint("assistant", __name__)


@bp.post("/assistant")
def ask():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    if not question:
        return jsonify({"error": "field 'question' is required"}), 400
    # session_id keys per-user conversation memory (follow-ups like "more", "compare it with ...")
    result = assistant_service.answer(question, session_id=payload.get("session_id") or "anon")
    return jsonify(result)
