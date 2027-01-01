"""CROP DOCTOR FastAPI Backend — Full Multilingual Dashboard API (EN / TE / HI) + 4-Layer NLP."""

import asyncio
import base64
import io
import re
import sys
import uuid
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Optional

# Ensure project root is on sys.path even when launched from inside backend/
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.agent import run_crop_agent
from backend.ap_data import AP_DISTRICTS, CROPS, PREVENTION_TIPS, find_district
from backend.config import FRONTEND_DIR, GEMINI_MODEL, UPLOAD_DIR, get_active_provider
from backend.database import (
    Base,
    delete_report,
    engine,
    get_conn,
    get_db,
    get_or_create_conversation,
    get_report,
    init_app_db,
    list_reports,
    save_chat_turn,
    save_report,
)
from backend.gemini_adapter import generate_gemini_advice, is_gemini_configured
from backend.image_analyzer import analyze_image_bytes
from backend.models import FarmerQuery
from backend.schemas import FarmerQueryCreate, FarmerQueryResponse
from backend.speech_corrector import correct_speech_text
from backend.weather_adapter import (
    WeatherUnavailableError,
    geocode_indian_location,
    get_weather_and_risks,
)


# ----------------------------------
# DATABASE SETUP & SAFE MIGRATION
# ----------------------------------

Base.metadata.create_all(bind=engine)
init_app_db()


def ensure_schema_columns():
    expected_columns = {
        "response_language": "VARCHAR(10)",
        "detected_symptom": "VARCHAR(100)",
        "image_filename": "VARCHAR(255)",
    }
    with engine.begin() as connection:
        existing_rows = connection.execute(
            text("PRAGMA table_info(farmer_queries)")
        ).fetchall()
        existing_names = {row[1] for row in existing_rows}
        for column_name, column_type in expected_columns.items():
            if column_name not in existing_names:
                connection.execute(
                    text(
                        f"ALTER TABLE farmer_queries "
                        f"ADD COLUMN {column_name} {column_type}"
                    )
                )


ensure_schema_columns()


# ----------------------------------
# FASTAPI APPLICATION
# ----------------------------------

app = FastAPI(
    title="Crop Doctor API",
    description="Multilingual Voice & Vision AI for Agriculture (English, Telugu, Hindi)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _make_thumbnail_data_url(image_bytes: bytes) -> str:
    try:
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        img.thumbnail((640, 640))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/jpeg;base64,{encoded}"
    except Exception:
        encoded = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:image/jpeg;base64,{encoded}"


async def _read_bounded_upload(file: UploadFile, max_bytes: int = MAX_IMAGE_BYTES) -> bytes:
    chunks = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"Image must be smaller than {max_bytes // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    return data


# ----------------------------------
# REQUEST SCHEMAS FOR /api/*
# ----------------------------------

class SpeechCorrectRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    language_hint: str = "auto"


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2500)
    lang: str = "en"


class ApiChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    language: str = "en"
    district: str = ""
    crop: str = ""
    crop_age: Optional[int] = None
    confirmed_text: Optional[str] = None


class ReminderCreate(BaseModel):
    report_id: Optional[str] = None
    title_te: str = ""
    title_hi: str = ""
    title_en: str = ""
    due_date: str = ""
    notes_te: str = ""


class ReminderPatch(BaseModel):
    completed: bool


class TimelineCreate(BaseModel):
    crop_name_en: str = ""
    crop_name_te: str = ""
    crop_name_hi: str = ""
    title_te: str = ""
    title_hi: str = ""
    title_en: str = ""
    details_te: str = ""
    severity: str = "low"
    report_id: Optional[str] = None


class ExpertRequestCreate(BaseModel):
    report_id: Optional[str] = None
    farmer_name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=6, max_length=20)
    district: str = ""
    crop_name: str = ""
    urgency: str = "normal"
    question: str = Field(..., min_length=2, max_length=1000)


# ----------------------------------
# CORE / HEALTH / REFERENCE ROUTES
# ----------------------------------

