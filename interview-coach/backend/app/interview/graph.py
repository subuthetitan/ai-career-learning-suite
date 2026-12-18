"""Mock-interview LangGraph state machine.

Entry is conditional on state['phase']:
  'start'  : load_profile -> assess_skills -> plan_interview -> ask_question -> END   (pause: wait for candidate)
  'answer' : evaluate_answer -> update_mastery -> decide_next -> {ask_question (follow-up | next) | reflection}
             reflection -> {plan_interview (more assessment needed) | report_generator} -> update_recommendations -> END
State is persisted (interview_sessions.state JSON) between HTTP calls, which is how the graph "waits" for each answer.
Bounded: recursion_limit, MAX_FOLLOWUPS per question, MAX_QUESTIONS, session timeout.
Every node emits a real agent_event (agent, status, tool, summary, duration, outcome).
"""
from __future__ import annotations
import json, time, uuid
from datetime import datetime, timezone
from typing import TypedDict, Any
from langgraph.graph import StateGraph, END
from pydantic import BaseModel
from ..core import llm
from ..core.db import get_db, one, rows, jl
from ..core.activity import emit_event, log_activity, now_iso
from ..core.mastery import record_evidence, get_mastery
from ..core.recommend import rank_skills, readiness
from ..core.taxonomy import skill_name, SKILLS
from . import bank
from .evaluate import evaluate

MAX_FOLLOWUPS = 2
MAX_QUESTIONS = 10
MIN_QUESTIONS = 3
RECURSION_LIMIT = 40

TYPE_MAP = {  # session type -> bank question types
    "technical": ["technical"], "hr": ["hr"], "behavioral": ["behavioral"], "dsa": ["dsa"],
    "system-design": ["system-design"], "project": ["project"], "resume": ["project"],
    "role-specific": ["role-specific"], "mixed": ["technical", "dsa", "hr", "behavioral", "system-design", "project"],
}


class S(TypedDict, total=False):
    phase: str; run_id: str; session_id: str; profile_id: str; profile: dict
    session_type: str; difficulty_mode: str; current_difficulty: int; duration_min: int; started_at: float
    topic_queue: list; topic: str; mastery_snapshot: dict; priorities: list
    questions: list; answers: list; current: dict; follow_up_count: int; answer_text: str
    evaluation: dict; remaining_time_s: float; score: float; weaknesses: list; next_action: str
    dyn: dict; pending_followup: str; last_decision: str; status: str; report: dict; needs_more: bool; asked_ids: list; planned_total: int; timed_out: bool


# ---------- instrumentation ----------
def node(name: str, tool: str):
    def deco(fn):
        def wrapped(state: S) -> dict:
            t0 = time.perf_counter()
            status, outcome = "done", ""
            try:
                upd = fn(state)
                outcome = upd.pop("_outcome", "ok")
                summary = upd.pop("_summary", name)
            except Exception as e:  # noqa
                status, outcome, summary = "error", type(e).__name__, f"{name} failed: {e}"
                with get_db() as db:
                    emit_event(db, state["profile_id"], state["run_id"], "interview-agent", status, tool, summary,
                               (time.perf_counter() - t0) * 1000, outcome, is_demo=0)
                raise
            with get_db() as db:
                emit_event(db, state["profile_id"], state["run_id"], "interview-agent:" + name, status, tool, summary,
                           (time.perf_counter() - t0) * 1000, outcome)
            return upd
        wrapped.__name__ = name
        return wrapped
    return deco


def _diff_from_mode(mode: str, mastery: float) -> int:
    return {"beginner": 1, "intermediate": 2, "advanced": 3}.get(mode) or (1 if mastery < 0.3 else 2 if mastery < 0.6 else 3)


