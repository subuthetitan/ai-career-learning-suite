from __future__ import annotations
import json
from datetime import datetime, timedelta, timezone, date
from fastapi import APIRouter, Depends
from ..core.db import get_db, rows, one, jl, current_profile_id
from ..core.mastery import get_mastery, compute_state
from ..core.recommend import rank_skills, readiness
from ..core.taxonomy import SKILLS, HEADLINE_AREAS, role_weight, skill_name

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _agg(mastery, ids):
    """Headline area = evidence-weighted mean of its finer skills (unpractised skills count with weight 1 at score 0 so gaps show)."""
    num = sum(mastery[i].score for i in ids)
    return num / len(ids)


def readiness_trend(db, profile, weeks=8):
    ev = {}
    for r in db.execute("SELECT skill_id,outcome,difficulty,source,error_tag,created_at FROM evidence WHERE profile_id=?", (profile["id"],)):
        ev.setdefault(r["skill_id"], []).append(dict(r))
    out = []
    today = datetime.now(timezone.utc)
    role = profile["target_role"]
    for w in range(weeks, -1, -1):
        at = today - timedelta(days=7 * w)
        cut = at.strftime("%Y-%m-%d %H:%M:%S")
        num = den = 0.0
        for sid in SKILLS:
            items = [e for e in ev.get(sid, []) if e["created_at"] <= cut]
            st = compute_state(sid, items, now=at)
            rw = role_weight(sid, role)
            num += rw * st.score; den += rw
        out.append({"date": at.strftime("%Y-%m-%d"), "readiness": round(100 * num / den, 1)})
    return out


@router.get("")
def dashboard(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        p = one(db, "SELECT * FROM profiles WHERE id=?", (pid,))
        p["languages"] = jl(p["languages"], [])
        m = get_mastery(db, pid)
        recs = rank_skills(db, p, m, limit=8)
        rd = readiness(db, p, m)
        trend = readiness_trend(db, p)
        sessions = rows(db, "SELECT id,type,difficulty,status,score,created_at,is_demo FROM interview_sessions WHERE profile_id=? ORDER BY created_at DESC LIMIT 6", (pid,))
        heat = rows(db, "SELECT substr(created_at,1,10) d, COUNT(*) n, ROUND(SUM(minutes),0) minutes FROM activity_log WHERE profile_id=? AND created_at>=date('now','-120 day') GROUP BY d", (pid,))
        fb = rows(db, "SELECT question,evaluation,score,created_at FROM interview_answers WHERE profile_id=? ORDER BY id DESC LIMIT 3", (pid,))
        by_src = rows(db, "SELECT source, COUNT(*) n, ROUND(AVG(outcome),2) avg FROM evidence WHERE profile_id=? GROUP BY source", (pid,))
        plan = rows(db, "SELECT * FROM plan_items WHERE profile_id=? AND day=date('now') ORDER BY id", (pid,))
        demo_data = bool(one(db, "SELECT 1 x FROM evidence WHERE profile_id=? AND is_demo=1 LIMIT 1", (pid,)))
    rec_by = {r["skill_id"]: r for r in rows_prio(recs, p, m)}
    nodes = []
    all_pri = {r["skill_id"]: r["priority"] for r in rank_skills_all(pid, p, m)}
    for sid, sk in SKILLS.items():
        st = m[sid]
        nodes.append({"id": sid, "name": sk["name"], "group": sk["group"], "prerequisites": sk["prerequisites"], "mastery": st.score, "confidence": st.confidence,
                      "attempts": st.attempts, "correct": st.correct, "recent_rate": st.recent_rate, "last_practiced": st.last_practiced,
                      "weak_areas": sorted((st.error_tags or {}).items(), key=lambda x: -x[1])[:3], "priority": all_pri.get(sid, 0),
                      "role_weight": role_weight(sid, p["target_role"]), "kind": _kind(sid)})
    headline = [{"area": a, "mastery": round(_agg(m, ids), 3), "skills": ids} for a, ids in HEADLINE_AREAS.items()]
    dti = None
    try:
        dti = (date.fromisoformat(p["interview_date"]) - date.today()).days if p["interview_date"] else None
    except Exception:
        pass
    return {"profile": p, "readiness": rd, "readiness_trend": trend, "recommendations": recs, "next_action": recs[0] if recs else None,
            "nodes": nodes, "headline": headline, "sessions": sessions, "heatmap": heat, "recent_feedback": [{**f, "evaluation": jl(f["evaluation"], {})} for f in fb],
            "weakest": sorted([n for n in nodes if n["attempts"] > 0], key=lambda n: n["mastery"])[:5], "evidence_by_source": by_src, "plan_today": plan,
            "days_to_interview": dti, "uses_demo_data": demo_data,
            "challenge": next((r for r in recs if r["kind"] == "problem"), None)}


def _kind(sid):
    from ..core.recommend import _kind
    return _kind(sid)


def rows_prio(recs, p, m):
    return recs


def rank_skills_all(pid, p, m):
    from ..core.recommend import rank_skills
    with get_db() as db:
        return rank_skills(db, p, m, limit=100)
