"""Configuration for Crop Doctor backend."""

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent


def _load_env_file(env_path: Path) -> None:
    """Minimal .env loader (no external dependency required)."""
    if not env_path.is_file():
        return
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception:
        pass


_load_env_file(BACKEND_DIR / ".env")
_load_env_file(ROOT_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
OPEN_METEO_ENABLED = os.getenv("OPEN_METEO_ENABLED", "true").strip().lower() == "true"

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(ROOT_DIR / "crop_doctor.db")))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = ROOT_DIR / DATABASE_PATH

UPLOAD_DIR = BACKEND_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

FRONTEND_DIR = ROOT_DIR / "frontend"


def get_active_provider() -> str:
    return "gemini" if GEMINI_API_KEY else "local_4layer"
