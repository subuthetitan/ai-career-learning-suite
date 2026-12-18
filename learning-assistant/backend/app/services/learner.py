"""Learner model: profiles, evidence-weighted mastery with time decay, error tags, prerequisite-gap
detection, 'what next' recommendation with explicit reasons, and clearly-labelled synthetic demo data."""
from __future__ import annotations

import random
import time
from collections import Counter, defaultdict

from .. import db
from . import knowledge

PRIOR, PRIOR_W, HALF_LIFE_DAYS = 0.30, 1.0, 21.0
DIFF_W = {"easy": 0.8, "medium": 1.0, "hard": 1.3}
WEAK, STRONG = 0.45, 0.70
DAY = 86400.0

DEMO_ID, ME_ID = "demo", "me"


def ensure_profiles() -> None:
    db.x("INSERT OR IGNORE INTO profiles(id,name,demo,daily_minutes,created) VALUES(?,?,1,60,?)",
         (DEMO_ID, "Demo learner (synthetic data)", db.now()))
    db.x("INSERT OR IGNORE INTO profiles(id,name,demo,daily_minutes,created) VALUES(?,?,0,60,?)",
         (ME_ID, "My profile (empty)", db.now()))
    if not db.q1("SELECT 1 FROM attempts WHERE profile_id=? AND subject_id='cn' LIMIT 1", (DEMO_ID,)):
        seed_demo()


def profiles() -> list[dict]:
    return db.q("SELECT * FROM profiles ORDER BY demo DESC, created")


def get_profile(pid: str) -> dict:
    p = db.q1("SELECT * FROM profiles WHERE id=?", (pid,))
    if not p:
        raise KeyError("Unknown profile")
    return p


def create_profile(name: str) -> dict:
    import uuid
    pid = "p" + uuid.uuid4().hex[:8]
    db.x("INSERT INTO profiles(id,name,demo,daily_minutes,created) VALUES(?,?,0,60,?)", (pid, name.strip()[:60], db.now()))
    return get_profile(pid)


def update_profile(pid: str, exam_date: str | None, daily_minutes: int | None) -> dict:
    if exam_date is not None:
        db.x("UPDATE profiles SET exam_date=? WHERE id=?", (exam_date or None, pid))
    if daily_minutes is not None:
        db.x("UPDATE profiles SET daily_minutes=? WHERE id=?", (max(15, min(600, daily_minutes)), pid))
    return get_profile(pid)


# ------------------------------------------------------------------ mastery
def record_attempt(pid: str, sid: str, tid: str, score: float, kind: str, qid: str | None = None,
                   difficulty: str = "medium", error_tag: str | None = None, session: str | None = None,
                   ts: float | None = None, synthetic: bool = False) -> None:
    db.x("INSERT INTO attempts(profile_id,subject_id,topic_id,qid,kind,score,difficulty,error_tag,ts,session,synthetic) "
         "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
         (pid, sid, tid, qid, kind, max(0.0, min(1.0, score)), difficulty, error_tag, ts or db.now(), session, int(synthetic)))


def log_study(pid: str, sid: str, tid: str, minutes: float, kind: str, synthetic: bool = False, ts: float | None = None):
    db.x("INSERT INTO study_log(profile_id,subject_id,topic_id,minutes,kind,ts,synthetic) VALUES(?,?,?,?,?,?,?)",
         (pid, sid, tid, minutes, kind, ts or db.now(), int(synthetic)))


def set_confidence(pid: str, sid: str, tid: str, level: float) -> None:
    db.x("INSERT OR REPLACE INTO confidence(profile_id,subject_id,topic_id,level,ts) VALUES(?,?,?,?,?)",
         (pid, sid, tid, max(0.0, min(1.0, level)), db.now()))


def mastery_from(attempts: list[dict], confidence: float | None, now: float) -> dict:
    num, den, n = PRIOR * PRIOR_W, PRIOR_W, 0
    last = None
    for a in attempts:
        age = max(0.0, (now - a["ts"]) / DAY)
        w = DIFF_W.get(a["difficulty"] or "medium", 1.0) * (0.5 ** (age / HALF_LIFE_DAYS))
        num += w * a["score"]
        den += w
        n += 1
        last = max(last or 0, a["ts"])
    if confidence is not None:
        num += 0.5 * confidence
        den += 0.5
    m = num / den
    status = "unknown" if n == 0 else "weak" if m < WEAK else "developing" if m < STRONG else "strong"
    return {"mastery": round(m, 4), "attempts": n, "last_ts": last, "status": status,
            "effective_evidence": round(den - PRIOR_W - (0.5 if confidence is not None else 0), 3)}


