"""Curated, original question bank loader (backend/content/questions/*.json)."""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "content" / "questions"

TYPE_ALIASES = {"technical": "technical", "hr": "hr", "behavioral": "behavioral", "dsa": "dsa",
                "system-design": "system-design", "project": "project", "role-specific": "role-specific"}


@lru_cache(maxsize=1)
def load_bank() -> dict[str, dict]:
    out: dict[str, dict] = {}
    if DIR.exists():
        for f in sorted(DIR.glob("*.json")):
            for q in json.loads(f.read_text(encoding="utf-8")):
                out[q["id"]] = q
    return out


def get_question(qid: str) -> dict | None:
    return load_bank().get(qid)


def questions_for(types: list[str]) -> list[dict]:
    """Questions matching any listed type. 'mixed' / 'resume-based' handled by caller."""
    ts = set(types)
    return [q for q in load_bank().values() if ts & set(q.get("types", []))]


def public_view(q: dict) -> dict:
    """What the candidate may see before answering: never the rubric/model answer."""
    return {"id": q["id"], "topic": q["topic"], "difficulty": q["difficulty"], "question": q["question"],
            "skill_ids": q["skill_ids"], "star": bool(q.get("star"))}
