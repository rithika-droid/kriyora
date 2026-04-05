LANGUAGE_MAP = {
    "en": "english",
    "hi": "hindi",
    "te": "telugu",
    "ta": "tamil",
    "kn": "kannada",
    "ml": "malayalam",
    "bn": "bengali",
    "mr": "marathi",
    "gu": "gujarati",
    "pa": "punjabi",
    "as": "assamese",
    "or": "odia",
    "ur": "urdu",
    "kok": "konkani",
    "mni": "manipuri",
    "brx": "bodo",
    "doi": "dogri",
    "mai": "maithili",
    "sat": "santali",
    "ks": "kashmiri",
    "sd": "sindhi",
    "sa": "sanskrit",
    "ne": "nepali",
}

try:
    from deep_translator import GoogleTranslator
except ImportError:  # pragma: no cover
    GoogleTranslator = None


def translate_text(text, target_language):
    if not text:
        return ""
    if target_language in ("en", "english"):
        return text
    if GoogleTranslator:
        try:
            language_name = LANGUAGE_MAP.get(target_language, "english")
            return GoogleTranslator(source="auto", target=language_name).translate(text)
        except Exception:
            return text
    return text
