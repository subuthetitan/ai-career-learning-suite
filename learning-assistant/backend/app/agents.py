"""LangGraph workflow. Every node is a real function; every Activity event is emitted by the node that ran.

Learner Profile -> (route) -> Retrieval -> Tutor -> Assessment -> Mastery Update -> (route) -> [Remediation] ->
Curriculum Planning -> Revision.  Entry routing and the post-mastery branch are conditional edges.
Deterministic nodes: Profile, Retrieval, Mastery, Curriculum, Revision, MCQ grading.
LLM-driven (live mode only): Tutor prose, grounded-answer composition, written-answer grading."""
from __future__ import annotations

import operator
import time
import uuid
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import db, solvers
from .providers import llm
from .services import exam, knowledge, learner, planner, tutor
from .services.retrieval import retriever, tokenize

MAX_REMEDIATION = 2
MAX_SOCRATIC_TURNS = 4
RECURSION_LIMIT = 25
UNDERSTOOD_THRESHOLD = 0.6


class State(TypedDict, total=False):
    profile_id: str
    subject_id: str
    question: str
    topic_id: str | None
    mode: str
    compare_with: str | None
    answers: dict
    socratic_reply: str | None
    turn: int
    elapsed_seconds: float
    session: str
    # outputs
    profile: dict
    mastery_before: dict
    hits: list
    relevant: bool
    scope: str
    retrieval_method: str
    answer: dict
    tutor: dict
    check_question: dict | None
    grades: list
    understood: bool
    mastery_after: dict
    deltas: list
    remediation: dict | None
    remediation_round: int
    recommendation: dict
    plan_summary: dict
    revision: dict
    socratic: dict
    error: str | None
    events: Annotated[list, operator.add]


NODES = [
    {"id": "profile", "label": "Learner Profile Agent", "kind": "deterministic"},
    {"id": "retrieval", "label": "Retrieval Agent", "kind": "deterministic"},
    {"id": "no_material", "label": "No-material handler", "kind": "deterministic"},
    {"id": "tutor", "label": "Tutor Agent", "kind": "llm (live) / templates (offline)"},
    {"id": "assessment", "label": "Assessment Agent", "kind": "deterministic MCQ + rubric (LLM grading in live mode)"},
    {"id": "mastery", "label": "Mastery Update Agent", "kind": "deterministic"},
    {"id": "remediation", "label": "Remediation (re-explain)", "kind": "deterministic routing + tutor"},
    {"id": "curriculum", "label": "Curriculum Planning Agent", "kind": "deterministic"},
    {"id": "revision", "label": "Revision Agent", "kind": "deterministic"},
]
EDGES = [
    ("START", "profile", None), ("profile", "retrieval", "question asked"), ("profile", "tutor", "topic/mode selected"),
    ("profile", "assessment", "answers submitted"), ("retrieval", "tutor", "hits relevant"),
    ("retrieval", "no_material", "nothing relevant"), ("no_material", "END", None), ("tutor", "assessment", None),
    ("assessment", "END", "check question prepared"), ("assessment", "mastery", "answers graded"),
    ("mastery", "curriculum", "understood"), ("mastery", "remediation", "not understood (bounded)"),
    ("remediation", "curriculum", None), ("curriculum", "revision", None), ("revision", "END", None),
]


def _node(agent: str):
    """Wrap a node: time it, convert its (update, summary, tool, detail) return into an event."""
    def deco(fn):
        def run(state: State) -> dict:
            t0 = time.perf_counter()
            try:
                update, summary, tool, detail = fn(state)
                status = "ok"
            except Exception as e:  # noqa: BLE001 - surfaced as an error event, graph ends cleanly
                update, summary, tool, detail, status = {"error": f"{agent}: {type(e).__name__}: {str(e)[:200]}"}, \
                    f"failed: {type(e).__name__}", "-", {}, "error"
            ev = {"agent": agent, "status": status, "tool": tool, "summary": summary,
                  "duration_ms": round((time.perf_counter() - t0) * 1000, 1), "detail": detail, "ts": time.time()}
            update = dict(update)
            update["events"] = [ev]
            return update
        run.__name__ = fn.__name__
        return run
    return deco


