"""LangGraph workflow: route → collect profile → retrieve → plan → coach session → update or refuse."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

import db
import tools
from nlp import (
    SAFETY,
    TRAINING_HINTS,
    detect_intent,
    detect_language,
    detect_level,
    detect_muscle,
    detect_place,
    normalize_text,
)
from retrieval import retrieve


class CoachState(TypedDict, total=False):
    message: str
    session_id: str
    language: str | None
    source: str
    normalized: str
    intent: str
    profile: dict[str, Any]
    retrieved: list[dict[str, Any]]
    reply: str
    refused: bool
    citations: list[dict[str, Any]]
    muscle: str | None
    camera: str | None
    action: str | None
    speak: str


def _citations(retrieved: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"source": item["source"], "score": item["score"], "preview": item["text"][:180]}
        for item in retrieved
        if item.get("score", 0) > 0
    ][:3]


def normalize_node(state: CoachState) -> CoachState:
    text = (state.get("message") or "").strip()
    language = state.get("language") or detect_language(text)
    return {
        "normalized": normalize_text(text),
        "language": language,
        "intent": detect_intent(text),
        "refused": False,
        "muscle": None,
        "camera": None,
        "action": None,
    }


def collect_profile_node(state: CoachState) -> CoachState:
    profile = tools.get_profile(state["session_id"])
    if state.get("language"):
        profile = dict(profile)
        profile["language"] = state["language"]
    return {"profile": profile}


def retrieve_node(state: CoachState) -> CoachState:
    retrieved = retrieve(state.get("message") or "", k=3)
    return {"retrieved": retrieved, "citations": _citations(retrieved)}


def refuse_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    reply = tools.refuse_medical_question(language)
    return {"reply": reply, "speak": reply, "refused": True, "action": None}


def greeting_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    if language == "ur":
        reply = (
            "Salam! Main FormCoach PK hoon. Profile save karo, phir bolo: chest kaise train karun, "
            "ya squat start karo. English ya Roman Urdu dono chalega."
        )
    else:
        reply = (
            "Hi. I am FormCoach PK. Save your profile, then ask how to train a muscle, "
            "or say start squat. English and Roman Urdu both work."
        )
    return {"reply": reply, "speak": reply}


def plan_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    text = state.get("message") or ""
    session_id = state["session_id"]
    profile = state.get("profile") or tools.get_profile(session_id)
    muscle = detect_muscle(text)
    retrieved = state.get("retrieved") or []

    if muscle is None:
        current = db.get_current_plan(session_id)
        if current:
            muscle = tools.muscle_from_id(current["muscle"])

    if muscle is None:
        tokens = set((state.get("normalized") or "").split())
        top = retrieved[0]["score"] if retrieved else 0
        if not (tokens & TRAINING_HINTS) or top < 0.08:
            reply = (
                "Yeh sawal meri training notes mein nahi hai. Chest, back, shoulders, biceps, triceps, legs, ya core poocho."
                if language == "ur"
                else "That question is outside my training notes. Ask about chest, back, shoulders, biceps, triceps, legs, or core."
            )
            return {"reply": reply, "speak": reply, "refused": True}
        reply = (
            "Kaunsa muscle train karna hai? Chest, back, shoulders, biceps, triceps, legs, ya core. Ghar ya gym bhi bata sakte ho."
            if language == "ur"
            else "Which muscle do you want to train? Say chest, back, shoulders, biceps, triceps, legs, or core. You can also say home or gym."
        )
        return {"reply": reply, "speak": reply, "refused": False}

    extra = ""
    last = db.latest_session(session_id)
    if last and last.get("faults"):
        extra_plan = tools.update_plan_from_form_result(session_id, last, language)
        if (muscle["id"] == "legs" and last.get("exercise") == "squat") or (
            muscle["id"] in {"chest", "triceps"} and last.get("exercise") == "pushup"
        ):
            return {
                "reply": extra_plan,
                "speak": extra_plan.split("\n")[0],
                "muscle": muscle["id"],
                "camera": muscle.get("camera"),
            }

    built = tools.build_workout_plan(
        session_id,
        muscle["id"],
        language,
        extra=extra,
        place=detect_place(text),
        level=detect_level(text),
    )
    reply = built["plan_text"]
    speak = reply.split("\n")[0]
    return {
        "reply": reply,
        "speak": speak,
        "muscle": muscle["id"],
        "camera": built["camera"],
        "profile": profile,
    }


def split_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    profile = state.get("profile") or tools.get_profile(state["session_id"])
    reply = tools.weekly_split(language, int(profile.get("days_per_week") or 3))
    return {"reply": reply, "speak": reply}


def start_squat_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    reply = (
        "Squat set start. Side view rakho, poora body frame mein. Main form tootay to cue dunga."
        if language == "ur"
        else "Squat set started. Use a side view and keep your full body in frame. I will cue only when form breaks."
    )
    return {"reply": reply, "speak": reply, "action": "start_squat", "camera": "squat", "muscle": "legs"}


def start_pushup_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    reply = (
        "Push-up set start. Camera floor level, side view. Kamar seedhi rakho."
        if language == "ur"
        else "Push-up set started. Put the camera at floor level, side view. Keep the body in one line."
    )
    return {"reply": reply, "speak": reply, "action": "start_pushup", "camera": "pushup", "muscle": "chest"}


def ask_reps_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    last = db.latest_session(state["session_id"])
    if not last:
        reply = "Abhi koi set save nahi hua." if language == "ur" else "No set has been saved yet."
    elif language == "ur":
        reply = f"Last set: {last['clean_reps']} clean reps, total {last['total_reps']}, form score {round(last['form_score'])}."
    else:
        reply = f"Last set: {last['clean_reps']} clean reps out of {last['total_reps']}, form score {round(last['form_score'])}."
    return {"reply": reply, "speak": reply}


def ask_form_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    last = db.latest_session(state["session_id"])
    if not last:
        reply = "Pehle squat ya push-up set complete karo." if language == "ur" else "Finish a squat or push-up set first."
        return {"reply": reply, "speak": reply}
    faults = last.get("faults") or []
    if language == "ur":
        fault_text = ", ".join(faults) if faults else "koi bari galti nahi"
        reply = f"Aaj form score {round(last['form_score'])}. Weak points: {fault_text}. {last.get('summary') or ''}"
    else:
        fault_text = ", ".join(faults) if faults else "no major fault"
        reply = f"Today's form score is {round(last['form_score'])}. Weak points: {fault_text}. {last.get('summary') or ''}"
    return {"reply": reply, "speak": reply}


def stop_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    reply = "Set rok diya. Summary ke liye camera band karo ya Stop dabao." if language == "ur" else "Set stopped. End the camera set to hear the summary."
    return {"reply": reply, "speak": reply, "action": "stop_set"}


def unknown_node(state: CoachState) -> CoachState:
    language = state.get("language") or "en"
    reply = (
        "Yeh sawal training notes se bahar hai. Muscle plan poocho, ya squat / push-up start karo."
        if language == "ur"
        else "That is outside the training notes. Ask for a muscle plan, or start squat / push-up."
    )
    return {"reply": reply, "speak": reply, "refused": True}


def route_after_profile(state: CoachState) -> str:
    intent = state.get("intent") or "unknown"
    mapping = {
        "refuse_medical": "refuse",
        "greeting": "greeting",
        "plan": "retrieve",
        "weekly_split": "split",
        "start_squat": "start_squat",
        "start_pushup": "start_pushup",
        "ask_reps": "ask_reps",
        "ask_form": "ask_form",
        "stop_set": "stop",
        "save_profile": "greeting",
        "unknown": "retrieve",
    }
    return mapping.get(intent, "retrieve")


def after_retrieve(state: CoachState) -> str:
    if state.get("intent") == "unknown":
        retrieved = state.get("retrieved") or []
        top = retrieved[0]["score"] if retrieved else 0
        if top < 0.08:
            return "unknown"
    return "plan"


def build_graph():
    graph = StateGraph(CoachState)
    graph.add_node("normalize", normalize_node)
    graph.add_node("collect_profile", collect_profile_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("refuse", refuse_node)
    graph.add_node("greeting", greeting_node)
    graph.add_node("plan", plan_node)
    graph.add_node("split", split_node)
    graph.add_node("start_squat", start_squat_node)
    graph.add_node("start_pushup", start_pushup_node)
    graph.add_node("ask_reps", ask_reps_node)
    graph.add_node("ask_form", ask_form_node)
    graph.add_node("stop", stop_node)
    graph.add_node("unknown", unknown_node)

    graph.add_edge(START, "normalize")
    graph.add_edge("normalize", "collect_profile")
    graph.add_conditional_edges(
        "collect_profile",
        route_after_profile,
        {
            "refuse": "refuse",
            "greeting": "greeting",
            "retrieve": "retrieve",
            "split": "split",
            "start_squat": "start_squat",
            "start_pushup": "start_pushup",
            "ask_reps": "ask_reps",
            "ask_form": "ask_form",
            "stop": "stop",
        },
    )
    graph.add_conditional_edges("retrieve", after_retrieve, {"plan": "plan", "unknown": "unknown"})
    for node in [
        "refuse",
        "greeting",
        "plan",
        "split",
        "start_squat",
        "start_pushup",
        "ask_reps",
        "ask_form",
        "stop",
        "unknown",
    ]:
        graph.add_edge(node, END)
    return graph.compile()


COACH_GRAPH = build_graph()


def run_agent(
    message: str,
    session_id: str = "default",
    language: str | None = None,
    source: str = "chat",
) -> dict[str, Any]:
    result = COACH_GRAPH.invoke(
        {
            "message": message,
            "session_id": session_id,
            "language": language,
            "source": source,
        }
    )
    packed = {
        "reply": result.get("reply") or "",
        "speak": result.get("speak") or result.get("reply") or "",
        "language": result.get("language") or "en",
        "refused": bool(result.get("refused")),
        "citations": result.get("citations") or [],
        "muscle": result.get("muscle"),
        "camera": result.get("camera"),
        "action": result.get("action"),
        "intent": result.get("intent"),
        "profile": result.get("profile") or tools.get_profile(session_id),
        "safety": SAFETY[result.get("language") or "en"],
    }
    if source == "voice":
        db.log_voice_turn(session_id, message, packed["reply"], packed["language"], packed.get("intent") or "")
    return packed
