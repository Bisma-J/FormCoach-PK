"""Load the trained form model and score one rep."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from tools import speak_cue
from vision.features import vectorize
from vision.rules import classify_rules
from vision.train import MODEL_PATH, train

ROOT = Path(__file__).resolve().parent.parent
_BUNDLE: dict[str, Any] | None = None


def load_model() -> dict[str, Any]:
    global _BUNDLE
    if _BUNDLE is None:
        if not MODEL_PATH.exists():
            train()
        _BUNDLE = joblib.load(MODEL_PATH)
    return _BUNDLE


def classify_model(features: dict[str, Any], language: str = "ur") -> dict[str, Any]:
    bundle = load_model()
    model = bundle["model"]
    labels = bundle["labels"]
    vector = [vectorize(features)]
    if bundle["model_name"] == "xgboost":
        pred_id = int(model.predict(vector)[0])
        label = labels[pred_id]
    else:
        label = str(model.predict(vector)[0])
    faults = [] if label == "clean" else [label]
    cue = speak_cue(label, language) if faults else ""
    score = 100 if not faults else 64
    return {
        "label": label,
        "faults": faults,
        "clean": not faults,
        "score": score,
        "cue": cue,
        "method": bundle["model_name"],
    }


def score_rep(features: dict[str, Any], language: str = "ur") -> dict[str, Any]:
    rules = classify_rules(features, language)
    try:
        model = classify_model(features, language)
    except Exception:
        model = dict(rules)
        model["method"] = "rules_fallback"
    # Live coaching uses the trained label, and keeps the rule result for comparison.
    chosen = model if model["method"] != "rules_fallback" else rules
    if not chosen["faults"] and rules["faults"]:
        # If the model misses a clear rule fault, still cue the user.
        chosen = {
            **chosen,
            "faults": rules["faults"],
            "clean": False,
            "label": rules["label"],
            "cue": rules["cue"],
            "score": min(chosen["score"], rules["score"]),
        }
    return {
        "label": chosen["label"],
        "faults": chosen["faults"],
        "clean": chosen["clean"],
        "score": chosen["score"] if chosen["clean"] else min(chosen["score"], rules["score"]),
        "cue": chosen["cue"] or rules["cue"],
        "model_label": model["label"],
        "rule_label": rules["label"],
        "model_method": model["method"],
    }
