"""Agent tools named in the FormCoach PK proposal."""

from __future__ import annotations

from typing import Any

import db
from nlp import MUSCLES, SAFETY, detect_muscle
from retrieval import retrieve

FAULT_FIXES = {
    "shallow_squat": {
        "en": "Next legs session: pause bodyweight squats, 3 x 8, sit to a chair and stand. Count only reps that reach parallel.",
        "ur": "Agli legs session: pause bodyweight squat, 3 x 8, kursi tak baitho aur utho. Sirf parallel tak wali reps count karo.",
    },
    "knee_cave": {
        "en": "Next legs session: slow squats with a pause, knees pushed out over the toes, 3 x 8.",
        "ur": "Agli legs session: slow squat with pause, ghutne toes ke upar bahar, 3 x 8.",
    },
    "chest_drop": {
        "en": "Next legs session: goblet or bodyweight squat with chest tall, 3 x 8. Do not fold forward.",
        "ur": "Agli legs session: seena uncha rakh kar squat, 3 x 8. Aage mat jhuko.",
    },
    "hip_sag": {
        "en": "Next chest session: incline push-ups, 3 x 8, body in one line. Stop the set if the hips sag.",
        "ur": "Agli chest session: incline push-up, 3 x 8, body ek line mein. Hips giren to set rok do.",
    },
    "incomplete_lockout": {
        "en": "Next session: slower reps and finish with straight arms or standing tall before the next rep.",
        "ur": "Agli session: slow reps, aur agli rep se pehle arms seedhi ya seedha khare ho jao.",
    },
    "chest_depth": {
        "en": "Next chest session: slower push-ups, chest close to the floor, 3 x 6 clean reps.",
        "ur": "Agli chest session: slow push-up, seena floor ke qareeb, 3 x 6 clean reps.",
    },
}


def get_profile(session_id: str) -> dict[str, Any]:
    profile = db.get_profile(session_id)
    if profile:
        return profile
    return db.upsert_profile(
        session_id,
        {
            "goal": "general fitness",
            "level": "beginner",
            "place": "home",
            "days_per_week": 3,
            "language": "ur",
            "reminder_time": "20:00",
        },
    )


def retrieve_exercise_notes(query: str, k: int = 3) -> list[dict[str, Any]]:
    return retrieve(query, k=k)


def _format_plan(muscle: dict[str, Any], language: str, level: str, place: str, days: int, extra: str = "") -> str:
    exercises = muscle["home"] if place == "home" else muscle["gym"]
    if language == "ur":
        lines = [
            f"{muscle['title_ur']} train karne ka plan ({level}, {place}, {days} din/hafta):",
            muscle["role_ur"],
            muscle["frequency_ur"],
            f"Warm-up: {muscle['warmup_ur']}",
            "Exercises:",
        ]
        for i, item in enumerate(exercises, start=1):
            lines.append(f"{i}. {item['name']} — {item[level]}")
            lines.append(f"   Form: {item['cue_ur']}")
        lines.append("Common galtiyan:")
        mistakes = muscle.get("mistakes_home_ur") if place == "home" else muscle.get("mistakes_ur")
        mistakes = mistakes or muscle.get("mistakes_ur") or []
        lines.extend(f"- {item}" for item in mistakes)
        if extra:
            lines.append(extra)
        if muscle.get("camera"):
            move = "push-up" if muscle["camera"] == "pushup" else "squat"
            lines.append(f"Jab ready ho, bolo: '{move} start karo'. Camera clean reps count karega.")
        lines.append(SAFETY["ur"])
        return "\n".join(lines)

    lines = [
        f"{muscle['title_en']} training plan ({level}, {place}, {days} days/week):",
        muscle["role_en"],
        muscle["frequency_en"],
        f"Warm-up: {muscle['warmup_en']}",
        "Exercises:",
    ]
    for i, item in enumerate(exercises, start=1):
        lines.append(f"{i}. {item['name']} — {item[level]}")
        lines.append(f"   Form: {item['cue_en']}")
    lines.append("Common mistakes:")
    mistakes = muscle.get("mistakes_home_en") if place == "home" else muscle.get("mistakes_en")
    mistakes = mistakes or muscle.get("mistakes_en") or []
    lines.extend(f"- {item}" for item in mistakes)
    if extra:
        lines.append(extra)
    if muscle.get("camera"):
        move = "push-up" if muscle["camera"] == "pushup" else "squat"
        lines.append(f"When you are ready, say: 'Start {move}'. The camera will count clean reps.")
    lines.append(SAFETY["en"])
    return "\n".join(lines)


