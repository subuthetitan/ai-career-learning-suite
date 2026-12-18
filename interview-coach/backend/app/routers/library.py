from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel

from ..core.activity import log_activity
from ..core.db import current_profile_id, get_db, jl, one, rows
from ..core.mastery import record_evidence
from ..core.taxonomy import valid_skill
from ..library import loader

router = APIRouter(prefix="/api/library", tags=["library"])


def _progress(profile_id: str | None) -> dict[str, dict]:
    if not profile_id:
        return {}
    with get_db() as db:
        return {r["topic_key"]: {"studied": bool(r["studied"]), "selfcheck": jl(r["selfcheck"], {})}
                for r in rows(db, "SELECT * FROM library_progress WHERE profile_id=?", (profile_id,))}


@router.get("")
def index(x_profile_id: str | None = Header(default=None)):
    prog = _progress(x_profile_id)
    areas = loader.index()
    total = studied = 0
    for a in areas:
        for t in a["topics"]:
            p = prog.get(t["key"], {})
            t["studied"] = bool(p.get("studied"))
            t["checks_done"] = len(p.get("selfcheck", {}))
            total += 1
            studied += t["studied"]
    return {"areas": areas, "total": total, "studied": studied}


@router.get("/search")
def search(q: str = Query(min_length=2, max_length=80)):
    return {"query": q, "results": loader.search(q)}


@router.get("/topics/{area}/{slug}")
def topic(area: str, slug: str, x_profile_id: str | None = Header(default=None)):
    t = loader.get_topic(area, slug)
    if not t:
        raise HTTPException(404, "Topic not found")
    p = _progress(x_profile_id).get(t["key"], {})
    # model answers are only returned by /selfcheck after the learner commits a rating
    checks = [{"index": i, "q": c["q"]} for i, c in enumerate(t["self_check"])]
    return {**{k: v for k, v in t.items() if k != "self_check"}, "self_check": checks,
            "studied": bool(p.get("studied")), "selfcheck_results": p.get("selfcheck", {})}


class StudiedIn(BaseModel):
    key: str
    studied: bool = True


@router.post("/studied")
def mark_studied(body: StudiedIn, pid: str = Depends(current_profile_id)):
    area, _, slug = body.key.partition("/")
    t = loader.get_topic(area, slug)
    if not t:
        raise HTTPException(404, "Topic not found")
    with get_db() as db:
        db.execute("""INSERT INTO library_progress(profile_id,topic_key,studied,updated_at) VALUES(?,?,?,datetime('now'))
                      ON CONFLICT(profile_id,topic_key) DO UPDATE SET studied=excluded.studied, updated_at=datetime('now')""",
                   (pid, t["key"], int(body.studied)))
        if body.studied:
            log_activity(db, pid, "library", f"Studied: {t['title']}", {"topic": t["key"]}, minutes=t["minutes"])
    return {"key": t["key"], "studied": body.studied}


class SelfCheckIn(BaseModel):
    key: str
    index: int
    rating: Literal["got_it", "partly", "missed"]


RATING_OUTCOME = {"got_it": 1.0, "partly": 0.5, "missed": 0.0}


@router.post("/selfcheck")
def selfcheck(body: SelfCheckIn, pid: str = Depends(current_profile_id)):
    """Return the model answer and record a *light* self-assessed evidence item (source 'quiz', weight 0.5).

    Self-ratings are not proof of mastery; the mastery model down-weights quiz evidence and the UI says so.
    """
    area, _, slug = body.key.partition("/")
    t = loader.get_topic(area, slug)
    if not t or not (0 <= body.index < len(t["self_check"])):
        raise HTTPException(404, "Self-check question not found")
    chk = t["self_check"][body.index]
    skill = next((s for s in t["skills"] if valid_skill(s)), None)
    outcome = RATING_OUTCOME[body.rating]
    with get_db() as db:
        row = one(db, "SELECT selfcheck FROM library_progress WHERE profile_id=? AND topic_key=?", (pid, t["key"]))
        sc = jl(row["selfcheck"], {}) if row else {}
        sc[str(body.index)] = body.rating
        db.execute("""INSERT INTO library_progress(profile_id,topic_key,studied,selfcheck,updated_at) VALUES(?,?,0,?,datetime('now'))
                      ON CONFLICT(profile_id,topic_key) DO UPDATE SET selfcheck=excluded.selfcheck, updated_at=datetime('now')""",
                   (pid, t["key"], json.dumps(sc)))
        mastery = None
        if skill:
            st = record_evidence(db, pid, skill, outcome, 1, "quiz",
                                 error_tag=None if outcome >= 0.5 else f"concept-gap:{t['slug']}",
                                 meta={"topic": t["key"], "question": body.index, "self_rated": body.rating})
            mastery = {"skill_id": skill, "score": round(st.score, 3)}
        log_activity(db, pid, "library", f"Self-check: {t['title']}", {"topic": t["key"], "rating": body.rating}, minutes=1)
    return {"answer": chk["a"], "rating": body.rating, "mastery": mastery,
            "note": "Self-assessed answers count as light evidence only."}