@app.get("/health")
@app.get("/api/health")
def health():
    provider = get_active_provider()
    return {
        "status": "ok",
        "service": "Crop Doctor API",
        "provider": provider,
        "ai_configured": is_gemini_configured(),
        "model": GEMINI_MODEL if is_gemini_configured() else "pillow_4layer_local",
        "supported_languages": ["en", "te", "hi"],
        "layers": [
            "dictionary",
            "phonetic_normalization",
            "fuzzy_matching",
            "context_correction",
        ],
        "version": "2.0.0",
    }


@app.get("/api/districts")
def get_districts():
    return {"districts": AP_DISTRICTS}


@app.get("/api/crops")
def get_crops():
    return {
        "crops": [
            {
                "id": cid,
                "name_en": meta["name_en"],
                "name_te": meta["name_te"],
                "name_hi": meta["name_hi"],
            }
            for cid, meta in CROPS.items()
        ]
    }


@app.get("/api/tips")
def get_tips():
    return {"tips": PREVENTION_TIPS}


# ----------------------------------
# WEATHER (AP DISTRICTS, GPS, OR CITY NAME)
# ----------------------------------

@app.get("/weather")
@app.get("/api/weather")
async def api_weather(
    location: Optional[str] = Query(default=None, max_length=100),
    district: Optional[str] = Query(default=None, max_length=100),
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    crop: str = "",
):
    matched = None
    name_en = name_te = name_hi = ""

    if district and district.strip():
        matched = find_district(district_id=district)

    if matched is None and location and location.strip():
        matched = find_district(district_id=location)
        if matched is None:
            try:
                place = await geocode_indian_location(location.strip())
                lat = place["latitude"]
                lon = place["longitude"]
                name_en = place["name"]
                name_te = place["name"]
                name_hi = place["name"]
            except WeatherUnavailableError as exc:
                raise HTTPException(status_code=404, detail=str(exc))

    if matched is None and lat is not None and lon is not None:
        matched = find_district(lat=lat, lon=lon)

    if matched is not None:
        use_lat = lat if lat is not None else matched["lat"]
        use_lon = lon if lon is not None else matched["lon"]
        name_en = name_en or matched["name_en"]
        name_te = name_te or matched["name_te"]
        name_hi = name_hi or matched["name_hi"]
    elif lat is not None and lon is not None:
        use_lat, use_lon = lat, lon
        name_en = name_en or f"{lat:.2f}, {lon:.2f}"
        name_te = name_te or name_en
        name_hi = name_hi or name_en
    else:
        raise HTTPException(
            status_code=400,
            detail="Please provide a district, city name, or GPS location.",
        )

    try:
        return await get_weather_and_risks(
            lat=use_lat,
            lon=use_lon,
            name_en=name_en,
            name_te=name_te,
            name_hi=name_hi,
            crop=crop,
        )
    except WeatherUnavailableError:
        raise HTTPException(
            status_code=503,
            detail="Weather information is temporarily unavailable. Please try again.",
        )


# ----------------------------------
# SPEECH CORRECTION & TTS
# ----------------------------------

@app.post("/api/speech/correct")
def speech_correct(req: SpeechCorrectRequest):
    return correct_speech_text(req.text, req.language_hint)


def _transcribe_wav_sync(wav_bytes: bytes, locale: str) -> str:
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    with sr.AudioFile(BytesIO(wav_bytes)) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=locale)


@app.post("/api/transcribe")
async def api_transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form("en"),
):
    """Server-side microphone WAV transcription (fixes browser 'network' STT errors)."""
    try:
        wav_bytes = await _read_bounded_upload(audio, 15 * 1024 * 1024)
    finally:
        await audio.close()

    locale_map = {"en": "en-IN", "te": "te-IN", "hi": "hi-IN"}
    locale = locale_map.get(language, "en-IN")

    try:
        import speech_recognition as sr
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Server speech transcription package (SpeechRecognition) is not installed.",
        )

    try:
        transcript = await asyncio.to_thread(_transcribe_wav_sync, wav_bytes, locale)
        return {
            "status": "success",
            "text": transcript.strip(),
            "language": language,
            "locale": locale,
        }
    except sr.UnknownValueError:
        raise HTTPException(
            status_code=422,
            detail="Could not clearly understand the recording. Please speak closer to the mic and try again.",
        )
    except sr.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Speech transcription service is currently unreachable ({exc}). You can type your problem below.",
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid microphone audio format. Please retry recording.",
        )


