import asyncio
import json
import uuid

from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.agent import run_crop_agent
from backend.database import Base, engine, get_db
from backend.models import FarmerQuery
from backend.schemas import FarmerQueryCreate, FarmerQueryResponse


# ----------------------------------
# DATABASE SETUP & SAFE MIGRATION
# ----------------------------------

Base.metadata.create_all(bind=engine)


def ensure_schema_columns():
    """Safely add newly introduced nullable columns to existing SQLite databases."""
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
# CREATE FASTAPI APPLICATION
# ----------------------------------

app = FastAPI(
    title="Crop Doctor API",
    description="Multilingual Voice AI for Agriculture (English, Telugu, Hindi)",
    version="2.0",
)


# ----------------------------------
# CORS CONFIGURATION
# ----------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------
# UPLOAD FOLDER
# ----------------------------------

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ("JPEG", ".jpg"),
    "image/png": ("PNG", ".png"),
    "image/webp": ("WEBP", ".webp"),
}
ALLOWED_IMAGE_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}


# ----------------------------------
# HOME ROUTE
# ----------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Crop Doctor Backend!",
        "supported_languages": ["en", "te", "hi"],
        "layers": [
            "dictionary",
            "phonetic_normalization",
            "fuzzy_matching",
            "context_correction",
        ],
    }


# ----------------------------------
# HEALTH CHECK
# ----------------------------------

@app.get("/health")
def health():
    return {
        "status": "Backend is running successfully",
        "supported_languages": ["en", "te", "hi"],
    }


# ----------------------------------
# CHAT ROUTE
# ----------------------------------

@app.post("/chat")
def chat(
    query: FarmerQueryCreate,
    db: Session = Depends(get_db),
):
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
        raise HTTPException(
            status_code=500,
            detail="Unable to save farmer query.",
        )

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


# ----------------------------------
# GET FARMER QUERY HISTORY
# ----------------------------------

@app.get("/queries", response_model=list[FarmerQueryResponse])
def get_queries(
    db: Session = Depends(get_db),
):
    queries = (
        db.query(FarmerQuery)
        .order_by(FarmerQuery.id.desc())
        .all()
    )
    return queries


# ----------------------------------
# CROP IMAGE UPLOAD
# ----------------------------------

@app.post("/upload-image")
async def upload_crop_image(
    file: UploadFile = File(...),
):
    try:
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, PNG and WEBP images are allowed.",
            )

        # Read in bounded chunks to avoid loading oversized files into memory
        chunks = []
        total_size = 0
        chunk_size = 1024 * 1024

        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > MAX_IMAGE_BYTES:
                raise HTTPException(
                    status_code=400,
                    detail="Image must be smaller than 5 MB.",
                )
            chunks.append(chunk)

        image_data = b"".join(chunks)

        if not image_data:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image file is empty.",
            )

        try:
            with Image.open(BytesIO(image_data)) as image:
                detected_format = image.format
                image.verify()
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Invalid image file.",
            )

        if detected_format not in ALLOWED_IMAGE_FORMATS:
            raise HTTPException(
                status_code=400,
                detail="Only valid JPG, PNG and WEBP images are allowed.",
            )

        extension = ALLOWED_IMAGE_FORMATS[detected_format]
        filename = f"{uuid.uuid4().hex}{extension}"
        file_path = UPLOAD_DIR / filename
        file_path.write_bytes(image_data)

        return {
            "status": "success",
            "message": "Crop image uploaded successfully!",
            "filename": filename,
        }
    finally:
        await file.close()


# ----------------------------------
# WEATHER API - OPEN-METEO
# ----------------------------------

def build_weather_flags(temperature, humidity, precipitation, wind_speed):
    """Return structured advisory flags so the frontend can localize tips."""
    flags = []
    if humidity is not None and humidity >= 80:
        flags.append("high_humidity")
    if temperature is not None and temperature >= 35:
        flags.append("high_temperature")
    if precipitation is not None and precipitation > 0:
        flags.append("rain")
    if wind_speed is not None and wind_speed >= 20:
        flags.append("high_wind")
    return flags


def fetch_weather(location):
    geocoding_url = (
        "https://geocoding-api.open-meteo.com/v1/search?"
        + urlencode({
            "name": location,
            "count": 1,
            "language": "en",
            "countryCode": "IN",
        })
    )

    with urlopen(geocoding_url, timeout=15) as response:
        location_data = json.loads(response.read().decode())

    if not location_data.get("results"):
        raise HTTPException(
            status_code=404,
            detail="Location not found. Please enter a valid Indian city or village.",
        )

    place = location_data["results"][0]
    latitude = place["latitude"]
    longitude = place["longitude"]

    weather_url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urlencode({
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "timezone": "auto",
        })
    )

    with urlopen(weather_url, timeout=15) as response:
        weather_data = json.loads(response.read().decode())

    current = weather_data.get("current", {})
    units = weather_data.get("current_units", {})

    temperature = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    precipitation = current.get("precipitation")
    wind_speed = current.get("wind_speed_10m")

    return {
        "status": "success",
        "location": place["name"],
        "state": place.get("admin1", "Unknown"),
        "country": place.get("country", "India"),
        "temperature": temperature,
        "temperature_unit": units.get("temperature_2m", "°C"),
        "humidity": humidity,
        "humidity_unit": units.get("relative_humidity_2m", "%"),
        "precipitation": precipitation,
        "precipitation_unit": units.get("precipitation", "mm"),
        "wind_speed": wind_speed,
        "wind_speed_unit": units.get("wind_speed_10m", "km/h"),
        "weather_code": current.get("weather_code"),
        "weather_time": current.get("time"),
        "advisory_flags": build_weather_flags(
            temperature, humidity, precipitation, wind_speed
        ),
    }


@app.get("/weather")
async def get_weather(
    location: str = Query(
        ...,
        min_length=2,
        max_length=100,
    )
):
    try:
        result = await asyncio.to_thread(fetch_weather, location)
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve weather information. Please try again.",
        )
