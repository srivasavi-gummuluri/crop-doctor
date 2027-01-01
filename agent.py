from backend.layers.context_correction import correct_farmer_context
from backend.crop_intelligence import analyze_crop


REPORT_HEADERS = {
    "en": {
        "title": "🌱 CROP DOCTOR - CROP REPORT",
        "crop": "Crop Name",
        "age": "Crop Age",
        "days": "days",
        "symptom": "🔍 OBSERVED SYMPTOM",
        "causes": "⚠️ POSSIBLE CAUSES",
        "precautions": "🌿 PRECAUTIONS",
        "stage_tip": "📅 CROP STAGE TIP",
        "note": "📌 IMPORTANT NOTE",
        "need_more": (
            "I could not clearly understand your crop problem. "
            "Please describe the affected leaves, spots, colour changes, "
            "dryness, leaf fall, white patches, or insects in more detail."
        ),
    },
    "te": {
        "title": "🌱 క్రాప్ డాక్టర్ - పంట నివేదిక",
        "crop": "పంట పేరు",
        "age": "పంట వయస్సు",
        "days": "రోజులు",
        "symptom": "🔍 గుర్తించిన సమస్య",
        "causes": "⚠️ సంభావ్య కారణాలు",
        "precautions": "🌿 జాగ్రత్తలు",
        "stage_tip": "📅 పంట దశ సూచన",
        "note": "📌 ముఖ్యమైన గమనిక",
        "need_more": (
            "మీ పంట సమస్య నాకు స్పష్టంగా అర్థం కాలేదు. "
            "దయచేసి ఆకులపై మచ్చలు, పసుపు రంగు, ఎండిపోవడం, ఆకులు రాలడం, "
            "తెల్లని మచ్చలు లేదా పురుగుల గురించి మరింత వివరంగా చెప్పండి."
        ),
    },
    "hi": {
        "title": "🌱 क्रॉप डॉक्टर - फसल रिपोर्ट",
        "crop": "फसल का नाम",
        "age": "फसल की उम्र",
        "days": "दिन",
        "symptom": "🔍 पहचाना गया लक्षण",
        "causes": "⚠️ संभावित कारण",
        "precautions": "🌿 सावधानियां",
        "stage_tip": "📅 फसल अवस्था सुझाव",
        "note": "📌 महत्वपूर्ण सूचना",
        "need_more": (
            "मैं आपकी फसल की समस्या स्पष्ट रूप से समझ नहीं पाया। "
            "कृपया प्रभावित पत्तों पर दाग, पीला पड़ना, सूखना, पत्ते गिरना, "
            "सफेद दाग या कीड़ों के बारे में थोड़ा और विस्तार से बताएं।"
        ),
    },
}


def run_crop_agent(message, crop, crop_age, language="en"):
    """
    Run the 4-layer multilingual NLP pipeline, detect the language the farmer
    actually used, and generate a structured report in that same language.
    """
    language_result = correct_farmer_context(
        message,
        preferred_language=language,
    )

    response_language = language_result["detected_language"]
    if response_language not in REPORT_HEADERS:
        response_language = "en"

    headers = REPORT_HEADERS[response_language]
    detected_symptoms = language_result["detected_symptoms"]

    if not detected_symptoms:
        return {
            "status": "need_more_information",
            "detected_symptom": None,
            "detected_symptoms": [],
            "response_language": response_language,
            "layers_used": language_result["layers_used"],
            "normalized_message": language_result["normalized_message"],
            "matched_keywords": language_result["matched_keywords"],
            "reply": headers["need_more"],
        }

    # Pass detected_symptoms & response_language so the 4-layer pipeline runs only once
    # and all causes/precautions are properly translated into EN / TE / HI.
    analysis = analyze_crop(
        message=message,
        crop=crop,
        language=response_language,
        crop_age=crop_age,
        detected_symptoms=detected_symptoms,
    )

    if analysis["status"] != "success":
        return {
            "status": analysis["status"],
            "detected_symptom": analysis.get("symptom"),
            "detected_symptoms": detected_symptoms,
            "response_language": response_language,
            "layers_used": language_result["layers_used"],
            "normalized_message": language_result["normalized_message"],
            "matched_keywords": language_result["matched_keywords"],
            "reply": analysis["message"],
        }

    lines = [
        headers["title"],
        "",
        f"{headers['crop']}: {crop}",
        f"{headers['age']}: {crop_age} {headers['days']}",
    ]

    for idx, item in enumerate(analysis["analyses"], start=1):
        label_suffix = f" #{idx}" if len(analysis["analyses"]) > 1 else ""
        lines.extend([
            "",
            f"{headers['symptom']}{label_suffix}",
            item["label"],
            "",
            headers["causes"],
        ])
        for c_idx, cause in enumerate(item["possible_causes"], start=1):
            lines.append(f"{c_idx}. {cause}")

        lines.extend(["", headers["precautions"]])
        for p_idx, precaution in enumerate(item["precautions"], start=1):
            lines.append(f"{p_idx}. {precaution}")

    if analysis.get("stage_tip"):
        lines.extend([
            "",
            headers["stage_tip"],
            analysis["stage_tip"],
        ])

    lines.extend([
        "",
        headers["note"],
        analysis["disclaimer"],
    ])

    return {
        "status": "success",
        "detected_symptom": analysis["symptom"],
        "detected_symptoms": detected_symptoms,
        "response_language": response_language,
        "layers_used": language_result["layers_used"],
        "normalized_message": language_result["normalized_message"],
        "matched_keywords": language_result["matched_keywords"],
        "reply": "\n".join(lines),
    }
