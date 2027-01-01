# Crop Doctor — Multilingual Voice AI for Agriculture

Crop Doctor helps farmers describe crop symptoms by text or voice in **English**, **Telugu (`తెలుగు`)**, or **Hindi (`हिन्दी`)** and receive possible causes, precautions, crop growth-stage tips, and weather-based farming advisories in the **same language they used**.

## Features

- **3 Dedicated Language Pages** (with draft preservation when switching):
  - `frontend/index.html` — English
  - `frontend/te.html` — తెలుగు (Telugu)
  - `frontend/hi.html` — हिन्दी (Hindi)
- **Voice Assistant (STT + Auto-Language TTS)**:
  - Captures spoken problems via Web Speech API (`en-IN`, `te-IN`, `hi-IN`).
  - Automatically replies and speaks back in the exact language detected from the farmer's message (including Romanized Telugu / Hinglish).
  - Includes Listen & Stop audio controls.
- **4-Layer Multilingual NLP Pipeline** (`backend/layers/`):
  1. `telugu_dictionary.py` — Multilingual Agriculture Dictionary (English, Telugu script + Romanized, Hindi Devanagari + Romanized).
  2. `phonetic_matching.py` — Unicode-safe normalization (preserves Telugu & Devanagari vowel signs/viramas), spelling cleanup, and language auto-detection.
  3. `fuzzy_matching.py` — Sliding-window fuzzy matching fallback for typos and speech variations.
  4. `context_correction.py` — Specificity-aware context matching (prevents overlaps like `"tellani machalu"` → `white_patches` instead of `brown_spots`), multi-symptom detection, and ordered reporting.
- **Local Weather & Advisory** (`GET /weather`): Open-Meteo geocoding + forecast with humidity, heat, rain, and wind farming tips.
- **Crop Image Upload** (`POST /upload-image`): Chunked 5 MB limit + Pillow format validation (`JPEG`, `PNG`, `WEBP`), linked to saved queries.
- **Query History** (`GET /queries`): SQLite storage with automatic safe column migration.

## Running Locally

1. **Install dependencies (optional if using the existing `venv/`)**:
   ```powershell
   .\venv\Scripts\pip.exe install -r requirements.txt
   ```
2. **Start the FastAPI backend**:
   ```powershell
   .\venv\Scripts\uvicorn.exe backend.main:app --reload
   ```
   API runs at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).
3. **Open the frontend**:
   Open `frontend/index.html` (or serve `frontend/` via `python -m http.server 5500 --directory frontend`) and switch between **English**, **తెలుగు**, and **हिन्दी**.

## Disclaimer

Crop Doctor provides preliminary symptom guidance, not confirmed diagnoses. Always consult a local agricultural expert or Krishi Vigyan Kendra before applying treatments.
