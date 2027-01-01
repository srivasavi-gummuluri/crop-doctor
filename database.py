"""Persistent SQLite storage preserving legacy farmer_queries while adding full Crop Doctor tables."""

import json
import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import DATABASE_PATH

# Legacy SQLAlchemy setup (keeps farmer_queries 100% intact)
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Rich Crop Doctor SQLite helpers
def get_conn() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_app_db() -> None:
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            crop_id TEXT,
            crop_name_te TEXT,
            crop_name_hi TEXT,
            crop_name_en TEXT,
            plant_part TEXT,
            disease_name_te TEXT,
            disease_name_hi TEXT,
            disease_name_en TEXT,
            confidence REAL,
            severity TEXT,
            district TEXT,
            is_demo INTEGER DEFAULT 0,
            image_data_url TEXT,
            farmer_notes TEXT,
            report_json TEXT NOT NULL,
            conversation_id TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            context_json TEXT DEFAULT '{}'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            original_text TEXT,
            corrected_text TEXT,
            content_en TEXT,
            content_te TEXT,
            content_hi TEXT,
            meta_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY,
            report_id TEXT,
            title_te TEXT NOT NULL,
            title_hi TEXT,
            title_en TEXT,
            due_date TEXT NOT NULL,
            notes_te TEXT,
            completed INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS timeline_events (
            id TEXT PRIMARY KEY,
            crop_name_te TEXT,
            crop_name_hi TEXT,
            crop_name_en TEXT,
            event_type TEXT NOT NULL,
            title_te TEXT NOT NULL,
            title_hi TEXT,
            title_en TEXT,
            details_te TEXT,
            severity TEXT,
            report_id TEXT,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expert_requests (
            id TEXT PRIMARY KEY,
            report_id TEXT,
            farmer_name TEXT,
            phone TEXT,
            district TEXT,
            crop_name TEXT,
            urgency TEXT,
            question TEXT NOT NULL,
            status TEXT DEFAULT 'submitted',
            created_at TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def save_report(
    report: Dict[str, Any],
    image_data_url: str = "",
    farmer_notes: str = "",
    district: str = "",
    conversation_id: Optional[str] = None,
) -> Dict[str, Any]:
    conn = get_conn()
    rid = report.get("id") or str(uuid.uuid4())
    ts = datetime.now().isoformat(timespec="seconds")
    report["id"] = rid
    report["created_at"] = ts

    conn.execute(
        """
        INSERT INTO reports (
            id, created_at, crop_id, crop_name_te, crop_name_hi, crop_name_en,
            plant_part, disease_name_te, disease_name_hi, disease_name_en,
            confidence, severity, district, is_demo, image_data_url,
            farmer_notes, report_json, conversation_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            rid,
            ts,
            report.get("crop_id", ""),
            report.get("crop_name_te", ""),
            report.get("crop_name_hi", ""),
            report.get("crop_name_en", ""),
            report.get("plant_part", ""),
            report.get("disease_name_te", ""),
            report.get("disease_name_hi", ""),
            report.get("disease_name_en", ""),
            float(report.get("confidence", 0.0)),
            report.get("severity", "low"),
            district,
            1 if report.get("is_demo") else 0,
            image_data_url,
            farmer_notes,
            json.dumps(report, ensure_ascii=False),
            conversation_id,
        ),
    )

    conn.execute(
        """
        INSERT INTO timeline_events (
            id, crop_name_te, crop_name_hi, crop_name_en, event_type,
            title_te, title_hi, title_en, details_te, severity, report_id, created_at
        )
        VALUES (?, ?, ?, ?, 'analysis', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            report.get("crop_name_te", ""),
            report.get("crop_name_hi", ""),
            report.get("crop_name_en", ""),
            report.get("disease_name_te", ""),
            report.get("disease_name_hi", ""),
            report.get("disease_name_en", ""),
            farmer_notes or report.get("severity_explanation_en", ""),
            report.get("severity", "low"),
            rid,
            ts,
        ),
    )
    conn.commit()
    conn.close()
    return {
        **report,
        "image_data_url": image_data_url,
        "farmer_notes": farmer_notes,
        "district": district,
    }


def list_reports(search: str = "", limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_conn()
    if search.strip():
        like = f"%{search.strip()}%"
        rows = conn.execute(
            """
            SELECT * FROM reports
            WHERE crop_name_te LIKE ? OR crop_name_hi LIKE ? OR crop_name_en LIKE ?
               OR disease_name_te LIKE ? OR disease_name_hi LIKE ? OR disease_name_en LIKE ?
               OR farmer_notes LIKE ? OR district LIKE ?
            ORDER BY created_at DESC LIMIT ?
            """,
            (like, like, like, like, like, like, like, like, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    conn.close()
    result = []
    for row in rows:
        data = json.loads(row["report_json"])
        data["image_data_url"] = row["image_data_url"] or ""
        data["farmer_notes"] = row["farmer_notes"] or ""
        data["district"] = row["district"] or ""
        data["created_at"] = row["created_at"]
        data["is_demo"] = bool(row["is_demo"])
        result.append(data)
    return result


def get_report(report_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if not row:
        return None
    data = json.loads(row["report_json"])
    data["image_data_url"] = row["image_data_url"] or ""
    data["farmer_notes"] = row["farmer_notes"] or ""
    data["district"] = row["district"] or ""
    data["created_at"] = row["created_at"]
    data["is_demo"] = bool(row["is_demo"])
    return data


def delete_report(report_id: str) -> bool:
    conn = get_conn()
    cur = conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def get_or_create_conversation(conv_id: Optional[str] = None) -> Dict[str, Any]:
    conn = get_conn()
    now = datetime.now().isoformat(timespec="seconds")
    if conv_id:
        row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        if row:
            msgs = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conv_id,),
            ).fetchall()
            conn.close()
            return {
                "id": row["id"],
                "context": json.loads(row["context_json"] or "{}"),
                "messages": [dict(m) for m in msgs],
            }
    new_id = conv_id or str(uuid.uuid4())
    conn.execute(
        "INSERT INTO conversations (id, created_at, updated_at, context_json) VALUES (?, ?, ?, '{}')",
        (new_id, now, now),
    )
    conn.commit()
    conn.close()
    return {"id": new_id, "context": {}, "messages": []}


def save_chat_turn(
    conv_id: str,
    user_original: str,
    user_corrected: str,
    assistant_en: str,
    assistant_te: str,
    assistant_hi: str,
    meta: Dict[str, Any],
    updated_context: Dict[str, Any],
) -> None:
    conn = get_conn()
    now = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        "UPDATE conversations SET updated_at = ?, context_json = ? WHERE id = ?",
        (now, json.dumps(updated_context, ensure_ascii=False), conv_id),
    )
    conn.execute(
        """
        INSERT INTO messages (
            id, conversation_id, role, original_text, corrected_text,
            content_en, content_te, content_hi, meta_json, created_at
        )
        VALUES (?, ?, 'user', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            conv_id,
            user_original,
            user_corrected,
            user_corrected,
            user_corrected,
            user_corrected,
            json.dumps(meta, ensure_ascii=False),
            now,
        ),
    )
    if assistant_en or assistant_te or assistant_hi:
        now2 = (datetime.now() + timedelta(milliseconds=10)).isoformat(timespec="seconds")
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role, original_text, corrected_text,
                content_en, content_te, content_hi, meta_json, created_at
            )
            VALUES (?, ?, 'assistant', '', '', ?, ?, ?, '{}', ?)
            """,
            (
                str(uuid.uuid4()),
                conv_id,
                assistant_en,
                assistant_te,
                assistant_hi,
                now2,
            ),
        )
    conn.commit()
    conn.close()