# ------------------------------------------------------------------ nodes
@_node("Learner Profile Agent")
def profile_node(s: State):
    pid, sid = s["profile_id"], s["subject_id"]
    prof = learner.get_profile(pid)
    mm = learner.mastery_map(pid, sid)
    weak = learner.weak_topics(pid, sid, 3)
    return ({"profile": prof, "mastery_before": mm},
            f"Loaded profile '{prof['name']}'; {sum(1 for v in mm.values() if v['attempts'])} of {len(mm)} topics have evidence; "
            f"weakest: {', '.join(w['name'] for w in weak) or 'none yet'}.",
            "learner.mastery_map (SQLite)", {"weak": [{"topic": w["name"], "mastery": w["mastery"]} for w in weak]})


def _route_after_profile(s: State) -> str:
    if s.get("error"):
        return "END"
    if s.get("answers") or s.get("socratic_reply"):
        return "assessment"
    if s.get("mode") in ("numerical",) or (s.get("mode") not in (None, "ask") and s.get("topic_id")):
        return "tutor"
    return "retrieval"


@_node("Retrieval Agent")
def retrieval_node(s: State):
    sid, q = s["subject_id"], s.get("question") or ""
    has_docs = bool(db.q1("SELECT 1 FROM documents WHERE subject_id=? LIMIT 1", (sid,)))
    scope = "user"
    res = retriever.search(sid, q, k=5, source="user") if has_docs else {"hits": [], "relevant": False, "method": retriever.status()["method"]}
    if not res["relevant"]:
        b = retriever.search(sid, q, k=5, source="builtin")
        if b["relevant"]:
            res, scope = b, "builtin"
        elif not has_docs:
            scope = "builtin"
            res = b
    topic = s.get("topic_id")
    if not topic and res["hits"]:
        topic = next((h.get("topic_id") for h in res["hits"] if h.get("topic_id")), None)
    if not topic and res["relevant"]:  # user-document chunks carry no topic: map the question via the built-in notes index
        bt = retriever.search(sid, q, k=3, source="builtin")
        if bt["relevant"] and bt["hits"]:
            topic = bt["hits"][0].get("topic_id")
    if not topic and res["relevant"]:
        qt = set(tokenize(q))
        best = max(knowledge.topics(sid), key=lambda t: len(qt & set(tokenize(t["name"]))), default=None)
        if best and qt & set(tokenize(best["name"])):
            topic = best["id"]
    detail = [{"doc": h["doc_name"], "page": h["page"], "score": h["score"], "semantic": h["semantic"], "bm25": round(h["bm25"], 3)} for h in res["hits"]]
    return ({"hits": res["hits"], "relevant": res["relevant"], "scope": scope, "retrieval_method": res["method"], "topic_id": topic},
            f"{len(res['hits'])} chunk(s) via {res['method']} from {'your uploaded material' if scope == 'user' else 'built-in notes'}; "
            f"{'relevant' if res['relevant'] else 'NOTHING RELEVANT FOUND'}.",
            "retriever.search (ChromaDB + BM25)", {"hits": detail, "topic": topic})


def _route_after_retrieval(s: State) -> str:
    if s.get("error"):
        return "END"
    return "tutor" if s.get("relevant") else "no_material"


@_node("Retrieval Agent")
def no_material_node(s: State):
    q = s.get("question", "")
    gen = tutor.general_answer(q)
    if gen:
        ans = {"text": gen, "citations": [], "grounded": False, "label": "Not from your material: general knowledge answer from the AI model.",
               "kind": "general-knowledge"}
    else:
        ans = {"text": "I could not find this in your material. " + ("" if llm.live else "Offline demo mode cannot answer from general knowledge. ") +
               "Try rephrasing, upload a document that covers it, or pick a built-in topic from the concept map.",
               "citations": [], "grounded": False, "label": "No supporting material found.", "kind": "not-found"}
    return ({"answer": ans}, "No relevant chunks; refused to invent a grounded answer" + (" (offered labeled general-knowledge answer)." if gen else "."),
            "answer policy", {})


