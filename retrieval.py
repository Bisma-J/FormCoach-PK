"""Hybrid retrieval over original training notes, with citations."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from nlp import MUSCLES, detect_muscle, normalize_text

ROOT = Path(__file__).resolve().parent
KNOWLEDGE_DIR = ROOT / "knowledge"


def _note_files() -> list[Path]:
    return sorted(KNOWLEDGE_DIR.glob("*.md"))


def build_chunks() -> list[dict[str, str]]:
    chunks: list[dict[str, str]] = []
    for path in _note_files():
        guide = path.read_text(encoding="utf-8")
        for block in re.split(r"\n## ", guide):
            text = block.strip()
            if text:
                chunks.append({"source": path.name, "text": text})
    for muscle in MUSCLES:
        text = " ".join(
            [
                muscle["title_en"],
                muscle["title_ur"],
                " ".join(muscle["names"]),
                muscle["role_en"],
                muscle["role_ur"],
                muscle["frequency_en"],
                muscle["frequency_ur"],
                muscle["warmup_en"],
                " ".join(item["name"] for item in muscle["gym"] + muscle["home"]),
                " ".join(muscle["mistakes_en"]),
            ]
        )
        chunks.append({"source": f"{muscle['id']}.json", "text": text, "muscle_id": muscle["id"]})
    return chunks


CHUNKS = build_chunks()
VECTORIZER = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
MATRIX = VECTORIZER.fit_transform([chunk["text"] for chunk in CHUNKS])


def _keyword_score(query: str, text: str) -> float:
    query_tokens = set(re.findall(r"[a-z0-9\-]+", normalize_text(query)))
    text_tokens = set(re.findall(r"[a-z0-9\-]+", text.lower()))
    if not query_tokens:
        return 0.0
    return len(query_tokens & text_tokens) / len(query_tokens)


def retrieve(query: str, k: int = 3) -> list[dict[str, Any]]:
    query_vec = VECTORIZER.transform([normalize_text(query)])
    tfidf_scores = cosine_similarity(query_vec, MATRIX)[0]
    muscle = detect_muscle(query)
    ranked: list[tuple[int, float]] = []
    for index, chunk in enumerate(CHUNKS):
        keyword = _keyword_score(query, chunk["text"])
        boost = 0.18 if muscle and chunk.get("muscle_id") == muscle["id"] else 0.0
        score = 0.65 * float(tfidf_scores[index]) + 0.35 * keyword + boost
        ranked.append((index, score))
    ranked.sort(key=lambda item: item[1], reverse=True)
    results = []
    for index, score in ranked[:k]:
        chunk = dict(CHUNKS[index])
        chunk["score"] = round(float(score), 3)
        results.append(chunk)
    return results


def keyword_baseline(query: str, k: int = 3) -> list[dict[str, Any]]:
    ranked = []
    for index, chunk in enumerate(CHUNKS):
        ranked.append((index, _keyword_score(query, chunk["text"])))
    ranked.sort(key=lambda item: item[1], reverse=True)
    results = []
    for index, score in ranked[:k]:
        chunk = dict(CHUNKS[index])
        chunk["score"] = round(float(score), 3)
        results.append(chunk)
    return results
