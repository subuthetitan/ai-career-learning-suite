"""Roadmap generation from exam date, daily time, mastery and prerequisite dependencies. Pure deterministic logic."""
from __future__ import annotations

import datetime as dt

from .. import db
from . import knowledge, learner

MIN_SESSION, MAX_SESSION = 15, 45


def _today() -> dt.date:
    return dt.date.today()


def build_plan(pid: str, sid: str, today: dt.date | None = None) -> dict:
    today = today or _today()
    prof = learner.get_profile(pid)
    daily = int(prof["daily_minutes"] or 60)
    if prof["exam_date"]:
        try:
            exam = dt.date.fromisoformat(prof["exam_date"])
        except ValueError:
            exam = today + dt.timedelta(days=14)
    else:
        exam = today + dt.timedelta(days=14)
    days = max(1, min(60, (exam - today).days))
    # keep history; replace future planned sessions
    before = {(r["topic_id"], r["kind"]) for r in db.q(
        "SELECT topic_id, kind FROM plan_sessions WHERE profile_id=? AND subject_id=? AND status='planned' AND day>=?",
        (pid, sid, today.isoformat()))}
    db.x("DELETE FROM plan_sessions WHERE profile_id=? AND subject_id=? AND status='planned' AND day>=?",
         (pid, sid, today.isoformat()))
    mm = learner.mastery_map(pid, sid)
    topics = {t["id"]: t for t in knowledge.topics(sid)}
    if not topics:
        return {"sessions": [], "summary": {"note": "No topics yet. Upload material first."}}
    order = knowledge.topological_order(sid)
    need = {t: max(0.05, 1 - mm[t]["mastery"]) for t in order}
    # prerequisites of weak topics are boosted: fix foundations first
    boost = set()
    for t in order:
        if mm[t]["status"] == "weak":
            boost.update(p for p in knowledge.prereq_closure(sid, t) if mm[p]["mastery"] < 0.7)
    for p in boost:
        need[p] = min(1.0, need[p] + 0.2)
    revision_days = 0 if days < 4 else max(1, round(days * 0.2))
    study_days = days - revision_days
    capacity = max(1, study_days) * daily
    wanted = {t: need[t] * 60 for t in order if need[t] >= 0.12}
    total_wanted = sum(wanted.values()) or 1
    base_scale = min(1.0, capacity / total_wanted)

    def lay(scale: float):
        alloc = {t: max(10, round(m * scale / 5) * 5) for t, m in wanted.items()}
        out, day_idx, left, ok = [], 0, daily, True
        for t in order:
            if t not in alloc:
                continue
            mins = alloc[t]
            while mins > 0:
                if day_idx >= max(1, study_days):
                    ok = False
                    break
                chunk = min(mins, MAX_SESSION, left)
                if chunk < 10 and mins >= 10:
                    day_idx += 1
                    left = daily
                    continue
                chunk = min(chunk, mins)
                m = mm[t]
                kind = "learn" if m["attempts"] == 0 or m["mastery"] < 0.35 else "practice"
                gaps = learner.prerequisite_gaps(sid, t, mm)
                reason = (f"Mastery {m['mastery']:.0%}" + (f" ({m['attempts']} attempts)" if m["attempts"] else " (no evidence yet)") +
                          ("; foundation for weak topics" if t in boost else "") +
                          (f"; prerequisite gap in {', '.join(g['name'] for g in gaps)}" if gaps else "") +
                          (". Scaled down to fit your available time." if scale < 1 else "."))
                out.append({"day": (today + dt.timedelta(days=day_idx)).isoformat(), "topic_id": t, "minutes": int(chunk),
                            "kind": kind, "reason": reason})
                mins -= chunk
                left -= chunk
                if left < 10:
                    day_idx += 1
                    left = daily
            if not ok:
                break
        return out, ok

    scale = base_scale
    for _ in range(12):
        sessions, ok = lay(scale)
        if ok:
            break
        scale *= 0.88
    # revision phase: weakest topics, mixed practice test on the last day
    weakest = sorted(order, key=lambda t: mm[t]["mastery"])[:max(3, min(8, len(order) // 3))]
    for r in range(revision_days):
        day = today + dt.timedelta(days=study_days + r)
        per = max(10, daily // max(1, min(3, len(weakest))))
        for t in weakest[(r * 3) % len(weakest):][:3]:
            sessions.append({"day": day.isoformat(), "topic_id": t, "minutes": int(per),
                             "kind": "test" if r == revision_days - 1 and t == weakest[(r * 3) % len(weakest)] else "revise",
                             "reason": f"Final-phase revision of a weaker topic (mastery {mm[t]['mastery']:.0%})."})
    with db.tx() as c:
        for s in sessions:
            c.execute("INSERT INTO plan_sessions(profile_id,subject_id,day,topic_id,minutes,kind,status,reason,created) VALUES(?,?,?,?,?,?, 'planned', ?, ?)",
                      (pid, sid, s["day"], s["topic_id"], s["minutes"], s["kind"], s["reason"], db.now()))
    after = {(s["topic_id"], s["kind"]) for s in sessions}
    names = {k: v["name"] for k, v in topics.items()}
    return {"sessions": get_plan(pid, sid)["sessions"],
            "summary": {"days": days, "exam_date": exam.isoformat(), "daily_minutes": daily, "revision_days": revision_days,
                        "time_constrained": scale < 1.0, "planned_minutes": sum(s["minutes"] for s in sessions),
                        "added": sorted(f"{names[t]} ({k})" for t, k in after - before)[:12],
                        "removed": sorted(f"{names[t]} ({k})" for t, k in before - after)[:12]}}


def get_plan(pid: str, sid: str) -> dict:
    names = {t["id"]: t["name"] for t in knowledge.topics(sid)}
    rows = db.q("SELECT * FROM plan_sessions WHERE profile_id=? AND subject_id=? ORDER BY day, id", (pid, sid))
    for r in rows:
        r["topic_name"] = names.get(r["topic_id"], r["topic_id"])
    done = sum(1 for r in rows if r["status"] == "done")
    return {"sessions": rows, "done": done, "total": len(rows)}


def complete_session(pid: str, sess_id: int, minutes: int | None = None) -> dict:
    s = db.q1("SELECT * FROM plan_sessions WHERE id=? AND profile_id=?", (sess_id, pid))
    if not s:
        raise KeyError("session")
    mins = minutes or s["minutes"]
    db.x("UPDATE plan_sessions SET status='done' WHERE id=?", (sess_id,))
    learner.log_study(pid, s["subject_id"], s["topic_id"], mins, s["kind"])
    if s["kind"] in ("revise", "test"):
        db.x("INSERT INTO revision_log(profile_id,subject_id,topic_id,kind,ts) VALUES(?,?,?,?,?)",
             (pid, s["subject_id"], s["topic_id"], s["kind"], db.now()))
    return db.q1("SELECT * FROM plan_sessions WHERE id=?", (sess_id,))  # type: ignore[return-value]


def reschedule_session(pid: str, sess_id: int) -> dict:
    s = db.q1("SELECT * FROM plan_sessions WHERE id=? AND profile_id=?", (sess_id, pid))
    if not s:
        raise KeyError("session")
    day = dt.date.fromisoformat(s["day"]) + dt.timedelta(days=1)
    db.x("UPDATE plan_sessions SET day=?, reason=? WHERE id=?",
         (day.isoformat(), (s["reason"] or "") + " [rescheduled by you]", sess_id))
    return db.q1("SELECT * FROM plan_sessions WHERE id=?", (sess_id,))  # type: ignore[return-value]


def todays_sessions(pid: str, sid: str) -> list[dict]:
    t = _today().isoformat()
    return [s for s in get_plan(pid, sid)["sessions"] if s["day"] <= t and s["status"] == "planned"]
