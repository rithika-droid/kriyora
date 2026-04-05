from flask import Blueprint, jsonify, render_template, request

from ml_model.translation_utils import translate_text

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    return render_template("index.html", page_title="Kriyora")


@main_bp.route("/api/translate", methods=["POST"])
def translate_api():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    target_language = (payload.get("target_language") or "en").strip()
    translated = translate_text(text, target_language)
    return jsonify({"translated_text": translated})