def mastery_map(pid: str, sid: str, now: float | None = None) -> dict[str, dict]:
    now = now or db.now()
    by: dict[str, list[dict]] = defaultdict(list)
    for a in db.q("SELECT topic_id, score, difficulty, ts FROM attempts WHERE profile_id=? AND subject_id=?", (pid, sid)):
        by[a["topic_id"]].append(a)
    conf = {r["topic_id"]: r["level"] for r in db.q("SELECT topic_id, level FROM confidence WHERE profile_id=? AND subject_id=?", (pid, sid))}
    mins = {r["topic_id"]: r["m"] for r in db.q("SELECT topic_id, SUM(minutes) m FROM study_log WHERE profile_id=? AND subject_id=? GROUP BY topic_id", (pid, sid))}
    out = {}
    for tid in knowledge.topic_ids(sid):
        m = mastery_from(by.get(tid, []), conf.get(tid), now)
        m["confidence"] = conf.get(tid)
        m["study_minutes"] = round(mins.get(tid, 0) or 0, 1)
        out[tid] = m
    return out


def error_tags(pid: str, sid: str) -> list[dict]:
    rows = db.q("SELECT topic_id, error_tag, COUNT(*) n FROM attempts WHERE profile_id=? AND subject_id=? AND error_tag IS NOT NULL "
                "AND score<1 GROUP BY topic_id, error_tag ORDER BY n DESC", (pid, sid))
    return rows


def weak_topics(pid: str, sid: str, limit: int = 5) -> list[dict]:
    mm = mastery_map(pid, sid)
    names = {t["id"]: t["name"] for t in knowledge.topics(sid)}
    rows = [{"topic_id": k, "name": names[k], **v} for k, v in mm.items() if v["attempts"] > 0 and v["status"] in ("weak", "developing")]
    rows.sort(key=lambda r: r["mastery"])
    return rows[:limit]


# ------------------------------------------------------------------ prerequisite gaps and recommendation
def prerequisite_gaps(sid: str, tid: str, mm: dict[str, dict]) -> list[dict]:
    names = {t["id"]: t["name"] for t in knowledge.topics(sid)}
    gaps = []
    for p in knowledge.prereq_closure(sid, tid):  # deepest first
        m = mm.get(p)
        if m and (m["status"] == "weak" or (m["attempts"] == 0 and mm.get(tid, {}).get("attempts", 0) > 0)):
            gaps.append({"topic_id": p, "name": names[p], "mastery": m["mastery"], "attempts": m["attempts"]})
    return gaps


def recommend_next(pid: str, sid: str, now: float | None = None) -> dict:
    now = now or db.now()
    mm = mastery_map(pid, sid, now)
    names = {t["id"]: t["name"] for t in knowledge.topics(sid)}
    if not mm:
        return {"topic_id": None, "action": "upload", "why": ["This subject has no topics yet. Upload study material first."]}
    order = {t: i for i, t in enumerate(knowledge.topological_order(sid))}
    scored = []
    for tid, m in mm.items():
        stale = 0.0
        if m["last_ts"]:
            stale = min(0.15, max(0.0, (now - m["last_ts"]) / DAY - 7) * 0.01)
        unseen = 0.12 if m["attempts"] == 0 else 0.0
        scored.append(((1 - m["mastery"]) + stale + unseen - order[tid] * 0.0005, tid))
    scored.sort(reverse=True)
    top = scored[0][1]
    gaps = prerequisite_gaps(sid, top, mm)
    target = top
    why = []
    m = mm[top]
    if m["attempts"]:
        why.append(f"Mastery of {names[top]} is {m['mastery']:.0%} from {m['attempts']} attempt(s) (status: {m['status']}).")
    else:
        why.append(f"{names[top]} has no evidence yet (mastery is only the {PRIOR:.0%} prior), and it is among your highest-need topics.")
    tags = [e for e in error_tags(pid, sid) if e["topic_id"] == top][:2]
    if tags:
        why.append("Repeated error pattern: " + ", ".join(f"'{e['error_tag']}' x{e['n']}" for e in tags) + ".")
    if m["last_ts"] and (now - m["last_ts"]) / DAY > 10:
        why.append(f"Last practised {int((now - m['last_ts']) / DAY)} days ago, so mastery has decayed toward the prior.")
    gap_info = None
    if gaps:
        g = gaps[0]
        target = g["topic_id"]
        gap_info = {"for_topic": top, "for_name": names[top], "missing": gaps}
        why.insert(0, f"Prerequisite gap: {names[top]} depends on {', '.join(x['name'] for x in gaps)}, "
                      f"where mastery is {g['mastery']:.0%}. Fix {g['name']} first.")
    mt = mm[target]
    action = "learn" if mt["attempts"] == 0 or mt["mastery"] < 0.35 else "practice" if mt["mastery"] < STRONG else "revise"
    return {"topic_id": target, "topic_name": names[target], "action": action, "why": why,
            "prerequisite_gap": gap_info, "mastery": mt["mastery"]}