@app.post("/api/tts")
async def synthesize_speech(req: TtsRequest):
    """Natural neural TTS via edge-tts when installed (en-IN, te-IN, hi-IN); 503 triggers browser TTS fallback."""
    try:
        import edge_tts
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Server TTS (edge-tts) not installed; using browser speechSynthesis.",
        )

    cleaned = re.sub(r"[#*_`•]+", " ", req.text)
    cleaned = re.sub(r"[🌱🔍⚠️🌿📌📅🌾💧🌡️🌧️💨🩺📷📋]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Text is empty.")

    if req.lang == "te" or re.search(r"[\u0C00-\u0C7F]", cleaned):
        voice = "te-IN-ShrutiNeural"
    elif req.lang == "hi" or re.search(r"[\u0900-\u097F]", cleaned):
        voice = "hi-IN-SwaraNeural"
    else:
        voice = "en-IN-NeerjaNeural"

    try:
        comm = edge_tts.Communicate(cleaned, voice)
        audio_bytes = bytearray()
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio_bytes.extend(chunk["data"])
        if not audio_bytes:
            raise RuntimeError("Empty audio stream")
        return Response(content=bytes(audio_bytes), media_type="audio/mpeg")
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Neural TTS temporarily unavailable; falling back to browser voice.",
        )


# ----------------------------------
# MULTI-TURN VOICE ASSISTANT (/api/chat)
# ----------------------------------

@app.post("/api/chat")
async def api_chat(req: ApiChatRequest, db: Session = Depends(get_db)):
    conv = get_or_create_conversation(req.conversation_id)
    ctx = dict(conv["context"] or {})

    raw_msg = req.message.strip()
    text_to_analyze = (req.confirmed_text or raw_msg).strip()
    speech_info = correct_speech_text(text_to_analyze, req.language)
    if req.confirmed_text:
        speech_info["original_text"] = raw_msg

    # Update persistent multi-turn conversation memory
    if speech_info.get("detected_crop"):
        ctx["crop"] = speech_info["detected_crop"]["name_en"]
        ctx["crop_te"] = speech_info["detected_crop"]["name_te"]
        ctx["crop_hi"] = speech_info["detected_crop"]["name_hi"]
    elif req.crop.strip():
        ctx["crop"] = req.crop.strip()

    if req.crop_age:
        ctx["crop_age"] = req.crop_age
    if speech_info.get("detected_duration"):
        ctx["duration"] = speech_info["detected_duration"]
    if speech_info.get("detected_plant_part"):
        ctx["plant_part"] = speech_info["detected_plant_part"]["id"]

    effective_lang = speech_info["detected_language"]
    if effective_lang not in ("en", "te", "hi"):
        effective_lang = req.language if req.language in ("en", "te", "hi") else "en"

    crop_display = ctx.get(
        "crop_te" if effective_lang == "te" else ("crop_hi" if effective_lang == "hi" else "crop"),
        ctx.get("crop") or req.crop.strip() or ("పంట" if effective_lang == "te" else ("फसल" if effective_lang == "hi" else "Crop")),
    )
    age_val = ctx.get("crop_age") or req.crop_age or 45

    agent_res = run_crop_agent(
        message=speech_info["corrected_text"],
        crop=crop_display,
        crop_age=age_val,
        language=effective_lang,
    )

    reply_text = agent_res["reply"]
    provider = "local_4layer"

    if is_gemini_configured():
        try:
            history = [
                {"role": m["role"], "content": m.get("corrected_text") or m.get("content_en") or ""}
                for m in conv["messages"][-6:]
            ]
            gemini_reply = await generate_gemini_advice(
                message=speech_info["corrected_text"],
                response_language=effective_lang,
                context=ctx,
                history=history,
            )
            if gemini_reply:
                reply_text = gemini_reply
                provider = "gemini"
        except Exception:
            pass

    quick_replies = {
        "en": ["My crop is 45 days old", "Spots are spreading", "Check local weather"],
        "te": ["పంట వయస్సు 45 రోజులు", "మచ్చలు పెరుగుతున్నాయి", "స్థానిక వాతావరణం చూడండి"],
        "hi": ["फसल 45 दिन की है", "दाग फैल रहे हैं", "स्थानीय मौसम देखें"],
    }

    save_chat_turn(
        conv_id=conv["id"],
        user_original=speech_info["original_text"],
        user_corrected=speech_info["corrected_text"],
        assistant_en=reply_text if effective_lang == "en" else "",
        assistant_te=reply_text if effective_lang == "te" else "",
        assistant_hi=reply_text if effective_lang == "hi" else "",
        meta=speech_info,
        updated_context=ctx,
    )

    # Also log in legacy farmer_queries table so history stays unified
    try:
        db.add(
            FarmerQuery(
                crop=crop_display,
                crop_age=int(age_val),
                message=raw_msg,
                language=req.language if req.language in ("en", "te", "hi") else "en",
                response_language=effective_lang,
                detected_symptom=agent_res.get("detected_symptom"),
            )
        )
        db.commit()
    except Exception:
        db.rollback()

    return {
        "conversation_id": conv["id"],
        "provider": provider,
        "status": agent_res["status"],
        "response_language": effective_lang,
        "detected_symptom": agent_res.get("detected_symptom"),
        "detected_symptoms": agent_res.get("detected_symptoms", []),
        "layers_used": speech_info["layers_used"],
        "speech_analysis": speech_info,
        "reply": reply_text,
        "quick_replies": quick_replies.get(effective_lang, quick_replies["en"]),
        "updated_context": ctx,
    }


