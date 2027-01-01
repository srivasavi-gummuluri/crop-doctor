# Layer 3: Multilingual Fuzzy Matching

from rapidfuzz import fuzz

from .phonetic_matching import normalize_farmer_message
from .telugu_dictionary import MULTILINGUAL_AGRICULTURE_DICTIONARY

MATCH_THRESHOLD = 78


def _iter_normalized_phrases():
    """Yield (normalized_phrase, original_phrase, symptom, language)."""
    for lang, symptom_map in MULTILINGUAL_AGRICULTURE_DICTIONARY.items():
        for symptom, phrases in symptom_map.items():
            for phrase in phrases:
                norm_phrase = normalize_farmer_message(phrase)
                if norm_phrase:
                    yield norm_phrase, phrase, symptom, lang


NORMALIZED_PHRASES = list(_iter_normalized_phrases())


def _score_phrase_against_text(user_text, norm_phrase):
    """
    Score a normalized dictionary phrase against full user input.
    Uses full fuzz.ratio for similar lengths, and sliding n-gram window ratio
    when the user message is longer than the dictionary phrase.
    """
    direct_score = fuzz.ratio(user_text, norm_phrase)

    user_tokens = user_text.split()
    phrase_tokens = norm_phrase.split()

    best_score = direct_score
    n = len(phrase_tokens)

    if n > 0 and len(user_tokens) > n:
        for i in range(len(user_tokens) - n + 1):
            window = " ".join(user_tokens[i : i + n])
            score = fuzz.ratio(window, norm_phrase)
            if score > best_score:
                best_score = score

    return best_score


def find_best_match(user_text, threshold=MATCH_THRESHOLD):
    """
    Find the closest agriculture phrase from the multilingual dictionary
    (English, Telugu, Hindi — native script and Romanized).
    """
    normalized_input = normalize_farmer_message(user_text)
    if not normalized_input or not NORMALIZED_PHRASES:
        return None

    best_match = None

    for norm_phrase, original_phrase, symptom, lang in NORMALIZED_PHRASES:
        score = _score_phrase_against_text(normalized_input, norm_phrase)

        if best_match is None or score > best_match["score"] or (
            score == best_match["score"]
            and len(norm_phrase) > len(best_match["_norm_phrase"])
        ):
            best_match = {
                "matched_phrase": original_phrase,
                "symptom": symptom,
                "score": round(score, 1),
                "language": lang,
                "_norm_phrase": norm_phrase,
            }

    if best_match and best_match["score"] >= threshold:
        best_match.pop("_norm_phrase", None)
        return best_match

    return None


def find_fuzzy_matches(user_text, threshold=MATCH_THRESHOLD):
    """Return the best fuzzy match per symptom above the threshold, sorted by score."""
    normalized_input = normalize_farmer_message(user_text)
    if not normalized_input or not NORMALIZED_PHRASES:
        return []

    best_per_symptom = {}

    for norm_phrase, original_phrase, symptom, lang in NORMALIZED_PHRASES:
        score = _score_phrase_against_text(normalized_input, norm_phrase)
        if score < threshold:
            continue

        existing = best_per_symptom.get(symptom)
        if existing is None or score > existing["score"]:
            best_per_symptom[symptom] = {
                "matched_phrase": original_phrase,
                "symptom": symptom,
                "score": round(score, 1),
                "language": lang,
            }

    return sorted(
        best_per_symptom.values(),
        key=lambda item: item["score"],
        reverse=True,
    )


def identify_symptom(user_text):
    """Return the single best identified symptom category."""
    match = find_best_match(user_text)
    if match:
        return match["symptom"]
    return "unknown"
