# Layer 2: Phonetic Normalization & Input Language Detection

import re
import unicodedata


TELUGU_SCRIPT_RE = re.compile(r"[\u0C00-\u0C7F]")
DEVANAGARI_SCRIPT_RE = re.compile(r"[\u0900-\u097F]")

# Unambiguous Romanized language markers for auto-detecting user reply language
ROMAN_TELUGU_MARKERS = {
    "aakulu", "aakula", "aaku", "pasupu", "machalu", "godhuma",
    "endipothunnayi", "endipoyayi", "endipothundi", "vaadipothunnayi",
    "ralipothunnayi", "raluthunnayi", "tellani", "tella", "purugulu",
    "cheemalu", "meeda", "unnayi", "panta", "mokka", "thintunnayi",
    "pattayi", "rangu", "rangulo", "podi", "nalla", "marayi",
}

ROMAN_HINDI_MARKERS = {
    "patte", "pattiya", "pattiyan", "patton", "peele", "peeli", "pila",
    "bhure", "daag", "dhabbe", "sookh", "sookhe", "murjha", "jhad",
    "gir", "safed", "keede", "keeda", "keet", "fasal", "paudha",
    "rahe", "rahi", "gaye", "hain", "hai", "par", "lag", "kha", "pad",
}

ROMAN_REPLACEMENTS = {
    # Roman Telugu common variations
    "akulu": "aakulu",
    "aaklu": "aakulu",
    "akul": "aakulu",
    "akula": "aakula",
    "akulka": "aakula",
    "macchalu": "machalu",
    "machhalu": "machalu",
    "matchalu": "machalu",
    "machal": "machalu",
    "pasup": "pasupu",
    "purugu": "purugulu",
    "purgulu": "purugulu",
    "endipo": "endipothunnayi",
    "endipoyayi": "endipothunnayi",
    "ralipoyayi": "ralipothunnayi",
    "raalipothunnayi": "ralipothunnayi",
    "raaluthunnayi": "raluthunnayi",
    "thellani": "tellani",
    "thella": "tella",
    # Roman Hindi common variations
    "peela": "peele",
    "pila": "peele",
    "pile": "peele",
    "patti": "pattiya",
    "pattiyan": "pattiya",
    "pattey": "patte",
    "pato": "patton",
    "bhoore": "bhure",
    "bhura": "bhure",
    "dag": "daag",
    "dhabba": "dhabbe",
    "dabbe": "dhabbe",
    "sukh": "sookh",
    "sukhe": "sookhe",
    "sukhi": "sookh",
    "kide": "keede",
    "kida": "keede",
    "keeda": "keede",
    "keeday": "keede",
    "safedh": "safed",
    "saphed": "safed",
    "jhar": "jhad",
}


def strip_punctuation_keep_indic(text):
    """
    Remove punctuation/symbols while preserving letters (L*),
    combining vowel signs/viramas (M*), numbers (N*), and whitespace.
    """
    cleaned_chars = []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "M", "N") or ch.isspace():
            cleaned_chars.append(ch)
        else:
            cleaned_chars.append(" ")
    return re.sub(r"\s+", " ", "".join(cleaned_chars)).strip()


def normalize_text(text):
    """Normalize text consistently without destroying Indic combining marks."""
    text = unicodedata.normalize("NFC", text or "")
    text = text.lower().strip()
    return strip_punctuation_keep_indic(text)


def normalize_telugu(text):
    """Normalize Telugu script while preserving matras and viramas."""
    return normalize_text(text)


def normalize_hindi(text):
    """Normalize Hindi (Devanagari) script while preserving matras and halants."""
    return normalize_text(text)


def normalize_roman_telugu(text):
    """Normalize commonly repeated letters and spelling variants in Roman Telugu/Hindi."""
    text = normalize_text(text)

    # Collapse 3+ repeated characters (e.g., "yellllow" -> "yelllow" -> "yellow" / "aaakulu" -> "aakulu")
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    words = text.split()
    normalized_words = [ROMAN_REPLACEMENTS.get(word, word) for word in words]
    return " ".join(normalized_words)


def detect_input_language(text, fallback="en"):
    """
    Detect whether the farmer communicated in Hindi ('hi'), Telugu ('te'), or English ('en').
    Native scripts take top priority, followed by Romanized Telugu/Hindi markers.
    """
    if not text:
        return fallback if fallback in ("en", "te", "hi") else "en"

    if DEVANAGARI_SCRIPT_RE.search(text):
        return "hi"

    if TELUGU_SCRIPT_RE.search(text):
        return "te"

    normalized = normalize_roman_telugu(text)
    tokens = set(normalized.split())

    te_hits = len(tokens & ROMAN_TELUGU_MARKERS)
    hi_hits = len(tokens & ROMAN_HINDI_MARKERS)

    if te_hits > hi_hits and te_hits > 0:
        return "te"
    if hi_hits > te_hits and hi_hits > 0:
        return "hi"

    return fallback if fallback in ("en", "te", "hi") else "en"


def normalize_farmer_message(text):
    """Identify the script and normalize farmer input across EN, TE, and HI."""
    if DEVANAGARI_SCRIPT_RE.search(text or ""):
        return normalize_hindi(text)

    if TELUGU_SCRIPT_RE.search(text or ""):
        return normalize_telugu(text)

    return normalize_roman_telugu(text)
