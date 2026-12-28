"""Synthetic labeled reps used when a public video set is not on disk.

The proposal allows a consented or generated training set if public labels are
incomplete. These samples follow the same angle rules a coach would use, then
add noise so the classifier has to learn a boundary instead of memorizing one
threshold.
"""

from __future__ import annotations

import random
from typing import Any

from vision.features import vectorize

LABELS = [
    "clean",
    "shallow_squat",
    "knee_cave",
    "chest_drop",
    "hip_sag",
    "incomplete_lockout",
    "chest_depth",
]


def _noise(value: float, spread: float) -> float:
    return value + random.uniform(-spread, spread)


def _sample(exercise: str, label: str) -> dict[str, Any]:
    if exercise == "squat":
        features = {
            "exercise": "squat",
            "min_primary": _noise(88, 8),
            "max_primary": _noise(168, 5),
            "min_secondary": _noise(62, 6),
            "mean_secondary": _noise(78, 6),
            "knee_cave_ratio": _noise(0.95, 0.06),
            "lockout_angle": _noise(168, 4),
            "duration_ms": _noise(1900, 250),
            "hip_high": 0,
        }
        if label == "shallow_squat":
            features["min_primary"] = _noise(124, 7)
        elif label == "knee_cave":
            features["knee_cave_ratio"] = _noise(0.55, 0.06)
        elif label == "chest_drop":
            features["min_secondary"] = _noise(32, 5)
        elif label == "incomplete_lockout":
            features["lockout_angle"] = _noise(142, 5)
            features["max_primary"] = features["lockout_angle"]
    else:
        features = {
            "exercise": "pushup",
            "min_primary": _noise(82, 7),
            "max_primary": _noise(166, 5),
            "min_secondary": _noise(168, 4),
            "mean_secondary": _noise(170, 4),
            "knee_cave_ratio": 1.0,
            "lockout_angle": _noise(166, 4),
            "duration_ms": _noise(1700, 220),
            "hip_high": 0,
        }
        if label == "chest_depth":
            features["min_primary"] = _noise(122, 6)
        elif label == "hip_sag":
            features["min_secondary"] = _noise(142, 5)
            features["hip_high"] = random.choice([0, 1])
        elif label == "incomplete_lockout":
            features["lockout_angle"] = _noise(138, 5)
            features["max_primary"] = features["lockout_angle"]
    features["label"] = label
    features["split_hint"] = random.choice(["train", "train", "train", "val", "test"])
    return features


def build_dataset(n_per_class: int = 80, seed: int = 19) -> list[dict[str, Any]]:
    random.seed(seed)
    rows: list[dict[str, Any]] = []
    squat_labels = ["clean", "shallow_squat", "knee_cave", "chest_drop", "incomplete_lockout"]
    pushup_labels = ["clean", "chest_depth", "hip_sag", "incomplete_lockout"]
    for label in squat_labels:
        for _ in range(n_per_class):
            rows.append(_sample("squat", label))
    for label in pushup_labels:
        for _ in range(n_per_class):
            rows.append(_sample("pushup", label))
    random.shuffle(rows)
    return rows


def split_dataset(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    splits = {"train": [], "val": [], "test": []}
    for row in rows:
        splits[row.get("split_hint") or "train"].append(row)
    return splits


def xy(rows: list[dict[str, Any]]) -> tuple[list[list[float]], list[str]]:
    return [vectorize(row) for row in rows], [row["label"] for row in rows]