@app.get("/api/conversations/{conversation_id}")
def api_get_conversation(conversation_id: str):
    return get_or_create_conversation(conversation_id)


# ----------------------------------
# FULL-IMAGE CROP DISEASE ANALYSIS (/api/analyze)
# ----------------------------------

@app.post("/api/analyze")
async def api_analyze_crop(
    image: UploadFile = File(...),
    plant_part: str = Form("leaf"),
    crop_hint: str = Form(""),
    crop_age: str = Form(""),
    symptoms: str = Form(""),
    previous_treatment: str = Form(""),
    farmer_notes: str = Form(""),
    district: str = Form(""),
    language: str = Form("en"),
    conversation_id: Optional[str] = Form(None),
):
    if file_ct := (image.content_type or ""):
        if file_ct not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, PNG, and WEBP images are allowed.",
            )

    try:
        image_bytes = await _read_bounded_upload(image, MAX_IMAGE_BYTES)
    finally:
        await image.close()

    try:
        with Image.open(BytesIO(image_bytes)) as img:
            detected_format = img.format
            img.verify()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file.")

    if detected_format not in ALLOWED_IMAGE_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Only valid JPG, PNG, and WEBP images are allowed.",
        )

    # Save copy in uploads folder
    ext = ALLOWED_IMAGE_FORMATS[detected_format]
    saved_name = f"{uuid.uuid4().hex}{ext}"
    (UPLOAD_DIR / saved_name).write_bytes(image_bytes)

    corrected_notes = correct_speech_text(farmer_notes, language) if farmer_notes.strip() else None
    combined_symptoms = " ".join(
        s for s in [symptoms, corrected_notes["corrected_text"] if corrected_notes else ""] if s
    )

    report = analyze_image_bytes(
        image_bytes=image_bytes,
        crop_hint=crop_hint,
        crop_age=crop_age,
        plant_part=plant_part,
        symptoms=combined_symptoms,
        language=language,
    )

    report["note_correction"] = corrected_notes
    report["previous_treatment"] = previous_treatment
    report["image_filename"] = saved_name

    # Attach live district weather if selected (never blocks analysis if offline)
    district_label = ""
    if district.strip():
        d = find_district(district_id=district)
        if d:
            district_label = d["name_en"]
            try:
                w = await get_weather_and_risks(
                    lat=d["lat"],
                    lon=d["lon"],
                    name_en=d["name_en"],
                    name_te=d["name_te"],
                    name_hi=d["name_hi"],
                    crop=crop_hint,
                )
                report["weather_snapshot"] = w.get("current")
            except WeatherUnavailableError:
                report["weather_snapshot"] = None

    thumb = _make_thumbnail_data_url(image_bytes)
    saved = save_report(
        report=report,
        image_data_url=thumb,
        farmer_notes=farmer_notes,
        district=district_label,
        conversation_id=conversation_id,
    )
    return saved


