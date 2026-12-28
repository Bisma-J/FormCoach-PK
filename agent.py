"""Public agent API used by FastAPI and tests."""

from __future__ import annotations

from typing import Any

from graph import run_agent
from nlp import detect_language, detect_muscle, list_muscles
from retrieval import retrieve


def answer(message: str, session_id: str = "default", language: str | None = None) -> dict[str, Any]:
    return run_agent(message, session_id=session_id, language=language, source="chat")


__all__ = ["answer", "detect_language", "detect_muscle", "list_muscles", "retrieve", "run_agent"]
