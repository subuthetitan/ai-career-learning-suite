"""Ranked recommendations, never random. Every item carries a human-readable `why`.

priority(skill) = 100 * ( 0.35*deficit + 0.25*role_weight + 0.15*prereq_gap + 0.10*staleness
                          + 0.10*mistake_pressure + 0.05*urgency ) * readiness_gate
 deficit        = 1 - mastery.score                       (what is still unproven)
 role_weight    = importance of skill for target role (taxonomy)
 prereq_gap     = mean deficit of the skill's prerequisites (weak foundations are practised first):
                  skills whose prerequisites are < 0.25 mastered are down-weighted x0.6 so we recommend the prerequisite instead.
 staleness      = min(1, days_since_practice/21) if practised, 0.5 if never
 mistake_pressure = min(1, sum of recurring error tags / 4)
 urgency        = 1 - days_to_interview/60 clipped (only when an interview date is set), scaled by minutes/day (time budget).
"""
from __future__ import annotations
from datetime import datetime, timezone, date
from .taxonomy import SKILLS, role_weight, skill_name
from .mastery import get_mastery, _parse

KIND_BY_SKILL = {"system-design": "design", "os": "topic", "networks": "topic", "dbms": "topic", "oop": "topic",
                 "behavioral": "interview", "communication": "interview", "projects": "interview"}
ROUTE_BY_KIND = {"problem": "/coding", "design": "/design", "topic": "/library", "interview": "/interviews"}


def _kind(skill_id: str) -> str:
    if skill_id.startswith("lang-"):
        return "problem"
    return KIND_BY_SKILL.get(skill_id, "problem")


def _days_to(d: str | None):
    try:
        return (date.fromisoformat(d) - date.today()).days if d else None
    except Exception:
        return None


def rank_skills(db, profile: dict, mastery=None, limit: int = 8) -> list[dict]:
    mastery = mastery or get_mastery(db, profile["id"])
    role = profile.get("target_role") or "software-engineer"
    now = datetime.now(timezone.utc)
    dti = _days_to(profile.get("interview_date"))
    minutes = profile.get("minutes_per_day") or 60
    urgency = 0.0
    if dti is not None:
        urgency = max(0.0, min(1.0, 1 - dti / 60)) * min(1.0, minutes / 60)
    out = []
    for sid, sk in SKILLS.items():
        m = mastery[sid]
        deficit = 1 - m.score
        rw = role_weight(sid, role)
        pre = sk["prerequisites"]
        pgap = sum(1 - mastery[p].score for p in pre) / len(pre) if pre else 0.0
        weak_pre = [p for p in pre if mastery[p].score < 0.25 and mastery[p].attempts == 0 or mastery[p].score < 0.15]
        stale = 0.5 if not m.last_practiced else min(1.0, (now - _parse(m.last_practiced)).days / 21)
        mist = min(1.0, sum((m.error_tags or {}).values()) / 4)
        pr = 0.35 * deficit + 0.25 * rw + 0.15 * pgap + 0.10 * stale + 0.10 * mist + 0.05 * urgency
        if weak_pre and m.attempts < 2:
            pr *= 0.6
        reasons = []
        if m.attempts:
            reasons.append(f"you succeeded on {int(m.correct)} of {m.attempts} recorded attempts (mastery {m.score:.0%}, confidence {m.confidence:.0%})")
        else:
            reasons.append("no evidence yet, so this skill is unproven")
        if rw >= 0.7:
            reasons.append(f"it is highly relevant to your {role.replace('-', ' ')} target")
        if m.error_tags:
            top = max(m.error_tags, key=m.error_tags.get)
            reasons.append(f"you repeatedly hit '{top}' mistakes")
        if m.last_practiced and stale >= 0.7:
            reasons.append("it has not been practised recently")
        if dti is not None and 0 <= dti <= 30:
            reasons.append(f"your interview is in {dti} days")
        if weak_pre and m.attempts < 2:
            pass
        why = f"Practice {skill_name(sid)} next: " + "; ".join(reasons) + "."
        out.append({"skill_id": sid, "skill_ids": [sid], "title": skill_name(sid), "priority": round(pr * 100, 1),
                    "kind": _kind(sid), "ref": sid, "route": ROUTE_BY_KIND[_kind(sid)], "why": why,
                    "mastery": m.score, "confidence": m.confidence,
                    "factors": {"deficit": round(deficit, 2), "role_weight": rw, "prereq_gap": round(pgap, 2),
                                "staleness": round(stale, 2), "mistakes": round(mist, 2), "urgency": round(urgency, 2)},
                    "blocked_by": [p for p in weak_pre]})
    out.sort(key=lambda r: -r["priority"])
    return out[:limit]


def readiness(db, profile: dict, mastery=None) -> dict:
    """Role-weighted mastery. readiness = sum(rw*mastery)/sum(rw) over core skills, scaled 0..100.
    NOT a validated prediction of interview or employment outcomes."""
    mastery = mastery or get_mastery(db, profile["id"])
    role = profile.get("target_role") or "software-engineer"
    num = den = 0.0
    for sid in SKILLS:
        w = role_weight(sid, role)
        num += w * mastery[sid].score
        den += w
    return {"score": round(100 * num / den, 1) if den else 0.0, "role": role,
            "formula": "sum(role_weight*mastery)/sum(role_weight)", "disclaimer": "Practice-progress indicator only; not a validated prediction of hiring outcomes."}