def _resume_questions(profile_id: str) -> dict:
    """Grounded questions from the Resume & Projects module, wrapped with a generic, transparent rubric."""
    try:
        from ..routers.resume import questions as rq
        res = rq(project_id=None, type=None, limit=30, pid=profile_id)
    except Exception:
        return {}
    groups = [
        {"name": "your own contribution", "weight": 3, "min_match": 1, "keywords": ["i built", "i implemented", "i designed", "i wrote", "my role", "i was responsible", "i developed", "i created", "my contribution"]},
        {"name": "reasoning and alternatives", "weight": 2, "min_match": 2, "keywords": ["because", "alternative", "instead", "chose", "decided", "trade-off", "tradeoff", "compared"]},
        {"name": "testing, limits or failures", "weight": 2, "min_match": 1, "keywords": ["test", "limitation", "bug", "edge case", "failure", "failed", "debug", "scale", "bottleneck"]},
        {"name": "concrete result or learning", "weight": 1, "min_match": 1, "keywords": ["result", "learned", "improved", "reduced", "users", "deployed", "accuracy", "next time", "%"]},
    ]
    out = {}
    for q in res.get("questions", []):
        out[q["id"]] = {"id": q["id"], "types": ["project", "resume"], "topic": q.get("category", "project"), "skill_ids": [x for x in (q.get("skill_ids") or ["projects"]) if x in SKILLS] or ["projects"],
                        "difficulty": q.get("difficulty", 2), "question": q["question"], "star": False, "concept_groups": groups, "misconceptions": [],
                        "model_outline": ["State what you personally built or decided", "Explain why, and what alternatives you considered", "Describe how you tested it and what its limits are", "Give a concrete result or lesson"],
                        "followups": [{"if_missing": "your own contribution", "question": "Which part of this did you personally implement, as opposed to the team or a library?"},
                                      {"if_missing": "reasoning and alternatives", "question": "What alternative did you consider, and why did you reject it?"}],
                        "edge_prompt": "What would break first if usage grew 10x?", "dynamic": True}
    return out


def _q(s: S, qid: str):
    return (s.get("dyn") or {}).get(qid) or bank.get_question(qid)


def _pool(s: S) -> list[dict]:
    types = TYPE_MAP.get(s["session_type"], ["technical"])
    pool = bank.questions_for(types)
    if s["session_type"] in ("resume", "project") and s.get("dyn"):
        pool = list(s["dyn"].values()) if s["session_type"] == "resume" else list(s["dyn"].values()) + pool
    return pool


# ---------- nodes ----------
@node("load_profile", "sqlite.profiles")
def load_profile(s: S):
    with get_db() as db:
        p = one(db, "SELECT * FROM profiles WHERE id=?", (s["profile_id"],))
    p["languages"] = jl(p.get("languages"), [])
    return {"profile": p, "_summary": f"Loaded profile '{p['name']}' (target role {p['target_role']}, {p['minutes_per_day']} min/day)", "_outcome": "profile loaded"}


@node("assess_skills", "mastery.get_mastery + recommend.rank_skills")
def assess_skills(s: S):
    with get_db() as db:
        m = get_mastery(db, s["profile_id"])
        pr = rank_skills(db, s["profile"], m, limit=30)
    snap = {k: {"score": v.score, "attempts": v.attempts, "confidence": v.confidence} for k, v in m.items()}
    top = ", ".join(f"{p['title']} ({p['priority']})" for p in pr[:3])
    return {"mastery_snapshot": snap, "priorities": [{"skill_id": p["skill_id"], "priority": p["priority"]} for p in pr],
            "_summary": f"Retrieved performance for {sum(1 for v in snap.values() if v['attempts'])} practised skills; top priorities: {top}", "_outcome": "priorities ranked"}


