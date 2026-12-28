"""SQLite storage for profiles, plans, sessions, voice turns, and evaluation logs."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "formcoach.db"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    names = {row[1] for row in rows}
    if column not in names:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                session_id TEXT PRIMARY KEY,
                name TEXT,
                goal TEXT,
                level TEXT,
                place TEXT,
                days_per_week INTEGER,
                language TEXT,
                reminder_time TEXT DEFAULT '20:00',
                created_at TEXT,
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                weekday TEXT,
                day_number INTEGER,
                fire_at TEXT,
                title TEXT,
                body TEXT,
                plan_text TEXT,
                place TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                muscle TEXT,
                plan_text TEXT,
                language TEXT,
                level TEXT,
                place TEXT,
                source TEXT,
                is_current INTEGER DEFAULT 1,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                exercise TEXT,
                total_reps INTEGER,
                clean_reps INTEGER,
                form_score REAL,
                faults_json TEXT,
                cues_json TEXT,
                summary TEXT,
                model_label TEXT,
                rule_label TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS voice_turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                transcript TEXT,
                reply TEXT,
                language TEXT,
                intent TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS evaluation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric TEXT,
                value REAL,
                details_json TEXT,
                created_at TEXT
            );
            """
        )
        _ensure_column(conn, "profiles", "reminder_time", "TEXT DEFAULT '20:00'")


def upsert_profile(session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    current = get_profile(session_id) or {
        "session_id": session_id,
        "name": "",
        "goal": "general fitness",
        "level": "beginner",
        "place": "home",
        "days_per_week": 3,
        "language": "ur",
        "reminder_time": "20:00",
    }
    current.update({key: value for key, value in payload.items() if value not in (None, "")})
    now = _now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO profiles (session_id, name, goal, level, place, days_per_week, language, reminder_time, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                name=excluded.name,
                goal=excluded.goal,
                level=excluded.level,
                place=excluded.place,
                days_per_week=excluded.days_per_week,
                language=excluded.language,
                reminder_time=excluded.reminder_time,
                updated_at=excluded.updated_at
            """,
            (
                session_id,
                current.get("name") or "",
                current.get("goal") or "general fitness",
                current.get("level") or "beginner",
                current.get("place") or "home",
                int(current.get("days_per_week") or 3),
                current.get("language") or "ur",
                current.get("reminder_time") or "20:00",
                now,
                now,
            ),
        )
    return get_profile(session_id) or current


def get_profile(session_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM profiles WHERE session_id = ?", (session_id,)).fetchone()
    return dict(row) if row else None


def save_plan(
    session_id: str,
    muscle: str,
    plan_text: str,
    language: str,
    level: str,
    place: str,
    source: str,
) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE plans SET is_current = 0 WHERE session_id = ? AND muscle = ?",
            (session_id, muscle),
        )
        conn.execute(
            """
            INSERT INTO plans (session_id, muscle, plan_text, language, level, place, source, is_current, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (session_id, muscle, plan_text, language, level, place, source, _now()),
        )


def get_current_plan(session_id: str, muscle: str | None = None) -> dict[str, Any] | None:
    query = "SELECT * FROM plans WHERE session_id = ? AND is_current = 1"
    params: list[Any] = [session_id]
    if muscle:
        query += " AND muscle = ?"
        params.append(muscle)
    query += " ORDER BY id DESC LIMIT 1"
    with connect() as conn:
        row = conn.execute(query, params).fetchone()
    return dict(row) if row else None


def save_session(payload: dict[str, Any]) -> int:
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO sessions (
                session_id, exercise, total_reps, clean_reps, form_score,
                faults_json, cues_json, summary, model_label, rule_label, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["session_id"],
                payload["exercise"],
                int(payload.get("total_reps") or 0),
                int(payload.get("clean_reps") or 0),
                float(payload.get("form_score") or 0),
                json.dumps(payload.get("faults") or []),
                json.dumps(payload.get("cues") or []),
                payload.get("summary") or "",
                payload.get("model_label") or "",
                payload.get("rule_label") or "",
                _now(),
            ),
        )
        return int(cursor.lastrowid)


def get_sessions(session_id: str, limit: int = 20) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["faults"] = json.loads(item.pop("faults_json") or "[]")
        item["cues"] = json.loads(item.pop("cues_json") or "[]")
        results.append(item)
    return results


def latest_session(session_id: str) -> dict[str, Any] | None:
    sessions = get_sessions(session_id, limit=1)
    return sessions[0] if sessions else None


def log_voice_turn(session_id: str, transcript: str, reply: str, language: str, intent: str) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO voice_turns (session_id, transcript, reply, language, intent, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, transcript, reply, language, intent, _now()),
        )


def get_voice_turns(session_id: str, limit: int = 20) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM voice_turns WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def save_eval_metric(metric: str, value: float, details: dict[str, Any] | None = None) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO evaluation_logs (metric, value, details_json, created_at) VALUES (?, ?, ?, ?)",
            (metric, float(value), json.dumps(details or {}), _now()),
        )


def replace_reminders(session_id: str, reminders: list[dict[str, Any]]) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM reminders WHERE session_id = ?", (session_id,))
        for item in reminders:
            conn.execute(
                """
                INSERT INTO reminders (
                    session_id, weekday, day_number, fire_at, title, body, plan_text, place, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    item.get("weekday") or "",
                    int(item.get("day_number") or 0),
                    item.get("fire_at") or "",
                    item.get("title") or "FormCoach PK",
                    item.get("body") or "",
                    item.get("plan_text") or "",
                    item.get("place") or "",
                    _now(),
                ),
            )


def get_reminders(session_id: str) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM reminders WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def latest_eval() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT metric, value, details_json, created_at
            FROM evaluation_logs
            WHERE id IN (SELECT MAX(id) FROM evaluation_logs GROUP BY metric)
            ORDER BY metric
            """
        ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["details"] = json.loads(item.pop("details_json") or "{}")
        results.append(item)
    return results


init_db()
