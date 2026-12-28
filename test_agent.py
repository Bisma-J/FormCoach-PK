from agent import answer, detect_language, detect_muscle
from nlp import detect_intent
from tools import build_starter_plan, update_plan_from_form_result
from vision.predict import score_rep
from vision.rules import classify_rules
import db


def test_detect_chest_roman_urdu():
    muscle = detect_muscle("chest kaise train karun")
    assert muscle is not None
    assert muscle["id"] == "chest"
    assert detect_language("chest kaise train karun ghar pe") == "ur"


def test_chest_plan_has_exercises():
    result = answer("How do I train chest at the gym?", session_id="t1", language="en")
    assert result["refused"] is False
    assert "bench press" in result["reply"].lower()
    assert result["muscle"] == "chest"


def test_home_legs_roman_urdu():
    result = answer("ghar pe legs kaise train karun", session_id="t2")
    assert result["language"] == "ur"
    assert "squat" in result["reply"].lower()
    assert result["camera"] == "squat"


def test_refuse_injury():
    result = answer("mere ghutne mein tez dard hai injury", session_id="t3")
    assert result["refused"] is True


def test_refuse_unknown():
    result = answer("what is the capital of france", session_id="t4", language="en")
    assert result["refused"] is True


def test_voice_commands():
    assert detect_intent("Squat start karo") == "start_squat"
    assert detect_intent("Push-up start karo") == "start_pushup"
    assert detect_intent("Kitni reps hui?") == "ask_reps"
    started = answer("Squat start karo", session_id="t-voice", language="ur")
    assert started["action"] == "start_squat"


def test_rule_and_model_flags_shallow_squat():
    features = {
        "exercise": "squat",
        "min_primary": 128,
        "max_primary": 168,
        "min_secondary": 62,
        "mean_secondary": 80,
        "knee_cave_ratio": 0.95,
        "lockout_angle": 168,
        "duration_ms": 1600,
        "hip_high": 0,
    }
    rules = classify_rules(features)
    scored = score_rep(features, "ur")
    assert rules["label"] == "shallow_squat"
    assert scored["clean"] is False


def test_saved_gym_profile_is_not_overwritten_by_chat():
    db.upsert_profile("t-gym", {"language": "en", "place": "gym", "level": "beginner", "days_per_week": 3})
    answer("ghar pe legs kaise train karun", session_id="t-gym", language="en")
    result = answer("How do I train chest?", session_id="t-gym", language="en")
    assert db.get_profile("t-gym")["place"] == "gym"
    assert "bench press" in result["reply"].lower()
    assert "gym" in result["reply"].lower()


def test_profile_builds_starter_plan():
    db.upsert_profile(
        "t-profile",
        {
            "name": "Bisma",
            "goal": "muscle gain",
            "level": "beginner",
            "place": "home",
            "days_per_week": 3,
            "language": "ur",
        },
    )
    built = build_starter_plan("t-profile")
    assert "monday" in built["plan_text"].lower()
    assert "push-up" in built["runtime_text"].lower() or "push-up" in built["plan_text"].lower()
    assert built["schedule"]["weekdays"] == ["Monday", "Tuesday", "Wednesday"]
    saved = db.get_current_plan("t-profile", "weekly")
    assert saved is not None
    assert "Day 1" in saved["plan_text"]
    reminders = db.get_reminders("t-profile")
    assert len(reminders) == 3
    assert reminders[1]["weekday"] == "Tuesday"


def test_weak_session_updates_plan():
    db.upsert_profile("t-loop", {"language": "ur", "place": "home", "level": "beginner"})
    plan = update_plan_from_form_result(
        "t-loop",
        {"exercise": "squat", "faults": ["shallow_squat"], "form_score": 55},
        "ur",
    )
    assert "squat" in plan.lower()
    assert "pause" in plan.lower() or "kursi" in plan.lower() or "parallel" in plan.lower()
