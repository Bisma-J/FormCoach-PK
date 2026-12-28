"""Roman Urdu normalization, language detection, and intent routing."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
KNOWLEDGE_PATH = ROOT / "knowledge" / "muscles.json"

ROMAN_URDU_HINTS = {
    "kaise", "karun", "karoon", "karo", "kya", "mujhe", "chahiye", "batao",
    "bataen", "ghar", "hafte", "dafa", "seena", "peeth", "kandhe", "bazu",
    "tang", "tangen", "pet", "ghutne", "warna", "theek", "sahi", "train",
    "karna", "hai", "hain", "mera", "meri", "apna", "please", "yaar",
    "shuru", "kitni", "hui", "kaisi", "ab", "ruk", "jao", "band",
}

MEDICAL_HINTS = {
    "injury", "injured", "fracture", "surgery", "diagnose", "diagnosis",
    "dard", "pain", "swelling", "soojan", "doctor", "medicine", "dawai",
    "tear", "torn", "numb", "chakkar", "dizziness", "rehab",
}

TRAINING_HINTS = {
    "train", "training", "muscle", "workout", "exercise", "gym", "home",
    "ghar", "chest", "back", "shoulder", "shoulders", "biceps", "triceps",
    "legs", "core", "abs", "squat", "pushup", "push-up", "split", "routine",
    "reps", "sets", "form", "seena", "peeth", "kandhe", "bazu", "tang",
    "tangen", "pet", "kaise", "plan", "start", "shuru",
}

SPELLING_MAP = {
    "karoon": "karun",
    "bataen": "batao",
    "bataein": "batao",
    "chhati": "chest",
    "chati": "chest",
    "seena": "chest",
    "peeth": "back",
    "kandhe": "shoulders",
    "kandha": "shoulders",
    "tangen": "legs",
    "tang": "legs",
    "pet": "core",
    "pushups": "push-up",
    "pushup": "push-up",
    "push up": "push-up",
    "uthak": "squat",
    "baithak": "squat",
    "shuru karo": "start",
    "start karo": "start",
    "ruk jao": "stop",
    "band karo": "stop",
    "kitni reps": "how many reps",
    "kitni rep": "how many reps",
    "form kaisi": "how was form",
    "form kesi": "how was form",
}


def load_knowledge() -> dict[str, Any]:
    return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))


KNOWLEDGE = load_knowledge()
MUSCLES = KNOWLEDGE["muscles"]
SAFETY = KNOWLEDGE["safety"]


def normalize_text(text: str) -> str:
    lowered = text.lower().strip()
    lowered = lowered.replace("?", " ").replace("!", " ").replace(",", " ")
    lowered = re.sub(r"\s+", " ", lowered)
    for source, target in SPELLING_MAP.items():
        lowered = lowered.replace(source, target)
    return lowered.strip()


def detect_language(text: str) -> str:
    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    hits = len(tokens & ROMAN_URDU_HINTS)
    return "ur" if hits >= 2 else "en"


def detect_level(text: str) -> str | None:
    lowered = text.lower()
    if any(word in lowered for word in ["beginner", "naya", "new", "shuru"]):
        return "beginner"
    if any(word in lowered for word in ["intermediate", "advanced", "experience"]):
        return "intermediate"
    return None


def detect_place(text: str) -> str | None:
    lowered = text.lower()
    if any(word in lowered for word in ["home", "ghar", "no gym", "baghair gym", "backpack"]):
        return "home"
    if any(word in lowered for word in ["gym", "barbell", "machine", "cable"]):
        return "gym"
    return None


def detect_days(text: str) -> int | None:
    match = re.search(r"\b([2-6])\s*(din|days|day)\b", text.lower())
    if match:
        return int(match.group(1))
    return None


def detect_muscle(text: str) -> dict[str, Any] | None:
    lowered = normalize_text(text)
    scored: list[tuple[int, dict[str, Any]]] = []
    for muscle in MUSCLES:
        score = 0
        names = list(muscle["names"]) + [muscle["id"], muscle["title_en"].lower()]
        for name in names:
            token = normalize_text(name)
            if re.search(rf"\b{re.escape(token)}\b", lowered):
                score += 2 if " " not in token else 3
        if score:
            scored.append((score, muscle))
    if not scored:
        return None
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1]


def is_medical(text: str) -> bool:
    lowered = text.lower()
    medical_hit = any(hint in lowered for hint in MEDICAL_HINTS)
    symptom_hit = any(
        word in lowered
        for word in ["pain", "dard", "injury", "soojan", "swelling", "torn", "fracture", "chakkar", "numb"]
    )
    return medical_hit and symptom_hit


def is_greeting(text: str) -> bool:
    lowered = normalize_text(text)
    return lowered in {"hi", "hello", "hey", "salam", "assalam", "assalam o alaikum", "aoa"}


def detect_intent(text: str) -> str:
    lowered = normalize_text(text)
    if is_medical(text):
        return "refuse_medical"
    if is_greeting(text):
        return "greeting"
    if re.search(r"\b(stop|ruk|band)\b", lowered):
        return "stop_set"
    if any(phrase in lowered for phrase in ["how many reps", "reps hui", "kitni hui", "rep count"]):
        return "ask_reps"
    if any(phrase in lowered for phrase in ["how was form", "how was my form", "form today", "form kaisi", "aaj meri form", "form score"]):
        return "ask_form"
    if "squat" in lowered and any(word in lowered for word in ["start", "shuru", "begin", "karo"]):
        return "start_squat"
    if "push-up" in lowered and any(word in lowered for word in ["start", "shuru", "begin", "karo"]):
        return "start_pushup"
    if any(word in lowered for word in ["profile", "mera naam", "my goal", "days per week"]):
        return "save_profile"
    if any(word in lowered for word in ["split", "week", "hafte", "routine", "schedule"]):
        return "weekly_split"
    if detect_muscle(text) or any(word in lowered for word in TRAINING_HINTS):
        return "plan"
    return "unknown"


def list_muscles() -> list[dict[str, str]]:
    return [
        {"id": muscle["id"], "title_en": muscle["title_en"], "title_ur": muscle["title_ur"]}
        for muscle in MUSCLES
    ]