# ----------------------------------
# REPORTS, COMPARE, TIMELINE, REMINDERS, EXPERT
# ----------------------------------

@app.get("/api/reports")
def api_list_reports(search: str = Query("", max_length=100), limit: int = 50):
    return {"reports": list_reports(search=search, limit=limit)}


@app.get("/api/reports/compare")
def api_compare_reports(a: str, b: str):
    ra = get_report(a)
    rb = get_report(b)
    if not ra or not rb:
        raise HTTPException(status_code=404, detail="Selected reports were not found.")
    return {"report_a": ra, "report_b": rb}


@app.get("/api/reports/{report_id}")
def api_get_report(report_id: str):
    r = get_report(report_id)
    if not r:
        raise HTTPException(status_code=404, detail="Report not found.")
    return r


@app.delete("/api/reports/{report_id}")
def api_delete_report(report_id: str):
    if not delete_report(report_id):
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"deleted": True}


@app.get("/api/timeline")
def api_get_timeline():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM timeline_events ORDER BY created_at DESC LIMIT 80"
    ).fetchall()
    conn.close()
    return {"events": [dict(r) for r in rows]}


@app.post("/api/timeline")
def api_create_timeline(item: TimelineCreate):
    conn = get_conn()
    eid = str(uuid.uuid4())
    ts = datetime.now().isoformat(timespec="seconds")
    title = item.title_en or item.title_te or item.title_hi or "Observation"
    conn.execute(
        """
        INSERT INTO timeline_events (
            id, crop_name_te, crop_name_hi, crop_name_en, event_type,
            title_te, title_hi, title_en, details_te, severity, report_id, created_at
        )
        VALUES (?, ?, ?, ?, 'observation', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            eid,
            item.crop_name_te or item.crop_name_en,
            item.crop_name_hi or item.crop_name_en,
            item.crop_name_en or item.crop_name_te,
            item.title_te or title,
            item.title_hi or title,
            item.title_en or title,
            item.details_te,
            item.severity or "low",
            item.report_id,
            ts,
        ),
    )
    conn.commit()
    conn.close()
    return {"id": eid, "created_at": ts, "status": "ok"}


@app.get("/api/reminders")
def api_get_reminders():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM reminders ORDER BY completed ASC, created_at DESC"
    ).fetchall()
    conn.close()
    return {"reminders": [{**dict(r), "completed": bool(r["completed"])} for r in rows]}


@app.post("/api/reminders")
def api_create_reminder(item: ReminderCreate):
    title_any = (item.title_en or item.title_te or item.title_hi).strip()
    if not title_any:
        raise HTTPException(status_code=400, detail="Reminder title is required.")
    conn = get_conn()
    rid = str(uuid.uuid4())
    ts = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO reminders (
            id, report_id, title_te, title_hi, title_en, due_date, notes_te, completed, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (
            rid,
            item.report_id,
            item.title_te or title_any,
            item.title_hi or title_any,
            item.title_en or title_any,
            item.due_date,
            item.notes_te,
            ts,
        ),
    )
    conn.commit()
    conn.close()
    return {"id": rid, "completed": False, "created_at": ts, **item.model_dump()}


@app.patch("/api/reminders/{reminder_id}")
def api_patch_reminder(reminder_id: str, item: ReminderPatch):
    conn = get_conn()
    cur = conn.execute(
        "UPDATE reminders SET completed = ? WHERE id = ?",
        (1 if item.completed else 0, reminder_id),
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return {"id": reminder_id, "completed": item.completed}


@app.delete("/api/reminders/{reminder_id}")
def api_delete_reminder(reminder_id: str):
    conn = get_conn()
    cur = conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return {"deleted": True}


@app.post("/api/expert-consult")
def api_create_expert_consult(item: ExpertRequestCreate):
    conn = get_conn()
    eid = str(uuid.uuid4())
    ts = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO expert_requests (
            id, report_id, farmer_name, phone, district, crop_name,
            urgency, question, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'submitted', ?)
        """,
        (
            eid,
            item.report_id,
            item.farmer_name,
            item.phone,
            item.district,
            item.crop_name,
            item.urgency,
            item.question,
            ts,
        ),
    )
    conn.commit()
    conn.close()
    return {"id": eid, "status": "submitted", "created_at": ts}


