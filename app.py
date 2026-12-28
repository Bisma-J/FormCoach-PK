"""FastAPI backend for FormCoach PK: voice, chat, camera scoring, and progress."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db
import tools
from agent import answer, list_muscles, run_agent
from vision.predict import score_rep
from vision.train import METRICS_PATH, train

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

app = FastAPI(title="FormCoach PK")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
db.init_db()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str = "default"
    language: str | None = None
    source: str = "chat"


class ProfileRequest(BaseModel):
    session_id: str = "default"
    name: str | None = None
    goal: str | None = None
    level: str | None = None
    place: str | None = None
    days_per_week: int | None = None
    language: str | None = None
    reminder_time: str | None = None


class RepRequest(BaseModel):
    session_id: str = "default"
    language: str | None = "ur"
    exercise: str
    min_primary: float
    max_primary: float
    min_secondary: float
    mean_secondary: float | None = None
    knee_cave_ratio: float = 1.0
    lockout_angle: float | None = None
    duration_ms: float = 1800
    hip_high: float = 0


class SessionFinishRequest(BaseModel):
    session_id: str = "default"
    language: str | None = "ur"
    exercise: str
    total_reps: int = 0
    clean_reps: int = 0
    form_score: float = 0
    faults: list[str] = Field(default_factory=list)
    cues: list[str] = Field(default_factory=list)
    model_label: str = ""
    rule_label: str = ""


@app.get("/")
def home() -> FileResponse:
    return FileResponse(
        STATIC / "index.html",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(STATIC / "manifest.json", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(STATIC / "sw.js", media_type="application/javascript")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "FormCoach PK"}


@app.get("/api/muscles")
def muscles() -> dict:
    return {"muscles": list_muscles()}


@app.get("/api/profile")
def read_profile(session_id: str = "default") -> dict[str, Any]:
    from schedule import build_week_schedule

    profile = tools.get_profile(session_id)
    plan = db.get_current_plan(session_id, "weekly") or db.get_current_plan(session_id)
    schedule = build_week_schedule(session_id) if db.get_profile(session_id) else None
    return {
        "profile": profile,
        "plan": plan,
        "schedule": schedule,
        "reminders": db.get_reminders(session_id),
    }


@app.post("/api/profile")
def write_profile(payload: ProfileRequest) -> dict[str, Any]:
    profile = db.upsert_profile(payload.session_id, payload.model_dump())
    starter = tools.build_starter_plan(payload.session_id)
    runtime = starter.get("runtime_text") or starter["plan_text"]
    return {
        "profile": profile,
        "plan": runtime,
        "full_plan": starter["plan_text"],
        "schedule": starter.get("schedule"),
        "reminders": starter.get("reminders") or [],
        "speak": runtime.split("\n")[0],
    }


@app.get("/api/schedule")
def read_schedule(session_id: str = "default") -> dict[str, Any]:
    from schedule import build_week_schedule

    return {
        "schedule": build_week_schedule(session_id),
        "reminders": db.get_reminders(session_id),
    }


@app.post("/api/chat")
def chat(payload: ChatRequest) -> dict:
    source = "voice" if payload.source == "voice" else "chat"
    if source == "voice":
        return run_agent(payload.message, payload.session_id, payload.language, source="voice")
    return answer(payload.message, payload.session_id, payload.language)


@app.post("/api/voice")
def voice(payload: ChatRequest) -> dict:
    return run_agent(payload.message, payload.session_id, payload.language, source="voice")


@app.post("/api/rep")
def classify_rep(payload: RepRequest) -> dict[str, Any]:
    language = payload.language or "ur"
    return score_rep(payload.model_dump(), language)


@app.post("/api/session/finish")
def finish_session(payload: SessionFinishRequest) -> dict[str, Any]:
    language = payload.language or "ur"
    faults = payload.faults
    if language == "ur":
        summary = (
            f"{payload.exercise} set khatam. Clean reps: {payload.clean_reps}/{payload.total_reps}. "
            f"Form score: {round(payload.form_score)}."
        )
        if faults:
            summary += " Weak point: " + faults[0].replace("_", " ") + "."
        else:
            summary += " Form clean rahi."
    else:
        summary = (
            f"{payload.exercise} set finished. Clean reps: {payload.clean_reps}/{payload.total_reps}. "
            f"Form score: {round(payload.form_score)}."
        )
        if faults:
            summary += " Weak point: " + faults[0].replace("_", " ") + "."
        else:
            summary += " Form stayed clean."

    session_id = db.save_session(
        {
            "session_id": payload.session_id,
            "exercise": payload.exercise,
            "total_reps": payload.total_reps,
            "clean_reps": payload.clean_reps,
            "form_score": payload.form_score,
            "faults": faults,
            "cues": payload.cues,
            "summary": summary,
            "model_label": payload.model_label,
            "rule_label": payload.rule_label,
        }
    )
    next_plan = tools.update_plan_from_form_result(
        payload.session_id,
        {
            "exercise": payload.exercise,
            "faults": faults,
            "form_score": payload.form_score,
        },
        language,
    )
    speak = summary
    if faults:
        speak += " " + ("Agli plan update ho gayi." if language == "ur" else "The next plan was updated.")
    return {
        "session_db_id": session_id,
        "summary": summary,
        "speak": speak,
        "next_plan": next_plan,
        "faults": faults,
    }


@app.get("/api/dashboard")
def dashboard(session_id: str = "default") -> dict[str, Any]:
    sessions = db.get_sessions(session_id, limit=12)
    profile = tools.get_profile(session_id)
    latest = sessions[0] if sessions else None
    plan = db.get_current_plan(session_id)
    avg_score = round(sum(item["form_score"] for item in sessions) / len(sessions), 1) if sessions else None
    weak_points: dict[str, int] = {}
    for item in sessions:
        for fault in item.get("faults") or []:
            weak_points[fault] = weak_points.get(fault, 0) + 1
    return {
        "profile": profile,
        "latest": latest,
        "sessions": sessions,
        "current_plan": plan,
        "average_form_score": avg_score,
        "weak_points": weak_points,
        "voice_turns": db.get_voice_turns(session_id, limit=8),
    }


@app.get("/api/eval")
def eval_metrics() -> dict[str, Any]:
    metrics = {}
    if METRICS_PATH.exists():
        import json

        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return {"model_metrics": metrics, "logs": db.latest_eval()}


@app.post("/api/eval/run")
def run_eval() -> dict[str, Any]:
    from evaluation.run_eval import main as run_evaluation

    report = run_evaluation()
    return report


@app.on_event("startup")
def startup() -> None:
    db.init_db()
    if not METRICS_PATH.exists():
        train()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), reload=False)
