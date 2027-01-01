# Crop Doctor — Multilingual Voice & Vision AI Dashboard

**Crop Doctor** is a full-featured, multilingual agriculture web application supporting **English**, **Telugu (`తెలుగు`)**, and **Hindi (`हिन्दी`)** with **3 dedicated language pages**, a **4-layer NLP speech auto-correction pipeline**, **full-image crop disease screening (A–J reports)**, **live weather risk alerts**, **history/compare/timeline**, **care reminders**, and **expert consultation**.

## Features Included

1. **Modern Dashboard & 3 Dedicated Language Pages**
   - `frontend/index.html` — English
   - `frontend/te.html` — తెలుగు (Telugu)
   - `frontend/hi.html` — हिन्दी (Hindi)
   - Collapsible sidebar navigation + mobile drawer + instant top-bar switcher.
2. **Full-Image Crop Disease Detection (A–J Report)**
   - Upload JPG/PNG/WEBP photos or capture live with the device camera.
   - Scans the **entire uploaded image** across a 4×4 grid via Pillow to measure green/yellow/brown/dark/white pixel ratios with **toggleable affected-region overlay boxes**.
   - Generates a complete **A–J structured report** in English, Telugu, and Hindi with Farmer-Friendly bullets, crop growth-stage tips, honest confidence badge, and **never invents pesticide dosages**.
3. **Intelligent Voice Assistant + 4-Layer NLP Pipeline**
   - Audio quality pipeline (`noiseSuppression`, `echoCancellation`, `autoGainControl`), live Web Audio volume meter, 3.5s silence auto-stop, and Stop/Cancel/Retry controls.
   - Auto-detects the language the farmer used (**English, Telugu, Hindi, Tenglish, or Hinglish**) and replies aloud in that **same language**.
   - Shows **Original Transcription** vs **Auto-Corrected Sentence**, correction diff badges, **ambiguity confirmation chips** (for words like `మందు`, `బరి`, `పతి`, `wari`), and transparent **4-layer pipeline badges**.
   - Clear fix for `Voice recognition error: network`: always serve and open from **`http://127.0.0.1:8000`** in Google Chrome or Edge (never via `file://`).
   - Optional server-side neural TTS (`/api/tts` via `edge-tts`) with seamless browser `speechSynthesis` fallback.
4. **Weather & Risk Alerts**
   - GPS geolocation with consent + **24 AP Districts** + custom Indian city/village search.
   - Live **Open-Meteo** 5-day forecast (+ MET Norway live fallback) and preventive risk alerts in EN/TE/HI.
5. **History, Side-by-Side Compare, Timeline, Reminders & Expert Consult**
   - Persistent SQLite database (`crop_doctor.db`) preserving all legacy `farmer_queries` plus `reports`, `conversations`, `messages`, `timeline_events`, `reminders`, and `expert_requests`.
   - Kisan Call Centre (`1800-180-1551`) & RSK/KVK guidance.
6. **Optional Google Gemini AI & Deployment**
   - Copy `backend/.env.example` → `backend/.env` and add `GEMINI_API_KEY` to enable live Gemini replies.
   - Includes PWA `manifest.json`, `icon.svg`, `Dockerfile`, and `render.yaml`.

## How to Run Locally (Important for Voice!)

Start the server (serves **both** the API and all 3 frontend pages at one URL):

```powershell
.\venv\Scripts\uvicorn.exe backend.main:app --reload --host 127.0.0.1 --port 8000
```

Then open **`http://127.0.0.1:8000`** in **Google Chrome** or **Microsoft Edge**.
*(Opening `frontend/index.html` directly via `file://` causes `Voice recognition error: network` in browsers.)*

- English page: `http://127.0.0.1:8000/index.html`
- Telugu page: `http://127.0.0.1:8000/te.html`
- Hindi page: `http://127.0.0.1:8000/hi.html`
- API Docs: `http://127.0.0.1:8000/docs`

## Optional Neural Voice Package
For even clearer Telugu (`te-IN-ShrutiNeural`), Hindi (`hi-IN-SwaraNeural`), and Indian English (`en-IN-NeerjaNeural`) voice playback:
```powershell
.\venv\Scripts\pip.exe install edge-tts
```
(Without `edge-tts`, the app automatically uses your browser's built-in speech voices.)

## Disclaimer
Preliminary visual and symptom guidance only — not a confirmed diagnosis. Always verify CIB&RC product labels and consult your local Agricultural Officer (RSK/KVK).