def build_workout_plan(
    session_id: str,
    muscle_id: str,
    language: str,
    extra: str = "",
    place: str | None = None,
    level: str | None = None,
) -> dict[str, Any]:
    profile = get_profile(session_id)
    muscle = next(item for item in MUSCLES if item["id"] == muscle_id)
    use_level = level or profile.get("level") or "beginner"
    use_place = place or profile.get("place") or "home"
    plan_text = _format_plan(
        muscle,
        language,
        use_level,
        use_place,
        int(profile.get("days_per_week") or 3),
        extra=extra,
    )
    db.save_plan(
        session_id,
        muscle_id,
        plan_text,
        language,
        use_level,
        use_place,
        "agent",
    )
    return {"muscle": muscle, "plan_text": plan_text, "camera": muscle.get("camera")}


def get_session_history(session_id: str) -> list[dict[str, Any]]:
    return db.get_sessions(session_id)


def update_plan_from_form_result(session_id: str, form_result: dict[str, Any], language: str) -> str:
    faults = form_result.get("faults") or []
    main_fault = faults[0] if faults else None
    exercise = form_result.get("exercise") or "squat"
    muscle_id = "legs" if exercise == "squat" else "chest"
    extra = ""
    if main_fault and main_fault in FAULT_FIXES:
        extra = FAULT_FIXES[main_fault][language]
    elif float(form_result.get("form_score") or 100) < 75:
        extra = (
            "Agli session mein reps kam rakho aur form clean rakho."
            if language == "ur"
            else "Next session: keep the reps lower and make every rep clean."
        )
    built = build_workout_plan(session_id, muscle_id, language, extra=extra)
    db.save_plan(
        session_id,
        muscle_id,
        built["plan_text"],
        language,
        get_profile(session_id).get("level") or "beginner",
        get_profile(session_id).get("place") or "home",
        "form_update",
    )
    return built["plan_text"]


def speak_cue(fault: str, language: str) -> str:
    cues = {
        "shallow_squat": {"en": "Sit lower", "ur": "Aur neeche baitho"},
        "knee_cave": {"en": "Knees out", "ur": "Ghutne bahar rakho"},
        "chest_drop": {"en": "Chest up", "ur": "Seena upar rakho"},
        "hip_sag": {"en": "Keep the hips level", "ur": "Kamar seedhi rakho"},
        "incomplete_lockout": {"en": "Finish the rep", "ur": "Rep poori karo"},
        "chest_depth": {"en": "Chest closer to the floor", "ur": "Seena floor ke qareeb lao"},
    }
    item = cues.get(fault) or {"en": "Reset your form", "ur": "Form theek karo"}
    return item["ur" if language == "ur" else "en"]


def refuse_medical_question(language: str) -> str:
    if language == "ur":
        return (
            "Main injury diagnose nahi kar sakta. Tez dard, chakkar, ya soojan ho to training rok do "
            "aur doctor ya physiotherapist se milo."
        )
    return (
        "I cannot diagnose an injury. If you have sharp pain, dizziness, or swelling, stop training "
        "and see a doctor or physiotherapist."
    )


def _day_muscles(days: int) -> list[list[str]]:
    if days >= 5:
        return [["chest"], ["back"], ["legs"], ["shoulders"], ["biceps", "triceps", "core"]]
    if days == 4:
        return [["chest", "triceps"], ["back", "biceps"], ["legs"], ["shoulders", "core"]]
    return [["chest", "shoulders", "triceps"], ["back", "biceps"], ["legs", "core"]]


def _exercise_lines(muscle_id: str, language: str, level: str, place: str, limit: int) -> list[str]:
    muscle = muscle_from_id(muscle_id)
    if not muscle:
        return []
    exercises = muscle["home"] if place == "home" else muscle["gym"]
    title = muscle["title_ur"] if language == "ur" else muscle["title_en"]
    lines = [title]
    for item in exercises[:limit]:
        cue = item["cue_ur"] if language == "ur" else item["cue_en"]
        lines.append(f"- {item['name']} — {item[level]}")
        lines.append(f"  Form: {cue}")
    return lines