@app.get("/api/expert-consult")
def api_list_expert_consult():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM expert_requests ORDER BY created_at DESC LIMIT 30"
    ).fetchall()
    conn.close()
    return {"requests": [dict(r) for r in rows]}


# ----------------------------------
# LEGACY ROUTES (BACKWARD COMPATIBLE)
# ----------------------------------

@app.post("/chat")
def legacy_chat(query: FarmerQueryCreate, db: Session = Depends(get_db)):
    result = run_crop_agent(
        message=query.message,
        crop=query.crop,
        crop_age=query.crop_age,
        language=query.language,
    )
    safe_image_name = None
    if query.image_filename:
        candidate = Path(query.image_filename).name
        if candidate and (UPLOAD_DIR / candidate).is_file():
            safe_image_name = candidate

    new_query = FarmerQuery(
        crop=query.crop,
        crop_age=query.crop_age,
        message=query.message,
        language=query.language,
        response_language=result.get("response_language", query.language),
        detected_symptom=result.get("detected_symptom"),
        image_filename=safe_image_name,
    )
    try:
        db.add(new_query)
        db.commit()
        db.refresh(new_query)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Unable to save farmer query.")

    return {
        "query_id": new_query.id,
        "status": result["status"],
        "detected_symptom": result.get("detected_symptom"),
        "detected_symptoms": result.get("detected_symptoms", []),
        "response_language": result.get("response_language", query.language),
        "layers_used": result.get("layers_used", []),
        "normalized_message": result.get("normalized_message", ""),
        "matched_keywords": result.get("matched_keywords", []),
        "image_filename": safe_image_name,
        "reply": result.get("reply"),
        "message": "Farmer query saved successfully!",
    }


@app.get("/queries", response_model=list[FarmerQueryResponse])
def get_queries(db: Session = Depends(get_db)):
    return db.query(FarmerQuery).order_by(FarmerQuery.id.desc()).all()


@app.post("/upload-image")
async def upload_crop_image(file: UploadFile = File(...)):
    try:
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, PNG and WEBP images are allowed.",
            )
        image_data = await _read_bounded_upload(file, 5 * 1024 * 1024)
        try:
            with Image.open(BytesIO(image_data)) as image:
                detected_format = image.format
                image.verify()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid image file.")

        if detected_format not in ALLOWED_IMAGE_FORMATS:
            raise HTTPException(
                status_code=400,
                detail="Only valid JPG, PNG and WEBP images are allowed.",
            )
        extension = ALLOWED_IMAGE_FORMATS[detected_format]
        filename = f"{uuid.uuid4().hex}{extension}"
        (UPLOAD_DIR / filename).write_bytes(image_data)
        return {
            "status": "success",
            "message": "Crop image uploaded successfully!",
            "filename": filename,
        }
    finally:
        await file.close()


# ----------------------------------
# SERVE FRONTEND OVER HTTP (FIXES file:// VOICE NETWORK ERROR!)
# ----------------------------------

if FRONTEND_DIR.is_dir():
    @app.get("/")
    def serve_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
