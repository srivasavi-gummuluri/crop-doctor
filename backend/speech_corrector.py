"""Smart multilingual speech corrector built directly on the 4 NLP layers.

Combines:
  - Layer 1: backend/layers/telugu_dictionary.py (EN / TE / HI dictionary)
  - Layer 2: backend/layers/phonetic_matching.py (Unicode-safe normalization + language detect)
  - Layer 3: backend/layers/fuzzy_matching.py (Sliding-window fuzzy fallback)
  - Layer 4: backend/layers/context_correction.py (Specificity-aware context matching)

Also surfaces correction diff badges, ambiguity confirmation chips, crop/part/duration/intent.
"""

import re
from typing import Any, Dict, List

from backend.ap_data import CROPS, PLANT_PARTS
from backend.layers.context_correction import correct_farmer_context
from backend.layers.phonetic_matching import detect_input_language

# High-confidence ASR phrase fixes across Telugu, Tenglish, Hindi, and Hinglish
PHRASE_CORRECTIONS = [
    ("వారి ఆకుల", "వరి ఆకుల", "crop_fix"),
    ("వారి పంట", "వరి పంట", "crop_fix"),
    ("గోదుమ రంగు", "గోధుమ రంగు", "symptom_fix"),
    ("గోధుమరంగు", "గోధుమ రంగు", "symptom_fix"),
    ("పసపు రంగు", "పసుపు రంగు", "symptom_fix"),
    ("అగి తెగులు", "అగ్గి తెగులు", "disease_fix"),
    ("అగ్గితెగులు", "అగ్గి తెగులు", "disease_fix"),
    ("కతర పురుగు", "కత్తెర పురుగు", "pest_fix"),
    ("akulka", "aakula", "tenglish_fix"),
    ("macchalu", "machalu", "tenglish_fix"),
    ("machhalu", "machalu", "tenglish_fix"),
    ("goduma", "godhuma", "tenglish_fix"),
    ("peelaa", "peele", "hinglish_fix"),
    ("pattiyan", "pattiya", "hinglish_fix"),
    ("safedh", "safed", "hinglish_fix"),
    ("bhoore", "bhure", "hinglish_fix"),
]

# Ambiguous words: ask farmer for confirmation instead of silently guessing
AMBIGUOUS_WORDS = {
    "మందు": {
        "options": ["తెగులు మందు (ఫంగిసైడ్)", "పురుగు మందు (ఇన్సెక్టిసైడ్)", "ఎరువు / పోషకం"],
        "question_te": "మీరు 'మందు' అన్నారు — ఇది తెగులు మందా, పురుగు మందా లేదా పోషకాల గురించా?",
        "question_en": "You mentioned 'mandu' (medicine) — do you mean fungicide, insecticide, or fertilizer?",
        "question_hi": "आपने 'दवा' कहा — क्या आपका मतलब फफूंदनाशक, कीटनाशक या खाद से है?",
    },
    "బరి": {
        "options": ["వరి (Paddy)", "ఇతర పంట"],
        "question_te": "మీరు 'బరి' అన్నారు — మీరు 'వరి' పంట గురించి చెబుతున్నారా?",
        "question_en": "You said 'bari' — did you mean 'paddy' (వరి)?",
        "question_hi": "आपने 'बरी' कहा — क्या आपका मतलब 'धान' (వరి) से है?",
    },
    "పతి": {
        "options": ["పత్తి (Cotton)", "ఇతర పంట"],
        "question_te": "మీరు 'పతి' అన్నారు — ఇది 'పత్తి' పంటనా?",
        "question_en": "You said 'pati' — did you mean 'cotton' (పత్తి)?",
        "question_hi": "आपने 'पति' कहा — क्या आपका मतलब 'कपास' (పత్తి) से है?",
    },
    "wari": {
        "options": ["వరి (Paddy)", "Other crop"],
        "question_te": "మీరు 'wari' అన్నారు — ఇది 'వరి' పంటనా?",
        "question_en": "Did you mean 'Paddy (వరి)' when you said 'wari'?",
        "question_hi": "क्या 'wari' से आपका मतलब 'धान (Paddy)' है?",
    },
}


