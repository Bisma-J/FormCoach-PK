"""Joint-angle features for one squat or push-up rep."""

from __future__ import annotations

from typing import Any

FEATURE_NAMES = [
    "exercise_id",
    "min_primary",
    "max_primary",
    "min_secondary",
    "mean_secondary",
    "knee_cave_ratio",
    "lockout_angle",
    "duration_ms",
    "hip_high",
]


def vectorize(features: dict[str, Any]) -> list[float]:
    exercise = features.get("exercise") or "squat"
    return [
        0.0 if exercise == "squat" else 1.0,
        float(features.get("min_primary") or 180),
        float(features.get("max_primary") or 180),
        float(features.get("min_secondary") or 180),
        float(features.get("mean_secondary") or features.get("min_secondary") or 180),
        float(features.get("knee_cave_ratio") or 1.0),
        float(features.get("lockout_angle") or features.get("max_primary") or 180),
        float(features.get("duration_ms") or 1800),
        float(features.get("hip_high") or 0),
    ]
