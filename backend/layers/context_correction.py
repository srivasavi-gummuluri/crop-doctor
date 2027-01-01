# Layer 4: Context Correction & Specificity-Aware Symptom Extraction

from .fuzzy_matching import find_fuzzy_matches
from .phonetic_matching import (
    detect_input_language,
    normalize_farmer_message,
)
from .telugu_dictionary import MULTILINGUAL_AGRICULTURE_DICTIONARY

# Additional single-word / short context cues across English, Telugu, and Hindi.
# Longer, more specific phrases (e.g. "tellani machalu", "safed daag") are matched
# FIRST and consume their character spans so generic words ("machalu", "daag", "spots")
# do not cause false positives.
EXTRA_CONTEXT_KEYWORDS = {
    "yellow_leaves": [
        "yellow", "yellowing", "pale", "pasupu", "పసుపు",
        "peele", "peeli", "पीले", "पीली", "पीला",
    ],
    "brown_spots": [
        "brown", "machalu", "godhuma machalu", "nalla machalu",
        "మచ్చలు", "గోధుమ మచ్చలు", "నల్ల మచ్చలు",
        "daag", "dhabbe", "bhure daag", "bhure dhabbe",
        "दाग", "धब्बे", "भूरे",
    ],
    "dry_leaves": [
        "dry", "drying", "dried", "wilt", "wilting",
        "endipothunnayi", "endipothundi", "vaadipothunnayi",
        "ఎండిపోతున్నాయి", "ఎండిపోయాయి", "ఎండిపోతోంది", "వాడిపోతున్నాయి",
        "sookh", "sookhe", "murjha", "सूख", "सूखे", "मुरझा",
    ],
    "leaf_fall": [
        "falling", "dropping", "shedding", "leaf drop",
        "ralipothunnayi", "raluthunnayi",
        "రాలిపోతున్నాయి", "రాలుతున్నాయి", "పడిపోతున్నాయి",
        "gir rahe", "jhad rahe", "गिर रहे", "झड़ रहे", "गिर रही", "झड़ रही",
    ],
    "white_patches": [
        "white patches", "white spots", "white powder", "white coating", "powdery",
        "tellani machalu", "tella machalu", "tellani podi", "white fungus",
        "తెల్లని మచ్చలు", "తెల్ల మచ్చలు", "తెల్లని పొడి",
        "safed daag", "safed dhabbe", "safed powder", "safed parat",
        "सफेद दाग", "सफेद धब्बे", "सफेद पाउडर", "सफेद परत",
    ],
    "insect_problem": [
        "insect", "insects", "pest", "pests", "bug", "bugs", "worm", "worms", "caterpillar",
        "purugulu", "cheemalu", "పురుగులు", "చీమలు", "తెగులు",
        "keede", "keet", "कीड़े", "कीट",
    ],
}


def _build_context_patterns():
    """Combine Layer 1 dictionary phrases and Layer 4 context cues, sorted longest-first."""
    patterns = []
    seen = set()

    for symptom_map in MULTILINGUAL_AGRICULTURE_DICTIONARY.values():
        for symptom, phrases in symptom_map.items():
            for phrase in phrases:
                norm = normalize_farmer_message(phrase)
                key = (norm, symptom)
                if norm and key not in seen:
                    seen.add(key)
                    patterns.append((norm, symptom))

    for symptom, keywords in EXTRA_CONTEXT_KEYWORDS.items():
        for keyword in keywords:
            norm = normalize_farmer_message(keyword)
            key = (norm, symptom)
            if norm and key not in seen:
                seen.add(key)
                patterns.append((norm, symptom))

    # Longest phrases first so specific phrases ("tellani machalu", "safed daag")
    # beat generic single words ("machalu", "daag").
    patterns.sort(key=lambda item: (len(item[0].split()), len(item[0])), reverse=True)
    return patterns


CONTEXT_PATTERNS = _build_context_patterns()


def _find_token_span(padded_text, padded_phrase):
    """Find a whole-token phrase match in space-padded normalized text."""
    return padded_text.find(padded_phrase)


def correct_farmer_context(message, preferred_language="en"):
    """
    Run the 4-layer NLP pipeline on a farmer's message:
      Layer 1: Multilingual dictionary (EN / TE / HI)
      Layer 2: Phonetic & Unicode-safe normalization + language detection
      Layer 3: Fuzzy matching fallback (for typos / variations)
      Layer 4: Context correction with longest-match specificity
    """
    detected_language = detect_input_language(message, fallback=preferred_language)
    normalized_message = normalize_farmer_message(message)

    layers_used = ["dictionary", "phonetic_normalization"]

    detected_symptoms = []
    matched_keywords = []
    fuzzy_matches = []

    if normalized_message:
        # Space-pad for exact token boundary matching across Latin, Telugu, and Devanagari
        padded_remaining = f" {normalized_message} "

        for norm_phrase, symptom in CONTEXT_PATTERNS:
            padded_phrase = f" {norm_phrase} "
            pos = _find_token_span(padded_remaining, padded_phrase)

            if pos != -1:
                matched_keywords.append({
                    "keyword": norm_phrase,
                    "symptom": symptom,
                    "source": "context",
                    "position": pos,
                })

                # Consume matched span so overlapping generic keywords (like "machalu"
                # inside "tellani machalu") cannot trigger a conflicting symptom.
                inner_start = pos + 1
                inner_end = pos + len(padded_phrase) - 1
                mask = " " * (inner_end - inner_start)
                padded_remaining = (
                    padded_remaining[:inner_start]
                    + mask
                    + padded_remaining[inner_end:]
                )

        if matched_keywords:
            # Order symptoms as the farmer mentioned them in the message
            matched_keywords.sort(key=lambda item: item["position"])
            for item in matched_keywords:
                item.pop("position", None)
                if item["symptom"] not in detected_symptoms:
                    detected_symptoms.append(item["symptom"])

        if detected_symptoms:
            layers_used.append("context_correction")
        else:
            # Fallback to Layer 3 fuzzy matching for spelling mistakes / speech typos
            layers_used.append("fuzzy_matching")
            fuzzy_matches = find_fuzzy_matches(normalized_message)

            for match in fuzzy_matches:
                if match["symptom"] not in detected_symptoms:
                    detected_symptoms.append(match["symptom"])
                matched_keywords.append({
                    "keyword": match["matched_phrase"],
                    "symptom": match["symptom"],
                    "score": match["score"],
                    "source": "fuzzy",
                })

            if detected_symptoms:
                layers_used.append("context_correction")

    return {
        "original_message": message,
        "normalized_message": normalized_message,
        "detected_language": detected_language,
        "detected_symptoms": detected_symptoms,
        "matched_keywords": matched_keywords,
        "fuzzy_matches": fuzzy_matches,
        "layers_used": layers_used,
        "status": (
            "symptoms_found"
            if detected_symptoms
            else "more_information_needed"
        ),
    }
