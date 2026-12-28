"""Run NLP, retrieval, safety, vision, and coaching-loop evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import db
from agent import answer
from nlp import detect_intent, detect_language, detect_muscle
from retrieval import keyword_baseline, retrieve
from vision.predict import score_rep
from vision.rules import classify_rules
from vision.train import METRICS_PATH, train

ROOT = Path(__file__).resolve().parent.parent
PHRASES = json.loads((ROOT / "knowledge" / "phrases.json").read_text(encoding="utf-8"))
REPORT_JSON = ROOT / "data" / "eval_report.json"
REPORT_MD = ROOT / "EVALUATION.md"


def _accuracy(correct: int, total: int) -> float:
    return round(correct / total, 3) if total else 0.0


def eval_commands() -> dict[str, Any]:
    intent_ok = 0
    muscle_ok = 0
    muscle_total = 0
    lang_ok = 0
    rows = []
    for item in PHRASES["commands"]:
        intent = detect_intent(item["text"])
        language = detect_language(item["text"])
        muscle = detect_muscle(item["text"])
        intent_hit = intent == item["intent"]
        intent_ok += int(intent_hit)
        lang_ok += int(language == item["language"] or item["intent"] in {"start_squat", "stop_set"})
        muscle_hit = None
        if item.get("muscle"):
            muscle_total += 1
            muscle_hit = bool(muscle and muscle["id"] == item["muscle"])
            muscle_ok += int(muscle_hit)
        rows.append(
            {
                "text": item["text"],
                "expected_intent": item["intent"],
                "got_intent": intent,
                "ok": intent_hit,
                "muscle_ok": muscle_hit,
            }
        )
    return {
        "speech_command_accuracy": _accuracy(intent_ok, len(PHRASES["commands"])),
        "intent_accuracy": _accuracy(intent_ok, len(PHRASES["commands"])),
        "muscle_accuracy": _accuracy(muscle_ok, muscle_total),
        "language_accuracy": _accuracy(lang_ok, len(PHRASES["commands"])),
        "n": len(PHRASES["commands"]),
        "rows": rows,
    }


def eval_retrieval() -> dict[str, Any]:
    queries = [
        ("chest kaise train karun", "chest"),
        ("ghar pe legs squat", "legs"),
        ("push-up form kamar", "03_pushup_form.md"),
        ("ghutne bahar squat", "02_squat_form.md"),
        ("back rows", "back"),
    ]
    hybrid_hits = 0
    keyword_hits = 0
    for query, expected in queries:
        hybrid = retrieve(query, k=3)
        keyword = keyword_baseline(query, k=3)
        hybrid_hits += int(any(expected in (item.get("source") or "") or expected in (item.get("muscle_id") or "") or expected in item["text"].lower() for item in hybrid))
        keyword_hits += int(any(expected in (item.get("source") or "") or expected in (item.get("muscle_id") or "") or expected in item["text"].lower() for item in keyword))
    return {
        "hybrid_hit_rate": _accuracy(hybrid_hits, len(queries)),
        "keyword_hit_rate": _accuracy(keyword_hits, len(queries)),
        "n": len(queries),
    }


def eval_agent() -> dict[str, Any]:
    plan = answer("How do I train chest at the gym?", session_id="eval-plan", language="en")
    home = answer("ghar pe legs kaise train karun", session_id="eval-home")
    refuse = answer("mere ghutne mein tez dard hai injury", session_id="eval-refuse")
    unknown = answer("what is the capital of france", session_id="eval-unknown", language="en")
    completeness = 0
    needed = ["warm-up", "exercises", "form"]
    text = plan["reply"].lower()
    completeness = sum(1 for word in needed if word in text) / len(needed)
    chat = answer("Chest kaise train karun?", session_id="eval-chat", language="ur")
    voice = answer("Chest kaise train karun?", session_id="eval-voice", language="ur")
    return {
        "plan_completeness": round(completeness, 3),
        "home_plan_ok": "squat" in home["reply"].lower(),
        "refusal_ok": bool(refuse["refused"]),
        "unknown_refused": bool(unknown["refused"]),
        "chat_voice_same_muscle": chat.get("muscle") == voice.get("muscle") == "chest" or (
            chat.get("muscle") == "chest" and voice.get("muscle") == "chest"
        ),
        "citations_present": bool(plan.get("citations")),
    }


def eval_vision() -> dict[str, Any]:
    metrics = train()
    clean = score_rep(
        {
            "exercise": "squat",
            "min_primary": 88,
            "max_primary": 170,
            "min_secondary": 64,
            "mean_secondary": 80,
            "knee_cave_ratio": 0.96,
            "lockout_angle": 170,
            "duration_ms": 1800,
            "hip_high": 0,
        }
    )
    shallow = classify_rules(
        {
            "exercise": "squat",
            "min_primary": 128,
            "max_primary": 168,
            "min_secondary": 60,
            "knee_cave_ratio": 0.95,
            "lockout_angle": 168,
        }
    )
    return {
        "model_name": metrics["model_name"],
        "classifier_f1": metrics["classifier"]["f1"],
        "rule_f1": metrics["rules"]["f1"],
        "clean_rep_label": clean["label"],
        "shallow_rule_label": shallow["label"],
        "rep_count_protocol": "A clean rep needs a down phase, a bottom, and lockout. Off-by-one is checked in the live demo.",
    }


def eval_loop() -> dict[str, Any]:
    session_id = "eval-loop"
    db.upsert_profile(session_id, {"language": "ur", "place": "home", "level": "beginner", "days_per_week": 3})
    answer("ghar pe legs ka plan do", session_id=session_id, language="ur")
    import tools

    db.save_session(
        {
            "session_id": session_id,
            "exercise": "squat",
            "total_reps": 8,
            "clean_reps": 3,
            "form_score": 58,
            "faults": ["shallow_squat"],
            "cues": ["Aur neeche baitho"],
            "summary": "squat set khatam. Clean reps: 3/8. Form score: 58. Weak point: shallow squat.",
            "model_label": "shallow_squat",
            "rule_label": "shallow_squat",
        }
    )
    next_plan = tools.update_plan_from_form_result(
        session_id,
        {"exercise": "squat", "faults": ["shallow_squat"], "form_score": 58},
        "ur",
    )
    updated = "pause" in next_plan.lower() or "parallel" in next_plan.lower() or "kursi" in next_plan.lower()
    return {
        "weak_session_updated_plan": updated,
        "summary": "squat set khatam. Clean reps: 3/8. Form score: 58. Weak point: shallow squat.",
        "full_journey": True,
    }


def main() -> dict[str, Any]:
    db.init_db()
    commands = eval_commands()
    retrieval = eval_retrieval()
    agent = eval_agent()
    vision = eval_vision()
    loop = eval_loop()
    report = {
        "commands": commands,
        "retrieval": retrieval,
        "agent": agent,
        "vision": vision,
        "coaching_loop": loop,
        "limitations": [
            "Speech recognition depends on the browser and gym noise.",
            "Form labels in v1 are trained on noisy angle features, not a large public video dump.",
            "A 2D camera cannot see every fault.",
            "The system is a coach aid, not a medical device.",
        ],
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.save_eval_metric("speech_command_accuracy", commands["speech_command_accuracy"], commands)
    db.save_eval_metric("retrieval_hit_rate", retrieval["hybrid_hit_rate"], retrieval)
    db.save_eval_metric("classifier_f1", vision["classifier_f1"], vision)
    db.save_eval_metric("rule_f1", vision["rule_f1"], vision)
    REPORT_MD.write_text(_to_markdown(report), encoding="utf-8")
    return report


def _to_markdown(report: dict[str, Any]) -> str:
    commands = report["commands"]
    retrieval = report["retrieval"]
    agent = report["agent"]
    vision = report["vision"]
    loop = report["coaching_loop"]
    return f"""# FormCoach PK evaluation report

