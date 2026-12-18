from __future__ import annotations
import json
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from ..core.db import get_db, rows, one, jl, current_profile_id
from ..core.mastery import get_mastery
from ..core.recommend import rank_skills
from ..core.activity import emit_event, log_activity
from ..core.taxonomy import SKILLS, skill_name

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])
TARGET = 0.7


def _today():
    return date.today().isoformat()


def build_plan(db, p: dict, replace: bool = True) -> list[dict]:
    """Daily plan = due spaced-repetition items + top-ranked recommendations that fit the time budget.
    Reattempts: skills with recurring mistakes are marked as reattempt. Never random."""
    budget = p["minutes_per_day"]
    day = _today()
    if replace:
        db.execute("DELETE FROM plan_items WHERE profile_id=? AND day=? AND done=0", (p["id"], day))
    kept = rows(db, "SELECT * FROM plan_items WHERE profile_id=? AND day=?", (p["id"], day))
    used = sum(k["minutes"] for k in kept)
    existing = {k["ref"] for k in kept}
    out = []
    due = rows(db, "SELECT * FROM srs_items WHERE profile_id=? AND due<=? ORDER BY due LIMIT 3", (p["id"], day))
    for d in due:
        if used + 10 > budget or d["topic"] in existing:
            continue
        db.execute("INSERT INTO plan_items(profile_id,day,title,kind,ref,skill_ids,minutes,why) VALUES(?,?,?,?,?,?,?,?)",
                   (p["id"], day, f"Revise: {d['topic']}", "topic", d["topic"], json.dumps([d["skill_id"]]), 10,
                    f"Spaced repetition: due today (interval {d['interval_days']:.0f}d, {d['lapses']} lapse(s))."))
        used += 10
    for r in rank_skills(db, p, limit=10):
        mins = 30 if r["kind"] in ("problem", "design", "interview") else 20
        if used + mins > budget:
            if used + 10 <= budget:
                mins = budget - used
            else:
                continue
        if r["skill_id"] in existing:
            continue
        pre = "Reattempt: " if r["factors"]["mistakes"] > 0.4 else "Practice: "
        db.execute("INSERT INTO plan_items(profile_id,day,title,kind,ref,skill_ids,minutes,why) VALUES(?,?,?,?,?,?,?,?)",
                   (p["id"], day, pre + r["title"], r["kind"], r["ref"], json.dumps(r["skill_ids"]), mins, r["why"]))
        used += mins
        existing.add(r["skill_id"])
        if used >= budget - 5:
            break
    return rows(db, "SELECT * FROM plan_items WHERE profile_id=? AND day=? ORDER BY id", (p["id"], day))


def _fix(items):
    for i in items:
        i["skill_ids"] = jl(i["skill_ids"], [])
    return items


