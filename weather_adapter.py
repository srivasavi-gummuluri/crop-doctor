"""Live weather adapter (Open-Meteo primary + MET Norway fallback) with EN/TE/HI risk alerts."""

import asyncio
import json
from collections import defaultdict
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend.config import OPEN_METEO_ENABLED

WMO_WEATHER_MAP = {
    0: ("Clear sky", "నిర్మలమైన ఆకాశం", "साफ आसमान"),
    1: ("Mainly clear", "ఎక్కువగా నిర్మలంగా ఉంది", "मुख्यतः साफ"),
    2: ("Partly cloudy", "కొంత మేఘావృతం", "आंशिक रूप से बादल"),
    3: ("Overcast", "మేఘావృతం", "घने बादल"),
    45: ("Foggy", "మంచు / పొగమంచు", "कोहरा"),
    48: ("Dense fog", "దట్టమైన మంచు", "घना कोहरा"),
    51: ("Light drizzle", "తేలికపాటి జల్లులు", "हल्की बूंदाबांदी"),
    53: ("Moderate drizzle", "జల్లులు", "मध्यम बूंदाबांदी"),
    55: ("Dense drizzle", "భారీ జల్లులు", "घनी बूंदाबांदी"),
    61: ("Light rain", "తేలికపాటి వర్షం", "हल्की बारिश"),
    63: ("Moderate rain", "మధ్యస్థ వర్షం", "मध्यम बारिश"),
    65: ("Heavy rain", "భారీ వర్షం", "भारी बारिश"),
    80: ("Rain showers", "అక్కడక్కడా జల్లులు", "बारिश की बौछारें"),
    81: ("Moderate showers", "మధ్యస్థ జల్లులు", "मध्यम बौछारें"),
    82: ("Heavy showers", "అతి భారీ జల్లులు", "तेज़ बौछारें"),
    95: ("Thunderstorm", "ఉరుములతో కూడిన వర్షం", "गरज के साथ बारिश"),
    96: ("Thunderstorm with hail", "ఉరుములు & వడగండ్ల వాన", "ओलावृष्टि के साथ आंधी"),
}

MET_SYMBOL_MAP = {
    "clearsky": ("Clear sky", "నిర్మలమైన ఆకాశం", "साफ आसमान"),
    "fair": ("Mostly clear", "ఎక్కువగా నిర్మలంగా ఉంది", "अधिकांशतः साफ"),
    "partlycloudy": ("Partly cloudy", "కొంత మేఘావృతం", "आंशिक बादल"),
    "cloudy": ("Cloudy", "మేఘావృతం", "बादल"),
    "fog": ("Foggy", "మంచు / పొగమంచు", "कोहरा"),
    "lightrain": ("Light rain", "తేలికపాటి వర్షం", "हल्की बारिश"),
    "rain": ("Rain", "వర్షం", "बारिश"),
    "heavyrain": ("Heavy rain", "భారీ వర్షం", "भारी बारिश"),
    "thunder": ("Thunderstorm", "ఉరుములతో కూడిన వర్షం", "गरज के साथ बारिश"),
}


class WeatherUnavailableError(RuntimeError):
    pass


def _num(val: Any, decimals: Optional[int] = None) -> Optional[float]:
    if val is None:
        return None
    try:
        n = float(val)
        return round(n, decimals) if decimals is not None else n
    except (TypeError, ValueError):
        return None


