"""Optional Google Gemini adapter (activates only when GEMINI_API_KEY is configured in .env)."""

import asyncio
import json
from typing import Any, Dict, List
from urllib.request import Request, urlopen

from backend.config import GEMINI_API_KEY, GEMINI_MODEL


def is_gemini_configured() -> bool:
    return bool(GEMINI_API_KEY)


def _call_gemini_text_sync(prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 700},
    }
    req = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Empty Gemini response")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts).strip()


async def generate_gemini_advice(
    message: str,
    response_language: str,
    context: Dict[str, Any],
    history: List[Dict[str, str]],
) -> str:
    lang_name = {"en": "English", "te": "Telugu (native script)", "hi": "Hindi (Devanagari script)"}.get(
        response_language, "English"
    )
    recent = "\n".join(f"{m['role']}: {m['content']}" for m in history[-4:])
    prompt = (
        f"You are Crop Doctor, a careful agriculture assistant for Indian farmers.\n"
        f"Reply clearly in {lang_name}. Never claim a confirmed diagnosis from text alone, "
        f"never invent pesticide dosages, and advise checking CIB&RC labels or a local KVK/RSK officer.\n"
        f"Known context: {json.dumps(context, ensure_ascii=False)}\n"
        f"Recent conversation:\n{recent}\n"
        f"Farmer message: {message}\n"
        f"Give concise, helpful bullet points."
    )
    return await asyncio.to_thread(_call_gemini_text_sync, prompt)