def build_starter_plan(session_id: str) -> dict[str, Any]:
    profile = get_profile(session_id)
    language = profile.get("language") or "ur"
    level = profile.get("level") or "beginner"
    place = profile.get("place") or "home"
    days = int(profile.get("days_per_week") or 3)
    goal = profile.get("goal") or "general fitness"
    name = (profile.get("name") or "").strip()
    split = _day_muscles(days)
    limit = 1 if days <= 3 else 2

    if language == "ur":
        who = f"{name}, " if name else ""
        lines = [
            f"{who}yeh aapka starter plan hai ({goal}, {level}, {place}, {days} din/hafta):",
            weekly_split(language, days),
            "",
        ]
        if goal == "fat loss":
            lines.append("Rest days par 20-30 minute tez walk rakho.")
        elif goal == "strength":
            lines.append("Har set clean rakho, aur jab reps asaan hon to thora mushkil banao.")
        elif goal == "muscle gain":
            lines.append("Har muscle ko hafte mein 2 dafa train karo, sessions ke darmiyan rest do.")
        lines.append("")
    else:
        who = f"{name}, " if name else ""
        lines = [
            f"{who}here is your starter plan ({goal}, {level}, {place}, {days} days/week):",
            weekly_split(language, days),
            "",
        ]
        if goal == "fat loss":
            lines.append("On rest days, add a 20-30 minute brisk walk.")
        elif goal == "strength":
            lines.append("Keep every set clean, then make the next session a little harder.")
        elif goal == "muscle gain":
            lines.append("Train each muscle about twice a week, with rest between sessions.")
        lines.append("")

    for index, muscle_ids in enumerate(split, start=1):
        lines.append(f"Day {index}:")
        for muscle_id in muscle_ids:
            lines.extend(_exercise_lines(muscle_id, language, level, place, limit))
        lines.append("")

    if language == "ur":
        lines.append("Agla step: Voice & chat mein muscle poocho, ya bolo 'squat start karo' / 'push-up start karo'.")
        lines.append(SAFETY["ur"])
    else:
        lines.append("Next step: ask about one muscle in Voice & chat, or say 'start squat' / 'start push-up'.")
        lines.append(SAFETY["en"])

    from schedule import build_week_schedule

    schedule = build_week_schedule(session_id)
    plan_text = schedule["plan_text"]
    db.save_plan(session_id, "weekly", plan_text, language, level, place, "profile")
    reminders = []
    for item in schedule["days"]:
        reminders.append(
            {
                "weekday": item["weekday"],
                "day_number": item["day_number"],
                "fire_at": profile.get("reminder_time") or "20:00",
                "title": "FormCoach PK",
                "body": (
                    f"Kal {item['weekday']} hai. Day {item['day_number']}. "
                    f"{'Ghar' if place == 'home' else 'Gym'} workout: {', '.join(item['muscles'])}."
                    if language == "ur"
                    else f"Tomorrow is {item['weekday']}. Day {item['day_number']}. Train at {place}: {', '.join(item['muscles'])}."
                ),
                "plan_text": item["plan_text"],
                "place": place,
            }
        )
    db.replace_reminders(session_id, reminders)
    return {
        "plan_text": plan_text,
        "runtime_text": schedule["runtime_text"],
        "schedule": schedule,
        "reminders": reminders,
        "muscle": "weekly",
        "profile": profile,
    }


def weekly_split(language: str, days: int) -> str:
    if language == "ur":
        if days <= 3:
            return (
                "Simple weekly split:\n"
                "Day 1: chest, shoulders, triceps\n"
                "Day 2: back, biceps\n"
                "Day 3: legs aur core\n"
                "Phir rest. Beginner ho to full-body 3 din bhi theek hai."
            )
        return (
            f"{days} din ka split:\n"
            "Day 1: chest aur triceps\n"
            "Day 2: back aur biceps\n"
            "Day 3: legs\n"
            "Day 4: shoulders aur core\n"
            "Baaki din rest ya halki walk."
        )
    if days <= 3:
        return (
            "Simple weekly split:\n"
            "Day 1: chest, shoulders, triceps\n"
            "Day 2: back and biceps\n"
            "Day 3: legs and core\n"
            "Then rest and repeat. Beginners can also do full-body 3 days a week."
        )
    return (
        f"{days}-day split:\n"
        "Day 1: chest and triceps\n"
        "Day 2: back and biceps\n"
        "Day 3: legs\n"
        "Day 4: shoulders and core\n"
        "Other days: rest or an easy walk."
    )


def muscle_from_id(muscle_id: str) -> dict[str, Any] | None:
    return next((item for item in MUSCLES if item["id"] == muscle_id), None)


def detect_muscle_or_none(text: str) -> dict[str, Any] | None:
    return detect_muscle(text)
