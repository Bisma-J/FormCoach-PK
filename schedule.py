"""Weekday training schedule and night reminder text."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from nlp import SAFETY
from tools import _day_muscles, _exercise_lines, get_profile

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAYS_UR = {
    "Monday": "Monday",
    "Tuesday": "Tuesday",
    "Wednesday": "Wednesday",
    "Thursday": "Thursday",
    "Friday": "Friday",
    "Saturday": "Saturday",
    "Sunday": "Sunday",
}


def training_weekdays(days_per_week: int) -> list[str]:
    count = min(5, max(3, int(days_per_week or 3)))
    return WEEKDAYS[:count]


def _day_plan_text(
    day_number: int,
    weekday: str,
    muscle_ids: list[str],
    language: str,
    level: str,
    place: str,
    limit: int,
) -> str:
    place_label = "ghar" if place == "home" else "gym"
    if language == "ur":
        lines = [f"Day {day_number} · {weekday}", f"Kal/aaj {place_label} par workout."]
    else:
        lines = [f"Day {day_number} · {weekday}", f"Workout at {place}."]
    for muscle_id in muscle_ids:
        lines.extend(_exercise_lines(muscle_id, language, level, place, limit))
    return "\n".join(lines)


def build_week_schedule(session_id: str, today: date | None = None) -> dict[str, Any]:
    profile = get_profile(session_id)
    language = profile.get("language") or "ur"
    level = profile.get("level") or "beginner"
    place = profile.get("place") or "home"
    days = int(profile.get("days_per_week") or 3)
    reminder_time = profile.get("reminder_time") or "20:00"
    today = today or date.today()
    weekdays = training_weekdays(days)
    split = _day_muscles(days)
    limit = 1 if days <= 3 else 2

    days_plan = []
    for index, weekday in enumerate(weekdays):
        muscle_ids = split[index]
        days_plan.append(
            {
                "day_number": index + 1,
                "weekday": weekday,
                "muscles": muscle_ids,
                "place": place,
                "plan_text": _day_plan_text(index + 1, weekday, muscle_ids, language, level, place, limit),
            }
        )

    today_name = WEEKDAYS[today.weekday()]
    today_plan = next((item for item in days_plan if item["weekday"] == today_name), None)
    upcoming = today_plan
    if upcoming is None:
        for offset in range(1, 8):
            candidate = WEEKDAYS[(today + timedelta(days=offset)).weekday()]
            upcoming = next((item for item in days_plan if item["weekday"] == candidate), None)
            if upcoming:
                break

    tomorrow = today + timedelta(days=1)
    tomorrow_name = WEEKDAYS[tomorrow.weekday()]
    tomorrow_plan = next((item for item in days_plan if item["weekday"] == tomorrow_name), None)
    reminder = build_night_reminder(profile, tomorrow_plan, tomorrow_name)

    week_lines = []
    for item in days_plan:
        week_lines.append(f"{item['weekday']}: Day {item['day_number']} · {', '.join(item['muscles'])}")
    rest_days = [name for name in WEEKDAYS if name not in weekdays]
    if language == "ur":
        header = (
            f"{(profile.get('name') or 'Aap')}, aaj ka plan neeche hai. "
            f"Is hafte {days} din: {', '.join(weekdays)}. Place: {place}."
        )
        rest_line = "Rest: " + ", ".join(rest_days)
    else:
        header = (
            f"{(profile.get('name') or 'You')}, today's plan is below. "
            f"This week trains {days} days: {', '.join(weekdays)}. Place: {place}."
        )
        rest_line = "Rest: " + ", ".join(rest_days)

    runtime_plan = (today_plan or upcoming or days_plan[0])["plan_text"]
    full_plan = "\n\n".join(
        [header, runtime_plan, "Week schedule:", *week_lines, rest_line, SAFETY[language]]
    )
    return {
        "today": today.isoformat(),
        "today_weekday": today_name,
        "days_per_week": days,
        "weekdays": weekdays,
        "place": place,
        "language": language,
        "reminder_time": reminder_time,
        "today_plan": today_plan,
        "runtime_plan": today_plan or upcoming or days_plan[0],
        "tomorrow_plan": tomorrow_plan,
        "days": days_plan,
        "reminder": reminder,
        "plan_text": full_plan,
        "runtime_text": runtime_plan,
    }


def build_night_reminder(
    profile: dict[str, Any],
    tomorrow_plan: dict[str, Any] | None,
    tomorrow_name: str,
) -> dict[str, Any]:
    language = profile.get("language") or "ur"
    place = profile.get("place") or "home"
    place_text = "ghar" if place == "home" else "gym"
    if tomorrow_plan is None:
        title = "FormCoach PK"
        body = (
            f"Kal {tomorrow_name} rest day hai. Recovery rakho."
            if language == "ur"
            else f"Tomorrow is {tomorrow_name}. Rest day."
        )
        return {"title": title, "body": body, "training": False, "weekday": tomorrow_name}

    muscles = ", ".join(tomorrow_plan["muscles"])
    if language == "ur":
        body = (
            f"Kal {tomorrow_name} hai. Aapka Day {tomorrow_plan['day_number']} hai. "
            f"Kal {place_text} par workout karna hai. Kal ka module: {muscles}."
        )
    else:
        body = (
            f"Tomorrow is {tomorrow_name}. This is Day {tomorrow_plan['day_number']}. "
            f"Train at {place}. Tomorrow's module: {muscles}."
        )
    return {
        "title": "FormCoach PK",
        "body": body,
        "training": True,
        "weekday": tomorrow_name,
        "day_number": tomorrow_plan["day_number"],
        "muscles": tomorrow_plan["muscles"],
        "place": place,
        "plan_text": tomorrow_plan["plan_text"],
    }


def reminder_due(reminder_time: str, now: datetime | None = None) -> bool:
    now = now or datetime.now()
    try:
        hour, minute = [int(part) for part in reminder_time.split(":")[:2]]
    except ValueError:
        hour, minute = 20, 0
    return now.hour == hour and now.minute == minute