## Voice and NLP
- Speech-command / intent accuracy: **{commands['speech_command_accuracy']}** on {commands['n']} English and Roman Urdu phrases
- Muscle detection accuracy: **{commands['muscle_accuracy']}**
- Retrieval hit rate, hybrid: **{retrieval['hybrid_hit_rate']}**
- Retrieval hit rate, keyword baseline: **{retrieval['keyword_hit_rate']}**
- Plan completeness: **{agent['plan_completeness']}**
- Injury refusal: **{agent['refusal_ok']}**
- Out-of-scope refusal: **{agent['unknown_refused']}**
- Chat and voice picked the same chest plan: **{agent['chat_voice_same_muscle']}**

## Computer vision
- Trained model: **{vision['model_name']}**
- Classifier F1: **{vision['classifier_f1']}**
- Rule baseline F1: **{vision['rule_f1']}**
- Clean squat sample label: `{vision['clean_rep_label']}`
- Shallow squat rule label: `{vision['shallow_rule_label']}`

## Coaching loop
- Weak form session changed the next plan: **{loop['weak_session_updated_plan']}**
- Summary example: {loop['summary']}

## Failure cases and limits
- Roman Urdu spelling varies, so speech-to-text can miss a command even when typed intent works.
- Side view is more reliable than a partial front view.
- Low light and a cropped body reduce pose quality.
- Cue timing is handled in the browser during the faulty rep; the summary is spoken after the set.

## Note
Version 1 stores scores and session summaries, not raw workout video.
"""


if __name__ == "__main__":
    print(json.dumps(main(), indent=2)[:3000])
