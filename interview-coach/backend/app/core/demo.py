"""Synthetic demo data for the demo profile. Everything is flagged is_demo=1 and labelled 'synthetic demo data' in the UI.
Deterministic (seeded) so it is reproducible. NOT real results."""
from __future__ import annotations
import json, random
from datetime import datetime, timedelta, timezone
from .mastery import record_evidence
from .activity import emit_event
from .taxonomy import SKILLS, skill_name

DEMO_ID = "demo_priyanka"
ABILITY = {"ds-arrays": .72, "ds-strings": .66, "ds-hashing": .6, "ds-linked-lists": .5, "ds-stacks-queues": .55, "ds-trees": .42, "ds-graphs": .28,
           "algo-sorting": .62, "algo-binary-search": .52, "algo-two-pointers": .5, "algo-sliding-window": .33, "algo-recursion-backtracking": .4,
           "algo-dp": .2, "algo-greedy": .35, "complexity": .6, "os": .55, "networks": .48, "dbms": .64, "oop": .72, "system-design": .22,
           "behavioral": .5, "communication": .55, "projects": .6, "lang-python": .75, "lang-java": .55, "lang-js": .35, "lang-cpp": .3}
ERR = {"algo-sliding-window": "window-boundary-error", "algo-dp": "wrong-state-definition", "ds-graphs": "missing-visited-set", "system-design": "no-failure-handling",
       "networks": "confused-tcp-udp", "ds-trees": "base-case-missed", "behavioral": "no-measurable-result"}
INTERVIEW_TYPES = ["technical", "dsa", "behavioral", "hr", "system-design", "technical", "project"]


def purge_demo(db):
    for t in ("evidence", "mastery", "activity_log", "agent_events", "interview_answers", "interview_sessions", "plan_items"):
        db.execute(f"DELETE FROM {t} WHERE is_demo=1 OR profile_id=?", (DEMO_ID,))
    db.execute("DELETE FROM srs_items WHERE profile_id=?", (DEMO_ID,))
    db.execute("DELETE FROM profiles WHERE id=?", (DEMO_ID,))


def seed_demo(db, force: bool = False):
    exists = db.execute("SELECT 1 FROM profiles WHERE id=?", (DEMO_ID,)).fetchone()
    if exists and not force:
        return False
    if exists:
        purge_demo(db)
    rnd = random.Random(1137)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    idate = (now + timedelta(days=38)).strftime("%Y-%m-%d")
    db.execute("""INSERT INTO profiles(id,name,education,year,college,languages,existing_skills,target_role,experience,interview_date,minutes_per_day,confidence,preferred_type,is_demo)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
               (DEMO_ID, "Priyanka C. K.", "B.E. Computer Science and Engineering", "3rd year (5th sem)", "CMR Institute of Technology, Bengaluru",
                json.dumps(["Python", "Java", "JavaScript"]), json.dumps(["ds-arrays", "oop", "lang-python"]), "software-engineer", "student",
                idate, 60, 3, "technical"))
    skills = list(ABILITY)
    weights = [3 if s.startswith(("ds-", "algo-")) else 1.5 if s in ("os", "dbms", "networks", "oop") else 1 for s in skills]
    ev_n = 0
    for day in range(56, -1, -1):
        d = now - timedelta(days=day)
        if rnd.random() < 0.15:  # rest days
            continue
        progress = (56 - day) / 56
        mins = 0
        for _ in range(rnd.choice([2, 3, 3, 4])):
            sk = rnd.choices(skills, weights)[0]
            ab = min(0.95, ABILITY[sk] - 0.15 + 0.2 * progress)
            src = "coding" if sk.startswith(("ds-", "algo-")) and rnd.random() < .7 else "quiz" if rnd.random() < .3 else "interview"
            out = max(0.0, min(1.0, rnd.gauss(ab, 0.18)))
            diff = 1 if ab < .4 else rnd.choice([2, 3, 3, 4])
            at = (d.replace(hour=rnd.randint(9, 21), minute=rnd.randint(0, 59))).strftime("%Y-%m-%d %H:%M:%S")
            record_evidence(db, DEMO_ID, sk, out, diff, src, ERR.get(sk) if out < .5 else None, {"demo": True}, at=at, is_demo=1)
            m = rnd.choice([15, 25, 35, 45])
            mins += m
            ev_n += 1
            db.execute("INSERT INTO activity_log(profile_id,kind,title,payload,minutes,created_at,is_demo) VALUES(?,?,?,?,?,?,1)",
                       (DEMO_ID, src, f"{skill_name(sk)} ({src})", json.dumps({"score": round(out, 2), "demo": True}), m, at))
        if day % 7 in (1, 4) and rnd.random() < .9:  # interview sessions
            ty = rnd.choice(INTERVIEW_TYPES)
            sc = round(min(95, max(20, rnd.gauss(42 + 28 * progress, 8))), 1)
            at = d.replace(hour=19, minute=30).strftime("%Y-%m-%d %H:%M:%S")
            sid = f"demo_iv_{day}"
            rep = {"overall_score": sc, "type": ty, "summary": "Synthetic demo session.", "questions": [], "skill_scores": {}, "weaknesses": [], "demo": True}
            db.execute("INSERT INTO interview_sessions(id,profile_id,type,difficulty,state,status,score,report,duration_min,created_at,finished_at,is_demo) VALUES(?,?,?,?,?,?,?,?,?,?,?,1)",
                       (sid, DEMO_ID, ty, "adaptive", "{}", "finished", sc, json.dumps(rep), 20, at, at))
            db.execute("INSERT INTO activity_log(profile_id,kind,title,payload,minutes,created_at,is_demo) VALUES(?,?,?,?,?,?,1)",
                       (DEMO_ID, "interview", f"{ty} interview finished: {sc}/100", json.dumps({"session": sid, "score": sc, "demo": True}), 20, at))
            run = f"demo_run_{day}"
            for i, (ag, tool, sm) in enumerate([("interview-agent:load_profile", "sqlite.profiles", "Loaded demo profile"),
                                                ("interview-agent:assess_skills", "mastery.get_mastery", "Retrieved performance across skills"),
                                                ("interview-agent:evaluate_answer", "evaluate.evaluate", f"Evaluated answers ({ty}) [synthetic]"),
                                                ("interview-agent:update_mastery", "mastery.record_evidence", "Updated mastery [synthetic]")]):
                emit_event(db, DEMO_ID, run, ag, "done", tool, sm, rnd.randint(8, 240), "ok", is_demo=1, created_at=at)
    # plan items for today (some done)
    today = now.strftime("%Y-%m-%d")
    for t, k, ref, sk, mn, done in [("Sliding window practice", "problem", "algo-sliding-window", ["algo-sliding-window"], 30, 1),
                                    ("Review: TCP vs UDP", "topic", "networks", ["networks"], 15, 0),
                                    ("Design a URL shortener", "design", "url-shortener", ["system-design"], 30, 0)]:
        db.execute("INSERT INTO plan_items(profile_id,day,title,kind,ref,skill_ids,minutes,why,done,is_demo) VALUES(?,?,?,?,?,?,?,?,?,1)",
                   (DEMO_ID, today, t, k, ref, json.dumps(sk), mn, "Seeded demo plan item", done))
    return True
