from __future__ import annotations
import json, uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from ..core.db import get_db, rows, one, jl, current_profile_id
from ..core.taxonomy import ROLES, ROLE_LABELS

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    education: str = Field("B.E. Computer Science", max_length=80)
    year: str = Field("3rd year", max_length=30)
    college: str = Field("", max_length=120)
    languages: list[str] = []
    existing_skills: list[str] = []
    target_role: str = "software-engineer"
    experience: str = "student"
    interview_date: str | None = None
    minutes_per_day: int = Field(60, ge=10, le=480)
    confidence: int = Field(3, ge=1, le=5)
    preferred_type: str = "technical"


def _out(r: dict) -> dict:
    r["languages"] = jl(r.get("languages"), [])
    r["existing_skills"] = jl(r.get("existing_skills"), [])
    return r


@router.get("")
def list_profiles():
    with get_db() as db:
        return [_out(r) for r in rows(db, "SELECT * FROM profiles ORDER BY is_demo DESC, created_at")]


@router.get("/roles")
def roles():
    return [{"id": r, "label": ROLE_LABELS[r]} for r in ROLES]


@router.post("")
def create(p: ProfileIn):
    if p.target_role not in ROLES:
        raise HTTPException(422, "unknown target_role")
    pid = "p_" + uuid.uuid4().hex[:10]
    with get_db() as db:
        db.execute("""INSERT INTO profiles(id,name,education,year,college,languages,existing_skills,target_role,experience,interview_date,minutes_per_day,confidence,preferred_type,is_demo)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                   (pid, p.name, p.education, p.year, p.college, json.dumps(p.languages), json.dumps(p.existing_skills),
                    p.target_role, p.experience, p.interview_date, p.minutes_per_day, p.confidence, p.preferred_type))
        # self-declared skills are stored as very light self evidence (cannot exceed an unproven level)
        from ..core.mastery import record_evidence
        from ..core.taxonomy import valid_skill
        for s in p.existing_skills:
            if valid_skill(s):
                record_evidence(db, pid, s, 0.6, 1, "self", meta={"declared": True})
        return _out(one(db, "SELECT * FROM profiles WHERE id=?", (pid,)))


@router.get("/me")
def me(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return _out(one(db, "SELECT * FROM profiles WHERE id=?", (pid,)))


@router.put("/me")
def update(p: ProfileIn, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        db.execute("""UPDATE profiles SET name=?,education=?,year=?,college=?,languages=?,existing_skills=?,target_role=?,experience=?,
                      interview_date=?,minutes_per_day=?,confidence=?,preferred_type=? WHERE id=?""",
                   (p.name, p.education, p.year, p.college, json.dumps(p.languages), json.dumps(p.existing_skills), p.target_role,
                    p.experience, p.interview_date, p.minutes_per_day, p.confidence, p.preferred_type, pid))
        return _out(one(db, "SELECT * FROM profiles WHERE id=?", (pid,)))


@router.delete("/me")
def delete(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        for t in ("mastery", "evidence", "activity_log", "agent_events", "interview_answers", "interview_sessions", "plan_items", "srs_items"):
            db.execute(f"DELETE FROM {t} WHERE profile_id=?", (pid,))
        db.execute("DELETE FROM profiles WHERE id=?", (pid,))
    return {"deleted": pid}
