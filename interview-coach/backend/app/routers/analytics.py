from __future__ import annotations
import csv, io, json
from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from ..core.db import get_db, rows, one, jl, current_profile_id
from ..core.mastery import get_mastery
from ..core.taxonomy import skill_name, SKILLS

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

EXPLAIN = {
    "scores_over_time": "Average evidence outcome (0-100) per week across all sources, plus finished mock-interview scores.",
    "topic_performance": "Mastery per skill: evidence-weighted success with recency decay (half-life 30 days) and a prior K=2.5 so few attempts never imply mastery.",
    "repeated_mistakes": "Error tags recorded on low-outcome evidence (<50%), counted per skill. Tags come from rubric gaps, failing tests and design checks.",
    "difficulty_progression": "Average difficulty (1-3) of attempted evidence per week.",
    "time_practiced": "Sum of minutes logged in the activity log per week (interviews log estimated minutes; code/design log session time).",
    "plan_completion": "Completed plan items / total plan items in the selected window.",
    "skill_coverage": "Share of the 27 taxonomy skills with at least one evidence item.",
    "comparison": "This period vs the previous period of equal length (average outcome and minutes).",
}


def _since(days):
    return (date.today() - timedelta(days=days)).isoformat()


def compute(pid: str, days: int):
    with get_db() as db:
        s = _since(days)
        prev = _since(days * 2)
        weekly = rows(db, """SELECT strftime('%Y-W%W', created_at) wk, MIN(substr(created_at,1,10)) start, ROUND(100*AVG(outcome),1) avg_score, ROUND(AVG(difficulty),2) avg_diff, COUNT(*) n
                             FROM evidence WHERE profile_id=? AND substr(created_at,1,10)>=? GROUP BY wk ORDER BY wk""", (pid, s))
        mins = rows(db, "SELECT strftime('%Y-W%W', created_at) wk, ROUND(SUM(minutes),0) minutes FROM activity_log WHERE profile_id=? AND substr(created_at,1,10)>=? GROUP BY wk ORDER BY wk", (pid, s))
        by_src = rows(db, "SELECT source, COUNT(*) n, ROUND(100*AVG(outcome),1) avg_score FROM evidence WHERE profile_id=? AND substr(created_at,1,10)>=? GROUP BY source", (pid, s))
        iv = rows(db, "SELECT substr(created_at,1,10) date, type, score FROM interview_sessions WHERE profile_id=? AND status='finished' AND substr(created_at,1,10)>=? ORDER BY created_at", (pid, s))
        mistakes = rows(db, "SELECT skill_id, error_tag tag, COUNT(*) n FROM evidence WHERE profile_id=? AND error_tag IS NOT NULL AND substr(created_at,1,10)>=? GROUP BY skill_id,error_tag ORDER BY n DESC LIMIT 12", (pid, s))
        plan = one(db, "SELECT COUNT(*) n, COALESCE(SUM(done),0) d FROM plan_items WHERE profile_id=? AND day>=? AND day<=date('now')", (pid, s))
        cur = one(db, "SELECT ROUND(100*AVG(outcome),1) a, COUNT(*) n FROM evidence WHERE profile_id=? AND substr(created_at,1,10)>=?", (pid, s))
        prv = one(db, "SELECT ROUND(100*AVG(outcome),1) a, COUNT(*) n FROM evidence WHERE profile_id=? AND substr(created_at,1,10)>=? AND substr(created_at,1,10)<?", (pid, prev, s))
        curm = one(db, "SELECT COALESCE(SUM(minutes),0) m FROM activity_log WHERE profile_id=? AND substr(created_at,1,10)>=?", (pid, s))["m"]
        prvm = one(db, "SELECT COALESCE(SUM(minutes),0) m FROM activity_log WHERE profile_id=? AND substr(created_at,1,10)>=? AND substr(created_at,1,10)<?", (pid, prev, s))["m"]
        coding = rows(db, "SELECT substr(created_at,1,10) date, ROUND(100*outcome,0) score, skill_id FROM evidence WHERE profile_id=? AND source='coding' AND substr(created_at,1,10)>=? ORDER BY created_at", (pid, s))
        m = get_mastery(db, pid)
    topics = sorted([{"skill_id": k, "name": skill_name(k), "mastery": round(v.score * 100), "attempts": v.attempts, "confidence": round(v.confidence * 100)} for k, v in m.items()], key=lambda x: -x["mastery"])
    covered = sum(1 for v in m.values() if v.attempts)
    insights = []
    practiced = [t for t in topics if t["attempts"] >= 3]
    if practiced:
        w = min(practiced, key=lambda t: t["mastery"])
        insights.append({"title": f"Weakest practised area: {w['name']}", "detail": f"Mastery {w['mastery']}% after {w['attempts']} attempts. Prioritise it in the next plan.", "tone": "amber"})
        b = max(practiced, key=lambda t: t["mastery"])
        insights.append({"title": f"Strongest area: {b['name']}", "detail": f"Mastery {b['mastery']}% (confidence {b['confidence']}%). Maintain with occasional revision.", "tone": "green"})
    if mistakes:
        x = mistakes[0]
        insights.append({"title": f"Repeated mistake: {x['tag']}", "detail": f"Recorded {x['n']} times on {skill_name(x['skill_id'])}.", "tone": "red"})
    if cur["n"] and prv["n"] and cur["a"] is not None and prv["a"] is not None:
        d = round(cur["a"] - prv["a"], 1)
        insights.append({"title": "Score trend " + ("up" if d >= 0 else "down"), "detail": f"Average outcome {cur['a']}% vs {prv['a']}% in the previous {days} days ({d:+}).", "tone": "green" if d >= 0 else "amber"})
    if covered < len(SKILLS) * 0.6:
        insights.append({"title": "Coverage gap", "detail": f"Only {covered} of {len(SKILLS)} skills have evidence. Broaden practice before going deep.", "tone": "blue"})
    if plan["n"]:
        insights.append({"title": "Plan completion", "detail": f"{plan['d']} of {plan['n']} planned items done in this window.", "tone": "blue"})
    return {"days": days, "weekly": weekly, "minutes": mins, "by_source": by_src, "interviews": iv, "mistakes": [{**x, "skill": skill_name(x["skill_id"])} for x in mistakes],
            "topics": topics, "coverage": {"covered": covered, "total": len(SKILLS)}, "plan": {"total": plan["n"], "done": plan["d"]},
            "comparison": {"current": {"avg": cur["a"], "n": cur["n"], "minutes": curm}, "previous": {"avg": prv["a"], "n": prv["n"], "minutes": prvm}},
            "coding": coding, "insights": insights, "explanations": EXPLAIN}


@router.get("")
def analytics(days: int = Query(30, ge=7, le=365), pid: str = Depends(current_profile_id)):
    return compute(pid, days)


@router.get("/export.csv")
def export_csv(days: int = Query(30, ge=7, le=365), pid: str = Depends(current_profile_id)):
    a = compute(pid, days)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["section", "label", "value", "extra"])
    for t in a["topics"]:
        w.writerow(["topic_mastery", t["name"], t["mastery"], f"attempts={t['attempts']};confidence={t['confidence']}"])
    for x in a["weekly"]:
        w.writerow(["weekly_avg_score", x["wk"], x["avg_score"], f"n={x['n']};avg_difficulty={x['avg_diff']}"])
    for x in a["minutes"]:
        w.writerow(["weekly_minutes", x["wk"], x["minutes"], ""])
    for x in a["interviews"]:
        w.writerow(["interview", x["date"], x["score"], x["type"]])
    for x in a["mistakes"]:
        w.writerow(["repeated_mistake", x["skill"], x["n"], x["tag"]])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="forge-analytics-{days}d.csv"'})