def _extract_duration(text: str) -> str | None:
    low = text.lower()
    patterns = [
        (r"(\d+)\s*(రోజుల|రోజులు|days?|rojulu|दिन)", "days"),
        (r"(\d+)\s*(వారాల|వారాలు|weeks?|varalu|हफ्ते|सप्ताह)", "weeks"),
        (r"(\d+)\s*(నెలల|నెలలు|months?|nelalu|महीने)", "months"),
        (r"(నిన్న|yesterday|ninna|कल)", "1 day"),
        (r"(ఈ రోజు|ఇవాళ|today|ee roju|आज)", "today"),
    ]
    for pat, label in patterns:
        m = re.search(pat, low)
        if m:
            return label if label in ("1 day", "today") else f"{m.group(1)} {label}"
    return None


def correct_speech_text(raw_text: str, language_hint: str = "auto") -> Dict[str, Any]:
    original = (raw_text or "").strip()
    fallback = language_hint if language_hint in ("en", "te", "hi") else "en"

    if not original:
        return {
            "original_text": "",
            "corrected_text": "",
            "was_modified": False,
            "detected_language": fallback,
            "corrections": [],
            "ambiguous_items": [],
            "needs_confirmation": False,
            "detected_crop": None,
            "detected_symptoms": [],
            "detected_plant_part": None,
            "detected_duration": None,
            "layers_used": [],
            "normalized_message": "",
            "intent": "unknown",
        }

    corrected = original
    corrections: List[Dict[str, str]] = []

    for wrong, right, category in PHRASE_CORRECTIONS:
        is_ascii = bool(re.match(r"^[A-Za-z0-9\s]+$", wrong))
        pat = re.compile(r"\b" + re.escape(wrong) + r"\b", re.IGNORECASE) if is_ascii else re.compile(re.escape(wrong))
        if pat.search(corrected):
            corrected = pat.sub(right, corrected)
            corrections.append({"from": wrong, "to": right, "category": category})

    corrected = re.sub(r"\s+", " ", corrected).strip()

    # Check ambiguous words (ask farmer instead of guessing)
    ambiguous_items: List[Dict[str, Any]] = []
    for word, meta in AMBIGUOUS_WORDS.items():
        if word.lower() in original.lower():
            ambiguous_items.append({
                "original": word,
                "options": meta["options"],
                "question_en": meta["question_en"],
                "question_te": meta["question_te"],
                "question_hi": meta["question_hi"],
            })

    # Run the user's 4-layer multilingual NLP pipeline
    layer_res = correct_farmer_context(corrected, preferred_language=fallback)
    detected_lang = detect_input_language(original, fallback=fallback)

    # Extract crop metadata
    detected_crop = None
    low_corr = corrected.lower()
    for cid, meta in CROPS.items():
        if any(v.lower() in low_corr for v in meta["variants"]):
            detected_crop = {
                "id": cid,
                "name_en": meta["name_en"],
                "name_te": meta["name_te"],
                "name_hi": meta["name_hi"],
            }
            break

    # Extract plant part
    detected_part = None
    for pp in PLANT_PARTS:
        if any(kw.lower() in low_corr for kw in pp["keywords"]):
            detected_part = {
                "id": pp["id"],
                "name_en": pp["en"],
                "name_te": pp["te"],
                "name_hi": pp["hi"],
            }
            break

    duration = _extract_duration(corrected)
    symptoms = layer_res["detected_symptoms"]

    if any(w in low_corr for w in ["weather", "rain", "వాతావరణం", "వర్షం", "मौसम", "बारिश"]):
        intent = "weather_question"
    elif symptoms:
        intent = "disease_check"
    elif any(w in low_corr for w in ["hello", "hi", "నమస్కారం", "హలో", "नमस्ते"]):
        intent = "greeting"
    else:
        intent = "general_agri_query"

    return {
        "original_text": original,
        "corrected_text": corrected,
        "was_modified": corrected != original,
        "detected_language": detected_lang,
        "corrections": corrections,
        "ambiguous_items": ambiguous_items,
        "needs_confirmation": len(ambiguous_items) > 0,
        "detected_crop": detected_crop,
        "detected_symptoms": symptoms,
        "matched_keywords": layer_res["matched_keywords"],
        "detected_plant_part": detected_part,
        "detected_duration": duration,
        "layers_used": layer_res["layers_used"],
        "normalized_message": layer_res["normalized_message"],
        "intent": intent,
    }