@router.get("/plan")
def plan(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        p = one(db, "SELECT * FROM profiles WHERE id=?", (pid,))
        items = rows(db, "SELECT * FROM plan_items WHERE profile_id=? AND day>=date('now') ORDER BY day,id", (pid,))
        if not any(i["day"] == _today() for i in items):
            build_plan(db, p, False)
            items = rows(db, "SELECT * FROM plan_items WHERE profile_id=? AND day>=date('now') ORDER BY day,id", (pid,))
        done7 = one(db, "SELECT COUNT(*) n, SUM(done) d FROM plan_items WHERE profile_id=? AND day>=date('now','-7 day') AND day<=date('now')", (pid,))
    return {"items": _fix(items), "completion_7d": (done7["d"] or 0) / done7["n"] if done7["n"] else 0, "minutes_per_day": p["minutes_per_day"]}


class GenIn(BaseModel):
    minutes_per_day: int | None = Field(None, ge=10, le=480)


@router.post("/plan/regenerate")
def regenerate(b: GenIn, pid: str = Depends(current_profile_id)):
    import time
    t0 = time.perf_counter()
    with get_db() as db:
        if b.minutes_per_day:
            db.execute("UPDATE profiles SET minutes_per_day=? WHERE id=?", (b.minutes_per_day, pid))
        p = one(db, "SELECT * FROM profiles WHERE id=?", (pid,))
        items = build_plan(db, p, True)
        emit_event(db, pid, "plan_" + str(int(t0)), "planner-agent", "done", "recommend.rank_skills + srs", f"Rebuilt daily plan: {len(items)} items within {p['minutes_per_day']} min",
                   (time.perf_counter() - t0) * 1000, "plan updated")
    return {"items": _fix(items)}


@router.post("/plan/{item_id}/done")
def done(item_id: int, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        it = one(db, "SELECT * FROM plan_items WHERE id=? AND profile_id=?", (item_id, pid))
        if not it:
            raise HTTPException(404)
        db.execute("UPDATE plan_items SET done=1-done WHERE id=?", (item_id,))
        if not it["done"]:
            log_activity(db, pid, "plan", f"Completed plan item: {it['title']}", {"item": item_id}, minutes=it["minutes"])
    return {"ok": True}


@router.post("/plan/{item_id}/reschedule")
def reschedule(item_id: int, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        it = one(db, "SELECT * FROM plan_items WHERE id=? AND profile_id=?", (item_id, pid))
        if not it:
            raise HTTPException(404)
        nd = (date.fromisoformat(it["day"]) + timedelta(days=1)).isoformat()
        db.execute("UPDATE plan_items SET day=? WHERE id=?", (nd, item_id))
    return {"day": nd}


@router.get("/roadmap")
def roadmap(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        p = one(db, "SELECT * FROM profiles WHERE id=?", (pid,))
        m = get_mastery(db, pid)
        recs = rank_skills(db, p, m, limit=30)
    try:
        dti = (date.fromisoformat(p["interview_date"]) - date.today()).days if p["interview_date"] else None
    except Exception:
        dti = None
    weeks = max(2, min(12, (dti // 7) if dti and dti > 0 else 6))
    gaps = [r for r in recs if r["mastery"] < TARGET]
    foundation = [r for r in gaps if r["blocked_by"] or r["skill_id"] in ("complexity", "ds-arrays", "ds-strings", "ds-hashing", "algo-sorting")]
    core = [r for r in gaps if r not in foundation][:8]
    phases = [("Foundations", max(1, weeks // 4), foundation[:5], "Close prerequisite gaps first so later topics stick."),
              ("Core practice", max(1, weeks // 2), core, "Highest-priority skills for your target role, ranked by deficit and importance."),
              ("Mock interviews & polish", max(1, weeks - weeks // 4 - weeks // 2), [r for r in recs if r["skill_id"] in ("system-design", "behavioral", "communication", "projects")][:4],
               "Timed mocks, system design and behavioural stories; revise weak concepts via spaced repetition.")]
    return {"days_to_interview": dti, "weeks": weeks, "target_mastery": TARGET, "phases": [
        {"name": n, "weeks": w, "description": d, "skills": [{"skill_id": r["skill_id"], "title": r["title"], "mastery": r["mastery"], "target": TARGET, "why": r["why"], "kind": r["kind"], "route": r["route"]} for r in rs]}
        for n, w, rs, d in phases]}


class Review(BaseModel):
    skill_id: str
    topic: str
    quality: int = Field(ge=0, le=5)


@router.get("/srs/due")
def srs_due(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return rows(db, "SELECT * FROM srs_items WHERE profile_id=? ORDER BY due", (pid,))


@router.post("/srs/review")
def srs_review(b: Review, pid: str = Depends(current_profile_id)):
    """SM-2: quality<3 resets interval; else interval = 1, 3, then interval*ease. ease += 0.1-(5-q)(0.08+(5-q)0.02), min 1.3."""
    with get_db() as db:
        it = one(db, "SELECT * FROM srs_items WHERE profile_id=? AND skill_id=? AND topic=?", (pid, b.skill_id, b.topic))
        if not it:
            raise HTTPException(404)
        q = b.quality
        ease = max(1.3, it["ease"] + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        if q < 3:
            reps, iv, lapses = 0, 1.0, it["lapses"] + 1
        else:
            reps = it["reps"] + 1
            iv = 1.0 if reps == 1 else 3.0 if reps == 2 else round(it["interval_days"] * ease, 1)
            lapses = it["lapses"]
        due = (date.today() + timedelta(days=max(1, round(iv)))).isoformat()
        db.execute("UPDATE srs_items SET ease=?,interval_days=?,due=?,reps=?,lapses=? WHERE profile_id=? AND skill_id=? AND topic=?", (ease, iv, due, reps, lapses, pid, b.skill_id, b.topic))
        from ..core.mastery import record_evidence
        record_evidence(db, pid, b.skill_id, q / 5, 1, "self")
    return {"due": due, "interval_days": iv, "ease": round(ease, 2)}