@node("plan_interview", "bank.questions_for + priority ranking")
def plan_interview(s: S):
    dyn = s.get("dyn") or (_resume_questions(s["profile_id"]) if s["session_type"] in ("resume", "project") else {})
    pool = _pool({**s, "dyn": dyn})
    skill_pri = {p["skill_id"]: p["priority"] for p in s["priorities"]}
    asked_before = set(s.get("asked_ids", []))
    with get_db() as db:  # avoid recently asked questions across sessions
        recent = {r["question_id"] for r in rows(db, "SELECT question_id FROM interview_answers WHERE profile_id=? ORDER BY id DESC LIMIT 40", (s["profile_id"],))}
    cand = [q for q in pool if q["id"] not in asked_before]
    fresh = [q for q in cand if q["id"] not in recent] or cand
    # topic score = max priority among the question's skills; one topic per question, ordered by priority
    by_topic: dict[str, float] = {}
    for q in fresh:
        sc = max((skill_pri.get(x, 0) for x in q["skill_ids"]), default=0)
        by_topic[q["topic"]] = max(by_topic.get(q["topic"], 0), sc)
    topics = sorted(by_topic, key=lambda t: -by_topic[t])
    total = max(MIN_QUESTIONS, min(MAX_QUESTIONS, s.get("duration_min", 20) // 4))
    if s["session_type"] == "mixed":  # interleave types: keep priority order but round-robin the question families
        fam = {}
        for q in fresh:
            fam.setdefault(q["types"][0], []).append(q["topic"])
        mixed: list[str] = []
        for i in range(20):
            for f in fam.values():
                cand_t = [t for t in sorted(set(f), key=lambda x: -by_topic[x]) if t not in mixed]
                if cand_t:
                    mixed.append(cand_t[0])
        topics = mixed or topics
    queue = topics[: total + 2]
    return {"dyn": dyn, "topic_queue": queue, "planned_total": s.get("planned_total") or total,
            "_summary": f"Planned {total} questions for '{s['session_type']}' interview; topic order: {', '.join(queue[:4])}...", "_outcome": f"{len(queue)} topics selected"}


def _pick_question(s: S) -> dict | None:
    pool = [q for q in _pool(s) if q["id"] not in set(s.get("asked_ids", []))]
    for topic in s.get("topic_queue", []):
        qs = [q for q in pool if q["topic"] == topic]
        if qs:
            qs.sort(key=lambda q: (abs(q["difficulty"] - s["current_difficulty"]), q["id"]))
            return qs[0]
    return pool[0] if pool else None


@node("ask_question", "bank.select + llm.phrase(optional)")
def ask_question(s: S):
    qs = list(s.get("questions", []))
    if s.get("pending_followup"):
        cur = s["current"]
        fq = {"id": cur["id"], "topic": cur["topic"], "difficulty": cur["difficulty"], "question": s["pending_followup"],
              "skill_ids": cur["skill_ids"], "is_followup": True, "parent": cur.get("parent", cur["id"]), "star": cur.get("star", False)}
        qs.append(fq)
        return {"questions": qs, "current": {**cur, "question": s["pending_followup"], "is_followup": True, "parent": cur.get("parent", cur["id"])},
                "pending_followup": "", "_summary": f"Asked follow-up #{s['follow_up_count']} on '{cur['topic']}'", "_outcome": "follow-up asked"}
    q = _pick_question(s)
    if q is None:
        return {"next_action": "finish", "_summary": "Question bank exhausted for this type", "_outcome": "no more questions"}
    view = bank.public_view(q)
    view["is_followup"] = False
    qs.append(view)
    return {"questions": qs, "current": {**view, "parent": q["id"]}, "topic": q["topic"], "follow_up_count": 0,
            "asked_ids": list(s.get("asked_ids", [])) + [q["id"]], "next_action": "asked",
            "_summary": f"Selected '{q['topic']}' question at difficulty {q['difficulty']} (target {s['current_difficulty']})", "_outcome": "question asked"}


@node("evaluate_answer", "evaluate.evaluate (rubric; +LLM in live mode)")
def evaluate_answer(s: S):
    cur = s["current"]
    q = _q(s, cur["parent"])
    ev = evaluate(q, s["answer_text"])
    ans = list(s.get("answers", []))
    ans.append({"question_id": cur["parent"], "question": cur["question"], "answer": s["answer_text"], "is_followup": bool(cur.get("is_followup")),
                "evaluation": ev, "score": ev["score"], "topic": cur["topic"], "skill_ids": cur["skill_ids"], "difficulty": cur["difficulty"]})
    return {"answers": ans, "evaluation": ev, "_summary": f"Evaluated answer on '{cur['topic']}': {ev['score']}/100 via {ev['evaluator_kind']}", "_outcome": f"score {ev['score']}"}


@node("update_mastery", "mastery.record_evidence")
def update_mastery(s: S):
    cur, ev = s["current"], s["evaluation"]
    tag = None
    if ev.get("misconceptions"):
        tag = "misconception:" + cur["topic"]
    elif ev.get("missing_concepts"):
        tag = "missing:" + str(ev["missing_concepts"][0])[:40]
    outcome = (ev["score"] / 100) * 1.0
    with get_db() as db:
        for sk in cur["skill_ids"][:2]:
            st = record_evidence(db, s["profile_id"], sk, outcome, cur["difficulty"], "interview", error_tag=tag if outcome < .6 else None,
                                 meta={"session": s["session_id"], "question": cur["parent"], "followup": bool(cur.get("is_followup"))})
        log_activity(db, s["profile_id"], "interview_answer", f"{cur['topic']}: {ev['score']}/100", {"session": s["session_id"], "score": ev["score"]}, minutes=2)
    return {"_summary": f"Updated mastery for {', '.join(skill_name(x) for x in cur['skill_ids'][:2])} -> {st.score:.0%} (confidence {st.confidence:.0%}, {st.attempts} attempts)", "_outcome": "mastery updated"}


@node("decide_next", "policy: follow-up | next | finish")
def decide_next(s: S):
    ev, cur = s["evaluation"], s["current"]
    elapsed = time.time() - s["started_at"]
    timed_out = elapsed > s["duration_min"] * 60
    main = [a for a in s["answers"] if not a["is_followup"]]
    action, fup, diff = "next", s.get("follow_up_count", 0), s["current_difficulty"]
    q = _q(s, cur["parent"])
    if ev["score"] < 8 and ev["evaluator_kind"] == "rubric" and not s["answer_text"].strip():
        pass
    want_follow = (ev.get("incomplete") or (ev["score"] < 60 and ev["score"] >= 15) or ev["score"] >= 85) and fup < MAX_FOLLOWUPS and not timed_out
    if want_follow and q:
        missing = ev.get("missing_concepts") or []
        text = None
        for f in q.get("followups", []):
            if f.get("if_missing") in missing:
                text = f["question"]; break
        if not text and ev["score"] >= 85:
            text = q.get("edge_prompt") or None
        if not text and missing:
            text = f"Let's go deeper: can you explain {missing[0].lower() if not missing[0].startswith('STAR') else 'the ' + missing[0][14:] + ' of your story'}?"
        if not text:
            text = q.get("edge_prompt")
        if text and text != cur.get("question") and not any(x["question"] == text for x in s["questions"]):
            action = "followup"
            if llm.is_live():
                class Q(BaseModel):
                    question: str
                r = llm.complete_json(Q, "You are an interviewer. Rephrase the follow-up naturally in one or two sentences. JSON: {\"question\": str}. Do not reveal answers.",
                                      f"Original question: {cur['question']}\nCandidate answer: {s['answer_text'][:1500]}\nFollow-up intent: {text}")
                if r and r.question.strip():
                    text = r.question.strip()
            s_follow = text
    if action != "followup":
        # adaptive difficulty from the primary-question score
        if s["difficulty_mode"] == "adaptive" and not cur.get("is_followup"):
            if ev["score"] >= 75: diff = min(3, diff + 1)
            elif ev["score"] <= 40: diff = max(1, diff - 1)
        asked_main = len(main)
        if timed_out or asked_main >= min(MAX_QUESTIONS, s["planned_total"]):
            action = "finish"
        else:
            action = "next"
    out = {"next_action": action, "last_decision": action, "current_difficulty": diff, "follow_up_count": fup + 1 if action == "followup" else 0,
           "timed_out": timed_out, "remaining_time_s": max(0.0, s["duration_min"] * 60 - elapsed)}
    if action == "followup":
        out["pending_followup"] = s_follow
    why = {"followup": "answer incomplete or worth probing -> follow-up", "next": f"move to next question (difficulty {diff})", "finish": "enough evidence collected or time expired"}[action]
    out["_summary"] = f"Decision: {action} ({why})" + (f"; difficulty adjusted {s['current_difficulty']}->{diff}" if diff != s["current_difficulty"] else "")
    out["_outcome"] = action
    return out


@node("reflection", "policy: is more assessment needed?")
def reflection(s: S):
    main = [a for a in s["answers"] if not a["is_followup"]]
    more = len(main) < MIN_QUESTIONS and not s.get("timed_out") and len(s.get("asked_ids", [])) < len(_pool(s))
    return {"needs_more": more, "_summary": "Reflection: too little evidence, plan more questions" if more else f"Reflection: {len(main)} primary answers is sufficient evidence", "_outcome": "continue" if more else "finish"}


@node("report_generator", "report.build_report")
def report_generator(s: S):
    from .report import build_report
    rep = build_report(s)
    return {"report": rep, "score": rep["overall_score"], "weaknesses": rep["weaknesses"], "status": "finished",
            "_summary": f"Generated final report: overall {rep['overall_score']}/100, {len(rep['questions'])} scored items", "_outcome": "report ready"}


@node("update_recommendations", "recommend.rank_skills + srs")
def update_recommendations(s: S):
    from .report import schedule_revision
    with get_db() as db:
        p = one(db, "SELECT * FROM profiles WHERE id=?", (s["profile_id"],))
        recs = rank_skills(db, p, limit=3)
        n = schedule_revision(db, s["profile_id"], s["answers"])
        db.execute("UPDATE interview_sessions SET status='finished', score=?, report=?, finished_at=? WHERE id=?",
                   (s["score"], json.dumps({**s["report"], "next_recommendations": recs}), now_iso(), s["session_id"]))
        log_activity(db, s["profile_id"], "interview", f"{s['session_type']} interview finished: {s['score']}/100", {"session": s["session_id"]}, minutes=s["duration_min"] / 2)
    rep = dict(s["report"]); rep["next_recommendations"] = recs
    return {"report": rep, "_summary": f"Generated {len(recs)} recommendations (top: {recs[0]['title']}) and scheduled {n} revision items", "_outcome": "recommendations updated"}


# ---------- wiring ----------
def build_graph():
    g = StateGraph(S)
    for fn in (load_profile, assess_skills, plan_interview, ask_question, evaluate_answer, update_mastery, decide_next, reflection, report_generator, update_recommendations):
        g.add_node(fn.__name__, fn)
    g.set_conditional_entry_point(lambda s: "load_profile" if s["phase"] == "start" else "evaluate_answer",
                                  {"load_profile": "load_profile", "evaluate_answer": "evaluate_answer"})
    g.add_edge("load_profile", "assess_skills")
    g.add_edge("assess_skills", "plan_interview")
    g.add_conditional_edges("plan_interview", lambda s: "ask_question", {"ask_question": "ask_question"})
    g.add_conditional_edges("ask_question", lambda s: "reflection" if s.get("next_action") == "finish" else END, {"reflection": "reflection", END: END})
    g.add_edge("evaluate_answer", "update_mastery")
    g.add_edge("update_mastery", "decide_next")
    g.add_conditional_edges("decide_next", lambda s: {"followup": "ask_question", "next": "ask_question"}.get(s["next_action"], "reflection"),
                            {"ask_question": "ask_question", "reflection": "reflection"})
    g.add_conditional_edges("reflection", lambda s: "plan_interview" if s.get("needs_more") else "report_generator",
                            {"plan_interview": "plan_interview", "report_generator": "report_generator"})
    g.add_edge("report_generator", "update_recommendations")
    g.add_edge("update_recommendations", END)
    return g.compile()


GRAPH = build_graph()
NODE_ORDER = ["load_profile", "assess_skills", "plan_interview", "ask_question", "evaluate_answer", "update_mastery", "decide_next", "reflection", "report_generator", "update_recommendations"]
GRAPH_EDGES = [("load_profile", "assess_skills"), ("assess_skills", "plan_interview"), ("plan_interview", "ask_question"), ("ask_question", "evaluate_answer"),
               ("evaluate_answer", "update_mastery"), ("update_mastery", "decide_next"), ("decide_next", "ask_question"), ("decide_next", "reflection"),
               ("reflection", "plan_interview"), ("reflection", "report_generator"), ("report_generator", "update_recommendations")]


def _persist(sid: str, st: dict):
    keep = {k: v for k, v in st.items() if k not in ("profile", "mastery_snapshot", "priorities")}
    with get_db() as db:
        db.execute("UPDATE interview_sessions SET state=? WHERE id=?", (json.dumps(keep, default=str), sid))


def start_session(profile_id: str, session_type: str, difficulty: str, duration_min: int, is_demo: int = 0) -> dict:
    sid = "iv_" + uuid.uuid4().hex[:10]
    run_id = "run_" + uuid.uuid4().hex[:8]
    with get_db() as db:
        db.execute("INSERT INTO interview_sessions(id,profile_id,type,difficulty,duration_min,is_demo) VALUES(?,?,?,?,?,?)", (sid, profile_id, session_type, difficulty, duration_min, is_demo))
    init: S = {"phase": "start", "run_id": run_id, "session_id": sid, "profile_id": profile_id, "session_type": session_type, "difficulty_mode": difficulty,
               "duration_min": duration_min, "started_at": time.time(), "questions": [], "answers": [], "asked_ids": [], "follow_up_count": 0,
               "current_difficulty": 2, "pending_followup": "", "answer_text": "", "next_action": "wait"}
    # difficulty must be known after assessment: seed from mode now; adaptive refined from mastery after assess (see below)
    with get_db() as db:
        m = get_mastery(db, profile_id)
    types = TYPE_MAP.get(session_type, ["technical"])
    relevant = [m[x].score for q in bank.questions_for(types)[:60] for x in q["skill_ids"][:1] if x in m]
    avg = sum(relevant) / len(relevant) if relevant else 0.0
    init["current_difficulty"] = _diff_from_mode(difficulty, avg)
    out = GRAPH.invoke(init, {"recursion_limit": RECURSION_LIMIT})
    _persist(sid, out)
    return public_state(out)


def submit_answer(session_id: str, answer: str) -> dict:
    with get_db() as db:
        row = one(db, "SELECT * FROM interview_sessions WHERE id=?", (session_id,))
    if not row:
        raise KeyError("session")
    if row["status"] != "active":
        raise ValueError("session already finished")
    st = json.loads(row["state"])
    st["phase"] = "answer"
    st["answer_text"] = answer[:6000]
    st["run_id"] = "run_" + uuid.uuid4().hex[:8]
    with get_db() as db:
        st["profile"] = one(db, "SELECT * FROM profiles WHERE id=?", (st["profile_id"],))
    out = GRAPH.invoke(st, {"recursion_limit": RECURSION_LIMIT})
    _persist(session_id, out)
    return public_state(out)


def finish_early(session_id: str) -> dict:
    with get_db() as db:
        row = one(db, "SELECT * FROM interview_sessions WHERE id=?", (session_id,))
    st = json.loads(row["state"])
    if row["status"] != "active":
        return public_state(st)
    st["run_id"] = "run_" + uuid.uuid4().hex[:8]
    st["timed_out"] = True
    with get_db() as db:
        st["profile"] = one(db, "SELECT * FROM profiles WHERE id=?", (st["profile_id"],))
    for fn in (report_generator, update_recommendations):
        st.update({k: v for k, v in fn(st).items()})
    _persist(session_id, st)
    return public_state(st)


def public_state(st: dict) -> dict:
    ans = st.get("answers", [])
    last = ans[-1] if ans else None
    return {"session_id": st["session_id"], "run_id": st["run_id"], "status": st.get("status", "active"), "session_type": st["session_type"],
            "difficulty_mode": st["difficulty_mode"], "current_difficulty": st["current_difficulty"],
            "question": None if st.get("status") == "finished" else {k: st["current"][k] for k in ("id", "topic", "difficulty", "question", "star") if k in st.get("current", {})} | {"is_followup": bool(st["current"].get("is_followup"))},
            "question_number": len([a for a in ans if not a["is_followup"]]) + (0 if st.get("status") == "finished" else 1),
            "planned_total": st.get("planned_total"), "follow_up_count": st.get("follow_up_count", 0),
            "last_evaluation": last and {"question": last["question"], "topic": last["topic"], "score": last["score"], **last["evaluation"]},
            "decision": st.get("last_decision"), "remaining_time_s": max(0, st["duration_min"] * 60 - (time.time() - st["started_at"])),
            "report": st.get("report") if st.get("status") == "finished" else None}
