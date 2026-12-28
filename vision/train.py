"""Train the form classifier and compare it with the rule baseline."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score

from vision.dataset import LABELS, build_dataset, split_dataset, xy
from vision.rules import classify_rules

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "data" / "models"
MODEL_PATH = MODEL_DIR / "form_classifier.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"


def _maybe_xgb():
    try:
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.1,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="multi:softprob",
            eval_metric="mlogloss",
            n_jobs=2,
        )
    except Exception:
        return None


def train() -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_dataset()
    splits = split_dataset(rows)
    x_train, y_train = xy(splits["train"])
    x_test, y_test = xy(splits["test"])

    label_to_id = {label: index for index, label in enumerate(LABELS)}
    model = _maybe_xgb()
    model_name = "xgboost"
    if model is None:
        model = RandomForestClassifier(n_estimators=160, random_state=19, class_weight="balanced")
        model_name = "random_forest"
        model.fit(x_train, y_train)
        pred = list(model.predict(x_test))
    else:
        y_train_ids = [label_to_id[label] for label in y_train]
        model.fit(x_train, y_train_ids)
        pred_ids = model.predict(x_test)
        pred = [LABELS[int(index)] for index in pred_ids]

    rule_pred = [classify_rules(row)["label"] for row in splits["test"]]
    metrics = {
        "model_name": model_name,
        "n_train": len(splits["train"]),
        "n_val": len(splits["val"]),
        "n_test": len(splits["test"]),
        "classifier": {
            "precision": round(float(precision_score(y_test, pred, average="macro", zero_division=0)), 3),
            "recall": round(float(recall_score(y_test, pred, average="macro", zero_division=0)), 3),
            "f1": round(float(f1_score(y_test, pred, average="macro", zero_division=0)), 3),
            "report": classification_report(y_test, pred, zero_division=0, output_dict=True),
            "confusion_matrix": confusion_matrix(y_test, pred, labels=LABELS).tolist(),
            "labels": LABELS,
        },
        "rules": {
            "precision": round(float(precision_score(y_test, rule_pred, average="macro", zero_division=0)), 3),
            "recall": round(float(recall_score(y_test, rule_pred, average="macro", zero_division=0)), 3),
            "f1": round(float(f1_score(y_test, rule_pred, average="macro", zero_division=0)), 3),
            "confusion_matrix": confusion_matrix(y_test, rule_pred, labels=LABELS).tolist(),
        },
        "test_label_counts": dict(Counter(y_test)),
        "note": "Held-out synthetic reps with angle noise. Public video extraction can replace this set later.",
    }
    joblib.dump({"model": model, "model_name": model_name, "labels": LABELS}, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    result = train()
    print(json.dumps({k: result[k] for k in ["model_name", "n_test", "classifier", "rules"] if k in result}, indent=2)[:2000])
    print("saved", MODEL_PATH)