@_node("Tutor Agent")
def tutor_node(s: State):
    sid = s["subject_id"]
    mode = s.get("mode") or "ask"
    tid = s.get("topic_id")
    if mode == "numerical":
        num = tutor.numerical(None, None, s.get("question"))
        return ({"tutor": {"mode": "numerical", "numeric": num}, "answer": {"text": "Solved by the deterministic solver.", "numeric": num, "citations": [], "grounded": False, "kind": "numerical"}},
                f"Solver '{num['solver']}' computed the answer step by step.", f"solvers.{num['solver']}", {"solver": num["solver"]})
    if mode == "ask":
        hits = s.get("hits") or []
        numeric = None
        det = solvers.detect_numeric_query(s.get("question", ""))
        if det:
            numeric = tutor.numerical(det[0], det[1], None)
        scope_label = "Your uploaded material" if s.get("scope") == "user" else "Built-in course notes (not your uploaded material)"
        live = tutor.live_grounded(s["question"], hits)
        if live and live[0] == "NOT_IN_MATERIAL":
            gen = tutor.general_answer(s["question"])
            ans = {"text": gen or "The retrieved material does not contain the answer.", "citations": [], "grounded": False,
                   "label": "Not from your material" if gen else "No supporting material found.", "kind": "general-knowledge" if gen else "not-found"}
            tool = "llm"
        elif live:
            text, cites, chk = live
            ans = {"text": text, "citations": cites, "grounded": True, "citation_check": chk, "kind": "live-grounded",
                   "label": f"Live AI answer from retrieved chunks only. Source: {scope_label}."}
            tool = f"llm:{llm.provider.name} + citation validation"  # type: ignore[union-attr]
        else:
            text, cites = tutor.extractive_answer(s["question"], hits)
            ans = {"text": text, "citations": cites, "grounded": True, "kind": "extractive-offline",
                   "label": f"Offline extractive answer: sentences copied from retrieved chunks, no AI composition. Source: {scope_label}."}
            tool = "extractive composer"
        ans["source_scope"] = s.get("scope")
        ans["numeric"] = numeric
        topic = knowledge.topic(sid, tid) if tid else None
        out: dict[str, Any] = {"answer": ans, "tutor": {"mode": "ask", "topic_id": tid}}
        if topic:
            out["tutor"]["topic_name"] = topic["name"]
            out["tutor"]["diagram"] = tutor.DIAGRAM_FOR.get(tid)
        return (out, f"Composed {ans['kind']} answer with {len(ans['citations'])} validated citation(s)" + (" + solver result." if numeric else "."), tool,
                {"citations": [c["doc_name"] for c in ans["citations"]]})
    topic = knowledge.topic(sid, tid) if tid else None
    if mode == "socratic":
        if not topic:
            raise ValueError("Choose a topic for Socratic mode")
        st = tutor.socratic_start(topic)
        return ({"tutor": {"mode": "socratic", "topic_id": tid, "topic_name": topic["name"]},
                 "socratic": {"question": st["question"], "hint": st["hint"], "turn": 0, "max_turns": MAX_SOCRATIC_TURNS}},
                f"Opened Socratic dialogue on {topic['name']} (no explanation given first).", "tutor.socratic_start", {})
    if not topic:
        raise ValueError("Topic not found for this tutor mode")
    other = knowledge.topic(sid, s["compare_with"]) if s.get("compare_with") else None
    ctx = ""
    if s.get("hits"):
        ctx = "\n".join(h["text"] for h in s["hits"][:3])
    t = tutor.teach(topic, mode, s.get("question", ""), other, ctx)
    return ({"tutor": t}, f"Prepared '{t['mode_label']}' for {topic['name']} ({'live AI' if not t['offline'] else 'offline templates'}).",
            "tutor.teach", {"mode": mode})


def _after_tutor(s: State) -> str:
    return "END" if s.get("error") or s.get("mode") == "socratic" else "assessment"