def _http_get_json(url: str, timeout: int = 12) -> Dict[str, Any]:
    req = Request(url, headers={"User-Agent": "CropDoctorApp/2.0"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_risk_alerts(
    temp: Optional[float],
    humidity: Optional[float],
    rain_prob: Optional[float],
    rain_mm: Optional[float],
    wind: Optional[float],
    crop: str = "",
) -> List[Dict[str, str]]:
    alerts: List[Dict[str, str]] = []

    if humidity is not None and temp is not None and humidity >= 78 and (18 <= temp <= 32):
        is_high = (rain_prob is not None and rain_prob >= 55) or (rain_mm is not None and rain_mm >= 2)
        alerts.append({
            "level": "high" if is_high else "moderate",
            "title_en": "Elevated Fungal / Leaf Spot Risk",
            "title_te": "ఫంగస్ / ఆకు మచ్చ తెగుళ్ళ ప్రమాద సూచన",
            "title_hi": "फफूंद / पत्ता दाग रोग का अधिक जोखिम",
            "body_en": "High humidity with mild temperatures can favor fungal leaf spots or blast. Scout fields and avoid excess urea.",
            "body_te": "గాలిలో తేమ ఎక్కువగా ఉండటం వల్ల ఆకు మచ్చ లేదా అగ్గి తెగులు వచ్చే అవకాశం పెరగొచ్చు. పొలాన్ని పరిశీలించి అధిక యూరియా నివారించండి.",
            "body_hi": "अधिक नमी और मध्यम तापमान में फफूंद दाग या झुलसा रोग बढ़ सकता है। खेत की जांच करें और अधिक यूरिया से बचें।",
            "crop_hint": crop or "Paddy, Chilli, Tomato, Groundnut",
        })

    if (rain_prob is not None and rain_prob >= 60) or (rain_mm is not None and rain_mm >= 2):
        alerts.append({
            "level": "moderate",
            "title_en": "Rain Advisory — Drainage & Spray Timing",
            "title_te": "వర్షం హెచ్చరిక — డ్రైనేజీ & పిచికారీ సూచన",
            "title_hi": "बारिश चेतावनी — जल निकासी और छिड़काव समय",
            "body_en": "Rain is likely; delay pesticide/fungicide spraying so it isn't washed off, and clear drainage channels.",
            "body_te": "వర్షం పడే అవకాశం ఉన్నందున మందు పిచికారీ వాయిదా వేయండి. నీరు నిల్వ ఉండకుండా డ్రైనేజీ కాలువలు శుభ్రం చేయండి.",
            "body_hi": "बारिश की संभावना है; दवा बहने से बचाने के लिए छिड़काव टालें और जल निकासी नालियां साफ रखें।",
            "crop_hint": crop or "All crops",
        })

    if temp is not None and temp >= 35:
        alerts.append({
            "level": "moderate",
            "title_en": "High Temperature — Watch for Stress & Sucking Pests",
            "title_te": "అధిక ఉష్ణోగ్రత — నీటి ఎద్దడి & పురుగుల పరిశీలన",
            "title_hi": "अधिक तापमान — सूखे तनाव और रस चूसक कीटों पर नज़र",
            "body_en": "Hot weather increases leaf drying and may encourage thrips/mites. Check soil moisture and leaf undersides.",
            "body_te": "ఎండ ఎక్కువగా ఉన్నప్పుడు ఆకులు ఎండిపోయి తామర పురుగులు, నల్లి పెరిగే అవకాశం ఉంటుంది. నేల తేమను సరిచూడండి.",
            "body_hi": "तेज़ गर्मी से पत्ते सूख सकते हैं और थ्रिप्स/माइट्स बढ़ सकते हैं। मिट्टी की नमी और पत्तों के नीचे जांचें।",
            "crop_hint": crop or "Chilli, Cotton, Tomato",
        })

    if wind is not None and wind >= 20:
        alerts.append({
            "level": "moderate",
            "title_en": "High Wind Advisory",
            "title_te": "బలమైన గాలి సూచన",
            "title_hi": "तेज़ हवा की चेतावनी",
            "body_en": "Avoid spraying during strong winds to prevent chemical drift onto nearby fields.",
            "body_te": "గాలి వేగం ఎక్కువగా ఉన్నప్పుడు మందు పిచికారీ చేయకండి — మందు పక్క పొలాలకు వెళ్ళే ప్రమాదం ఉంది.",
            "body_hi": "तेज़ हवा में दवा न छिड़कें ताकि रसायन आसपास के खेतों में न उड़े।",
            "crop_hint": crop or "All crops",
        })

    if not alerts and (temp is not None or humidity is not None):
        alerts.append({
            "level": "low",
            "title_en": "Favorable Conditions",
            "title_te": "సాధారణ వాతావరణం",
            "title_hi": "अनुकूल मौसम",
            "body_en": "Current weather looks calm. Continue routine weekly field scouting.",
            "body_te": "ప్రస్తుత వాతావరణం సాధారణంగా ఉంది. వారానికోసారి పొలాన్ని పరిశీలిస్తూ సాధారణ సంరక్షణ కొనసాగించండి.",
            "body_hi": "वर्तमान मौसम सामान्य है। सप्ताह में एक बार खेत का नियमित निरीक्षण जारी रखें।",
            "crop_hint": crop or "All crops",
        })
    return alerts


def _geocode_city(location_name: str) -> Dict[str, Any]:
    url = "https://geocoding-api.open-meteo.com/v1/search?" + urlencode({
        "name": location_name,
        "count": 1,
        "language": "en",
        "countryCode": "IN",
    })
    data = _http_get_json(url)
    results = data.get("results") or []
    if not results:
        raise WeatherUnavailableError("Location not found. Please enter a valid Indian city or village.")
    return results[0]


def _fetch_open_meteo_sync(lat: float, lon: float, name_en: str, name_te: str, name_hi: str, crop: str = "") -> Dict[str, Any]:
    url = "https://api.open-meteo.com/v1/forecast?" + urlencode({
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum",
        "timezone": "Asia/Kolkata",
        "forecast_days": 5,
    })
    data = _http_get_json(url)
    cur = data.get("current") or {}
    daily = data.get("daily") or {}
    if not cur:
        raise WeatherUnavailableError("Open-Meteo returned empty weather.")

    wc = cur.get("weather_code")
    c_en, c_te, c_hi = WMO_WEATHER_MAP.get(int(wc), ("Current conditions", "వాతావరణ వివరాలు", "वर्तमान मौसम")) if wc is not None else ("Current conditions", "వాతావరణ వివరాలు", "वर्तमान मौसम")

    temp = _num(cur.get("temperature_2m"), 1)
    humidity = _num(cur.get("relative_humidity_2m"), 0)
    wind = _num(cur.get("wind_speed_10m"), 1)
    rain_mm = _num(cur.get("precipitation"), 1)
    rprobs = daily.get("precipitation_probability_max") or []
    today_prob = _num(rprobs[0], 0) if rprobs else None

    forecast = []
    times = daily.get("time") or []
    tmax_l = daily.get("temperature_2m_max") or []
    tmin_l = daily.get("temperature_2m_min") or []
    rsum_l = daily.get("precipitation_sum") or []
    dc_l = daily.get("weather_code") or []

    for i in range(min(5, len(times))):
        dc = dc_l[i] if i < len(dc_l) else None
        de, dt, dh = WMO_WEATHER_MAP.get(int(dc), ("", "", "")) if dc is not None else ("", "", "")
        forecast.append({
            "date": times[i],
            "temp_max": _num(tmax_l[i], 1) if i < len(tmax_l) else None,
            "temp_min": _num(tmin_l[i], 1) if i < len(tmin_l) else None,
            "rain_prob": _num(rprobs[i], 0) if i < len(rprobs) else None,
            "rain_mm": _num(rsum_l[i], 1) if i < len(rsum_l) else None,
            "condition_en": de,
            "condition_te": dt,
            "condition_hi": dh,
        })

    alerts = compute_risk_alerts(temp, humidity, today_prob, rain_mm, wind, crop)
    advisory_flags = []
    if humidity is not None and humidity >= 80:
        advisory_flags.append("high_humidity")
    if temp is not None and temp >= 35:
        advisory_flags.append("high_temperature")
    if rain_mm is not None and rain_mm > 0:
        advisory_flags.append("rain")
    if wind is not None and wind >= 20:
        advisory_flags.append("high_wind")

    return {
        "status": "success",
        "source": "open-meteo-live",
        "is_live": True,
        "fetched_at": cur.get("time"),
        "latitude": data.get("latitude", lat),
        "longitude": data.get("longitude", lon),
        "location": name_en,
        "district_en": name_en,
        "district_te": name_te,
        "district_hi": name_hi,
        "temperature": temp,
        "humidity": humidity,
        "precipitation": rain_mm,
        "wind_speed": wind,
        "weather_time": cur.get("time"),
        "advisory_flags": advisory_flags,
        "current": {
            "temp_c": temp,
            "humidity": humidity,
            "wind_kmh": wind,
            "rain_mm": rain_mm,
            "rain_prob": today_prob,
            "condition_en": c_en,
            "condition_te": c_te,
            "condition_hi": c_hi,
        },
        "forecast": forecast,
        "risk_alerts": alerts,
    }


def _fetch_met_norway_sync(lat: float, lon: float, name_en: str, name_te: str, name_hi: str, crop: str = "") -> Dict[str, Any]:
    url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat:.4f}&lon={lon:.4f}"
    data = _http_get_json(url)
    series = (data.get("properties") or {}).get("timeseries") or []
    if not series:
        raise WeatherUnavailableError("MET Norway returned empty forecast.")

    first = series[0]
    details = (first.get("data") or {}).get("instant", {}).get("details") or {}
    next1h = (first.get("data") or {}).get("next_1_hours") or (first.get("data") or {}).get("next_6_hours") or {}
    sym = ((next1h.get("summary") or {}).get("symbol_code") or "").split("_")[0].lower()
    c_en, c_te, c_hi = MET_SYMBOL_MAP.get(sym, ("Current conditions", "వాతావరణ వివరాలు", "वर्तमान मौसम"))

    temp = _num(details.get("air_temperature"), 1)
    humidity = _num(details.get("relative_humidity"), 0)
    wind_ms = _num(details.get("wind_speed"))
    wind_kmh = round(wind_ms * 3.6, 1) if wind_ms is not None else None
    rain_mm = _num((next1h.get("details") or {}).get("precipitation_amount"), 1)

    by_day: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"temps": [], "rain": 0.0, "sym": ""})
    for entry in series:
        day = entry.get("time", "")[:10]
        if len(day) < 10:
            continue
        det = (entry.get("data") or {}).get("instant", {}).get("details") or {}
        tv = _num(det.get("air_temperature"))
        if tv is not None:
            by_day[day]["temps"].append(tv)
        nxt = (entry.get("data") or {}).get("next_6_hours") or (entry.get("data") or {}).get("next_1_hours") or {}
        ra = _num((nxt.get("details") or {}).get("precipitation_amount"))
        if ra is not None:
            by_day[day]["rain"] += ra
        if not by_day[day]["sym"] and (nxt.get("summary") or {}).get("symbol_code"):
            by_day[day]["sym"] = nxt["summary"]["symbol_code"].split("_")[0].lower()

    forecast = []
    for day in sorted(by_day.keys())[:5]:
        info = by_day[day]
        if not info["temps"]:
            continue
        de, dt, dh = MET_SYMBOL_MAP.get(info["sym"], ("", "", ""))
        forecast.append({
            "date": day,
            "temp_max": round(max(info["temps"]), 1),
            "temp_min": round(min(info["temps"]), 1),
            "rain_prob": None,
            "rain_mm": round(info["rain"], 1),
            "condition_en": de,
            "condition_te": dt,
            "condition_hi": dh,
        })

    alerts = compute_risk_alerts(temp, humidity, None, rain_mm, wind_kmh, crop)
    return {
        "status": "success",
        "source": "met-norway-live",
        "is_live": True,
        "fetched_at": first.get("time"),
        "latitude": lat,
        "longitude": lon,
        "location": name_en,
        "district_en": name_en,
        "district_te": name_te,
        "district_hi": name_hi,
        "temperature": temp,
        "humidity": humidity,
        "precipitation": rain_mm,
        "wind_speed": wind_kmh,
        "weather_time": first.get("time"),
        "advisory_flags": [],
        "current": {
            "temp_c": temp,
            "humidity": humidity,
            "wind_kmh": wind_kmh,
            "rain_mm": rain_mm,
            "rain_prob": None,
            "condition_en": c_en,
            "condition_te": c_te,
            "condition_hi": c_hi,
        },
        "forecast": forecast,
        "risk_alerts": alerts,
    }


async def get_weather_and_risks(
    lat: float,
    lon: float,
    name_en: str,
    name_te: str,
    name_hi: str,
    crop: str = "",
) -> Dict[str, Any]:
    if not OPEN_METEO_ENABLED:
        raise WeatherUnavailableError("Live weather service is disabled.")

    try:
        return await asyncio.to_thread(_fetch_open_meteo_sync, lat, lon, name_en, name_te, name_hi, crop)
    except Exception:
        pass

    try:
        return await asyncio.to_thread(_fetch_met_norway_sync, lat, lon, name_en, name_te, name_hi, crop)
    except Exception as exc:
        raise WeatherUnavailableError(f"All live weather providers failed: {type(exc).__name__}") from exc


async def geocode_indian_location(name: str) -> Dict[str, Any]:
    return await asyncio.to_thread(_geocode_city, name)
