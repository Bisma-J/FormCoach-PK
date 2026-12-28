"""Rule-based angle checks used as the form baseline."""

from __future__ import annotations

from typing import Any

from tools import speak_cue


def classify_rules(features: dict[str, Any], language: str = "ur") -> dict[str, Any]:
    exercise = features.get("exercise") or "squat"
    faults: list[str] = []
    min_primary = float(features.get("min_primary") or 180)
    max_primary = float(features.get("max_primary") or 180)
    min_secondary = float(features.get("min_secondary") or 180)
    knee_cave_ratio = float(features.get("knee_cave_ratio") or 1.0)
    lockout = float(features.get("lockout_angle") or max_primary)

    if exercise == "squat":
        if min_primary > 110:
            faults.append("shallow_squat")
        if knee_cave_ratio < 0.72:
            faults.append("knee_cave")
        if min_secondary < 42:
            faults.append("chest_drop")
        if lockout < 155:
            faults.append("incomplete_lockout")
    else:
        if min_primary > 108:
            faults.append("chest_depth")
        if min_secondary < 155:
            faults.append("hip_sag")
        if lockout < 150:
            faults.append("incomplete_lockout")

    label = "clean" if not faults else faults[0]
    score = 100 if not faults else max(40, 100 - 18 * len(faults))
    cue = speak_cue(faults[0], language) if faults else ""
    return {
        "label": label,
        "faults": faults,
        "clean": not faults,
        "score": score,
        "cue": cue,
        "method": "rules",
    }