@_node("Assessment Agent")
def assessment_node(s: State):
    sid, pid = s["subject_id"], s["profile_id"]
    if s.get("socratic_reply") is not None:  # Socratic turn evaluation
        topic = knowledge.topic(sid, s["topic_id"])
        ev = tutor.socratic_evaluate(topic, s["socratic_reply"])
        turn = int(s.get("turn", 0)) + 1
        nxt = tutor.socratic_next(topic, ev, turn)
        done = turn >= MAX_SOCRATIC_TURNS
        grade = {"qid": None, "topic_id": s["topic_id"], "type": "socratic", "score": ev["coverage"], "correct": ev["understood"],
                 "difficulty": "medium", "error_tag": None if ev["understood"] else f"{s['topic_id']}-concept-gap", "grader": ev["grader"]}
        return ({"grades": [grade], "understood": ev["understood"],
                 "socratic": {"evaluation": ev, "next": None if done else nxt, "turn": turn, "max_turns": MAX_SOCRATIC_TURNS,
                              "finished": done, "feedback": nxt["feedback"]}},
                f"Evaluated reply: {len(ev['matched'])}/{len(ev['matched']) + len(ev['missed'])} key points covered -> "
                f"{'understood' if ev['understood'] else 'not yet understood'}.", "tutor.socratic_evaluate", {"coverage": ev["coverage"]})
    if s.get("answers"):
        grades = exam.grade_answers(sid, s["answers"])
        if not grades:
            raise ValueError("No recognised question ids in the submitted answers")
        score = sum(g["score"] for g in grades) / len(grades)
        graders = sorted({g["grader"].split(" (")[0] for g in grades})
        return ({"grades": grades, "understood": score >= UNDERSTOOD_THRESHOLD},
                f"Graded {len(grades)} answer(s): average {score:.0%}.", "exam.grade_answers", {"graders": graders, "average": round(score, 3)})
    # prepare a check question for the topic just taught (adaptive difficulty from mastery)
    tid = s.get("topic_id")
    if not tid:
        return ({"check_question": None}, "No topic identified, so no check question prepared.", "exam.select", {})
    m = (s.get("mastery_before") or {}).get(tid, {"mastery": 0.3})["mastery"]
    diff = "easy" if m < 0.4 else "medium" if m < 0.7 else "hard"
    pool = [q for q in exam.all_questions(sid) if q["topic_id"] == tid and q["type"] == "mcq"]
    pick = next((q for q in pool if q["difficulty"] == diff), None) or (pool[0] if pool else None)
    return ({"check_question": exam.public(pick) if pick else None},
            f"Prepared a {diff} check question (mastery {m:.0%})." if pick else "No MCQ available for this topic.", "exam.select", {"difficulty": diff})


def _after_assessment(s: State) -> str:
    return "mastery" if s.get("grades") and not s.get("error") else "END"


@_node("Mastery Update Agent")
def mastery_node(s: State):
    pid, sid = s["profile_id"], s["subject_id"]
    sess = s.get("session") or uuid.uuid4().hex[:8]
    before = s.get("mastery_before") or learner.mastery_map(pid, sid)
    for g in s["grades"]:
        learner.record_attempt(pid, sid, g["topic_id"], g["score"], g["type"], g.get("qid"), g.get("difficulty") or "medium",
                               g.get("error_tag"), sess)
    if s.get("elapsed_seconds"):
        per = {}
        for g in s["grades"]:
            per[g["topic_id"]] = per.get(g["topic_id"], 0) + 1
        for tid, n in per.items():
            learner.log_study(pid, sid, tid, (s["elapsed_seconds"] / 60) * n / len(s["grades"]), "quiz")
    after = learner.mastery_map(pid, sid)
    names = {t["id"]: t["name"] for t in knowledge.topics(sid)}
    deltas = []
    for tid in sorted({g["topic_id"] for g in s["grades"]}):
        deltas.append({"topic_id": tid, "name": names.get(tid, tid), "before": before[tid]["mastery"], "after": after[tid]["mastery"],
                       "delta": round(after[tid]["mastery"] - before[tid]["mastery"], 4), "status": after[tid]["status"]})
    return ({"mastery_after": after, "deltas": deltas, "session": sess},
            "Updated mastery: " + "; ".join(f"{d['name']} {d['before']:.0%}->{d['after']:.0%}" for d in deltas[:4]) + ".",
            "learner.record_attempt + mastery model", {"deltas": deltas})


def _after_mastery(s: State) -> str:
    if s.get("error"):
        return "END"
    if s.get("understood") or int(s.get("remediation_round", 0)) >= MAX_REMEDIATION:
        return "curriculum"
    return "remediation"


@_node("Tutor Agent")
def remediation_node(s: State):
    sid, pid = s["subject_id"], s["profile_id"]
    rnd = int(s.get("remediation_round", 0)) + 1
    worst = min(s["grades"], key=lambda g: g["score"])
    tid = worst["topic_id"]
    topic = knowledge.topic(sid, tid)
    mm = s.get("mastery_after") or learner.mastery_map(pid, sid)
    gaps = learner.prerequisite_gaps(sid, tid, mm)
    prev = (s.get("tutor") or {}).get("mode")
    rotation = ["analogy", "diagram", "revision", "explain"]
    mode = next((m for m in rotation if m != prev and (m != "analogy" or topic["body"].get("analogy"))), "explain")
    t = tutor.teach(topic, mode, "", None, "")
    fix_first = gaps[0] if gaps else None
    return ({"remediation": {"topic_id": tid, "topic_name": topic["name"], "mode": mode, "tutor": t, "prerequisite_gap": gaps, "round": rnd,
                             "advice": (f"Go back to '{fix_first['name']}' first (mastery {fix_first['mastery']:.0%}), then retry." if fix_first
                                        else f"Re-read '{topic['name']}' using the {mode} view, then retry a similar question.")},
             "remediation_round": rnd},
            f"Not understood: re-explaining {topic['name']} in '{mode}' mode (round {rnd}/{MAX_REMEDIATION})" +
            (f"; prerequisite gap detected in {fix_first['name']}." if fix_first else "."),
            "tutor.teach + learner.prerequisite_gaps", {"gaps": [g["name"] for g in gaps]})