def overview(pid: str, sid: str) -> dict:
    mm = mastery_map(pid, sid)
    names = {t["id"]: t for t in knowledge.topics(sid)}
    ev = [v for v in mm.values() if v["attempts"] > 0]
    total_attempts = sum(v["attempts"] for v in mm.values())
    avg = sum(v["mastery"] for v in mm.values()) / len(mm) if mm else 0
    by_layer: dict[str, list[float]] = defaultdict(list)
    for k, v in mm.items():
        by_layer[names[k]["layer"] or "Other"].append(v["mastery"])
    hist = db.q("SELECT CAST(ts/86400 AS INTEGER) d, AVG(score) s, COUNT(*) n FROM attempts WHERE profile_id=? AND subject_id=? GROUP BY d ORDER BY d",
                (pid, sid))
    minutes = db.q1("SELECT COALESCE(SUM(minutes),0) m FROM study_log WHERE profile_id=? AND subject_id=?", (pid, sid))["m"]
    return {
        "average_mastery": round(avg, 4), "topics_with_evidence": len(ev), "topic_count": len(mm),
        "total_attempts": total_attempts, "study_minutes": round(minutes, 1),
        "weak": weak_topics(pid, sid), "layers": {k: round(sum(v) / len(v), 3) for k, v in by_layer.items()},
        "history": [{"day": time.strftime("%Y-%m-%d", time.gmtime(h["d"] * 86400)), "accuracy": round(h["s"], 3), "attempts": h["n"]} for h in hist],
        "error_tags": error_tags(pid, sid)[:8],
        "revisions": db.q1("SELECT COUNT(*) c FROM revision_log WHERE profile_id=? AND subject_id=?", (pid, sid))["c"],
        "mastery": mm,
    }


# ------------------------------------------------------------------ synthetic demo data
DEMO_PROFILE_SPEC = {
    # topic: (accuracy, n attempts, error tag)
    "layering": (0.92, 6, None), "physical": (0.7, 3, "nyquist-shannon"), "switching": (0.75, 3, None),
    "ethernet": (0.8, 4, None), "error-detection": (0.4, 6, "crc-zeros"), "mac-arp": (0.7, 3, None),
    "binary": (0.42, 6, "binary-conv"), "ip-addressing": (0.62, 5, "private-ranges"),
    "subnetting": (0.28, 8, "host-count"), "udp": (0.85, 4, None), "tcp": (0.78, 5, None),
    "flow-control": (0.55, 4, "gbn-sr"), "congestion": (0.35, 5, "reno-tahoe"), "dns": (0.88, 5, None),
    "http": (0.82, 4, None), "routing-dv": (0.5, 3, "count-to-infinity"),
}


def seed_demo() -> None:
    """Synthetic, clearly flagged (synthetic=1) practice history for the demo learner."""
    rng = random.Random(1337)
    now = db.now()
    sid = "cn"
    for tid, (acc, n, tag) in DEMO_PROFILE_SPEC.items():
        for i in range(n):
            ts = now - rng.uniform(0.2, 13) * DAY
            ok = rng.random() < acc
            record_attempt(DEMO_ID, sid, tid, 1.0 if ok else 0.0, "mcq", None, rng.choice(["easy", "medium", "medium", "hard"]),
                           None if ok else tag, None, ts, synthetic=True)
        log_study(DEMO_ID, sid, tid, rng.choice([15, 20, 25, 30]) * max(1, n // 3), "learn", True, now - rng.uniform(1, 12) * DAY)


def reset_demo() -> None:
    for t in ("attempts", "study_log", "revision_log"):
        db.x(f"DELETE FROM {t} WHERE profile_id=?", (DEMO_ID,))
    for t in ("confidence", "flashcards", "plan_sessions", "quizzes", "qa_history"):
        db.x(f"DELETE FROM {t} WHERE profile_id=?", (DEMO_ID,))
    seed_demo()


def reset_profile(pid: str) -> None:
    if pid == DEMO_ID:
        reset_demo()
        return
    for t in ("attempts", "study_log", "revision_log", "confidence", "flashcards", "plan_sessions", "quizzes", "qa_history"):
        db.x(f"DELETE FROM {t} WHERE profile_id=?", (pid,))