@_node("Curriculum Planning Agent")
def curriculum_node(s: State):
    pid, sid = s["profile_id"], s["subject_id"]
    rec = learner.recommend_next(pid, sid)
    plan = planner.build_plan(pid, sid)
    summ = plan["summary"]
    return ({"recommendation": rec, "plan_summary": summ},
            f"Next: {rec.get('action', '-')} {rec.get('topic_name', '')}. Plan rebuilt ({summ.get('planned_minutes', 0)} min over {summ.get('days', 0)} days); "
            f"{len(summ.get('added', []))} added, {len(summ.get('removed', []))} removed.",
            "planner.build_plan + learner.recommend_next", {"why": rec.get("why", [])})


@_node("Revision Agent")
def revision_node(s: State):
    pid, sid = s["profile_id"], s["subject_id"]
    wrong = [g for g in s["grades"] if not g.get("correct")]
    added = 0
    for g in wrong:
        q = exam.question_by_id(sid, g["qid"]) if g.get("qid") else None
        if not q:
            continue
        back = (f"{q['options'][q['answer']]} - {q['explanation']}" if q["type"] == "mcq" else q["model_answer"])
        try:
            db.x("INSERT INTO flashcards(profile_id,subject_id,topic_id,front,back,due) VALUES(?,?,?,?,?,?)",
                 (pid, sid, q["topic_id"], q["question"], back, db.now()))
            added += 1
        except Exception:  # noqa: BLE001 duplicate card
            pass
    stats = exam.deck_stats(pid, sid)
    return ({"revision": {"flashcards_added": added, **stats}},
            f"Added {added} flashcard(s) from missed questions; {stats['due']} card(s) due for spaced review.", "exam.flashcards (SM-2)", {})


# ------------------------------------------------------------------ graph
def build():
    g = StateGraph(State)
    N = lambda n: n + "_agent"  # node names must differ from state keys (profile, tutor, ...)
    for n, fn in [("profile", profile_node), ("retrieval", retrieval_node), ("no_material", no_material_node), ("tutor", tutor_node),
                  ("assessment", assessment_node), ("mastery", mastery_node), ("remediation", remediation_node),
                  ("curriculum", curriculum_node), ("revision", revision_node)]:
        g.add_node(N(n), fn)
    g.add_edge(START, N("profile"))
    g.add_conditional_edges(N("profile"), _route_after_profile, {"retrieval": N("retrieval"), "tutor": N("tutor"), "assessment": N("assessment"), "END": END})
    g.add_conditional_edges(N("retrieval"), _route_after_retrieval, {"tutor": N("tutor"), "no_material": N("no_material"), "END": END})
    g.add_edge(N("no_material"), END)
    g.add_conditional_edges(N("tutor"), _after_tutor, {"assessment": N("assessment"), "END": END})
    g.add_conditional_edges(N("assessment"), _after_assessment, {"mastery": N("mastery"), "END": END})
    g.add_conditional_edges(N("mastery"), _after_mastery, {"curriculum": N("curriculum"), "remediation": N("remediation"), "END": END})
    g.add_edge(N("remediation"), N("curriculum"))
    g.add_edge(N("curriculum"), N("revision"))
    g.add_edge(N("revision"), END)
    return g.compile()


GRAPH = build()


def run(**state) -> dict:
    state.setdefault("events", [])
    final = GRAPH.invoke(state, {"recursion_limit": RECURSION_LIMIT})
    evs = final.get("events", [])
    for i, e in enumerate(evs, 1):
        e["seq"] = i
    rid = uuid.uuid4().hex[:10]
    db.x("INSERT INTO agent_runs(id,profile_id,subject_id,kind,events,ts) VALUES(?,?,?,?,?,?)",
         (rid, state["profile_id"], state["subject_id"], state.get("mode") or ("assess" if state.get("answers") else "ask"), db.j(evs), db.now()))
    final["run_id"] = rid
    return final
