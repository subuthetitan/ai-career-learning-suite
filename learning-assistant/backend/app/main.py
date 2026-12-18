from __future__ import annotations

import datetime as dt
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import agents, config, db, solvers
from .providers import ProviderError, llm
from .services import exam, ingest, knowledge, learner, planner, tutor
from .services.retrieval import retriever


def _warm():
    try:
        retriever.ensure_embedded("cn")
    except Exception:  # noqa: BLE001
        pass


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    knowledge.seed_builtin()
    learner.ensure_profiles()
    threading.Thread(target=_warm, daemon=True).start()
    yield


app = FastAPI(title="SYNAPSE Learning Assistant API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def _need_subject(sid: str) -> dict:
    s = db.q1("SELECT * FROM subjects WHERE id=?", (sid,))
    if not s:
        raise HTTPException(404, "Unknown subject")
    return s


def _need_profile(pid: str) -> dict:
    try:
        return learner.get_profile(pid)
    except KeyError:
        raise HTTPException(404, "Unknown profile")


# ------------------------------------------------------------------ models
class AskReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    question: str = Field(min_length=2, max_length=1000)
    topic_id: str | None = None


class TutorReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    topic_id: str
    mode: str
    compare_with: str | None = None
    question: str = Field(default="", max_length=600)


class SocraticReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    topic_id: str
    reply: str | None = Field(default=None, max_length=2000)
    turn: int = Field(default=0, ge=0, le=10)


class SolveReq(BaseModel):
    kind: str | None = None
    params: dict = {}
    question: str | None = Field(default=None, max_length=500)


class QuizReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    n: int = Field(default=8, ge=1, le=40)
    topics: list[str] | None = None
    difficulty: str | None = None
    types: list[str] | None = None
    marks: list[int] | None = None
    kind: str = "quiz"
    timed_seconds: int | None = Field(default=None, ge=30, le=14400)
    adaptive: bool = True


class SubmitReq(BaseModel):
    answers: dict[str, object]
    elapsed_seconds: float = Field(default=0, ge=0, le=86400)


class SubjectReq(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    code: str | None = Field(default=None, max_length=20)


class TopicReq(BaseModel):
    id: str | None = None
    name: str = Field(min_length=2, max_length=80)
    layer: str | None = Field(default="Custom", max_length=40)
    prereqs: list[str] = []
    explanation: str | None = Field(default=None, max_length=4000)


class ProfileReq(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class ProfileUpdate(BaseModel):
    exam_date: str | None = None
    daily_minutes: int | None = None


class ConfidenceReq(BaseModel):
    profile_id: str
    subject_id: str = "cn"
    topic_id: str
    level: float = Field(ge=0, le=1)


class CardReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    topics: list[str] | None = None


class ReviewReq(BaseModel):
    profile_id: str = "demo"
    rating: int = Field(ge=0, le=3)


class GenReq(BaseModel):
    subject_id: str = "cn"
    topic_id: str
    n: int = Field(default=4, ge=1, le=8)


class ModeReq(BaseModel):
    offline: bool


# ------------------------------------------------------------------ status
@app.get("/api/health")
def health():
    return {"ok": True, "service": "synapse-learning-assistant", "port": config.API_PORT}


@app.get("/api/status")
def status():
    return {"ai": llm.status(), "retrieval": retriever.status(),
            "db": {"subjects": db.q1("SELECT COUNT(*) c FROM subjects")["c"], "documents": db.q1("SELECT COUNT(*) c FROM documents")["c"],
                   "chunks": db.q1("SELECT COUNT(*) c FROM chunks")["c"]},
            "max_upload_mb": config.MAX_UPLOAD_BYTES // (1024 * 1024), "allowed_types": sorted(config.ALLOWED_EXT)}


@app.post("/api/mode")
def set_mode(r: ModeReq):
    llm.forced_offline = r.offline
    return llm.status()


# ------------------------------------------------------------------ subjects & topics
@app.get("/api/subjects")
def subjects():
    return knowledge.list_subjects()


@app.post("/api/subjects")
def new_subject(r: SubjectReq):
    return knowledge.create_subject(r.name, r.code)


@app.delete("/api/subjects/{sid}")
def del_subject(sid: str):
    try:
        knowledge.delete_subject(sid)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"deleted": sid}


@app.get("/api/subjects/{sid}/topics")
def get_topics(sid: str):
    _need_subject(sid)
    return knowledge.topics(sid)


@app.get("/api/subjects/{sid}/topics/{tid}")
def get_topic(sid: str, tid: str):
    t = knowledge.topic(sid, tid)
    if not t:
        raise HTTPException(404, "Unknown topic")
    t["prerequisite_names"] = [x["name"] for x in knowledge.topics(sid) if x["id"] in t["prereqs"]]
    return t


@app.post("/api/subjects/{sid}/topics")
def add_topic(sid: str, r: TopicReq):
    s = _need_subject(sid)
    if s["builtin"]:
        raise HTTPException(400, "Built-in topics are fixed. Create your own subject to edit topics.")
    return knowledge.upsert_topic(sid, r.id, r.name, r.layer, r.prereqs, {"explanation": r.explanation} if r.explanation else None)


@app.delete("/api/subjects/{sid}/topics/{tid}")
def rm_topic(sid: str, tid: str):
    try:
        knowledge.delete_topic(sid, tid)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"deleted": tid}


@app.post("/api/subjects/{sid}/derive-topics")
def derive(sid: str):
    s = _need_subject(sid)
    if s["builtin"]:
        raise HTTPException(400, "Built-in subject already has an authored topic graph")
    return knowledge.derive_topics(sid)


@app.get("/api/subjects/{sid}/graph")
def graph(sid: str, profile_id: str = "demo"):
    _need_subject(sid)
    mm = learner.mastery_map(profile_id, sid)
    ts = knowledge.topics(sid)
    nodes = [{"id": t["id"], "name": t["name"], "layer": t["layer"], **{k: mm[t["id"]][k] for k in ("mastery", "attempts", "status")}} for t in ts]
    edges = [{"source": p, "target": t["id"]} for t in ts for p in t["prereqs"]]
    return {"nodes": nodes, "edges": edges}


# ------------------------------------------------------------------ documents
@app.get("/api/subjects/{sid}/documents")
def docs(sid: str):
    _need_subject(sid)
    return ingest.list_documents(sid)


@app.post("/api/subjects/{sid}/documents")
async def upload(sid: str, file: UploadFile = File(...)):
    _need_subject(sid)
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    try:
        return ingest.add_document(sid, file.filename or "upload", data)
    except ingest.IngestError as e:
        raise HTTPException(400, str(e))


@app.delete("/api/documents/{doc_id}")
def rm_doc(doc_id: str):
    if not ingest.delete_document(doc_id):
        raise HTTPException(404, "Unknown document")
    return {"deleted": doc_id}


@app.post("/api/documents/{doc_id}/reindex")
def reindex(doc_id: str):
    try:
        d = ingest.reindex_document(doc_id)
    except ingest.IngestError as e:
        raise HTTPException(400, str(e))
    if not d:
        raise HTTPException(404, "Unknown document")
    return d


@app.get("/api/documents/{doc_id}/chunks")
def doc_chunks(doc_id: str, limit: int = Query(20, le=200)):
    return db.q("SELECT id, page, idx, heading, substr(text,1,400) AS text FROM chunks WHERE doc_id=? ORDER BY idx LIMIT ?", (doc_id, limit))


# ------------------------------------------------------------------ profiles
@app.get("/api/profiles")
def profiles():
    return learner.profiles()


@app.post("/api/profiles")
def new_profile(r: ProfileReq):
    return learner.create_profile(r.name)


@app.put("/api/profiles/{pid}")
def upd_profile(pid: str, r: ProfileUpdate):
    _need_profile(pid)
    if r.exam_date:
        try:
            dt.date.fromisoformat(r.exam_date)
        except ValueError:
            raise HTTPException(400, "exam_date must be YYYY-MM-DD")
    return learner.update_profile(pid, r.exam_date, r.daily_minutes)


@app.post("/api/profiles/{pid}/reset")
def reset_profile(pid: str):
    _need_profile(pid)
    learner.reset_profile(pid)
    return {"reset": pid, "note": "Demo data was re-seeded with synthetic history." if pid == "demo" else "All progress for this profile was cleared."}


# ------------------------------------------------------------------ ask / tutor
def _run(**kw):
    try:
        return agents.run(**kw)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"Agent workflow failed: {type(e).__name__}")


def _events(final):
    return final.get("events", [])


@app.post("/api/ask")
def ask(r: AskReq):
    _need_subject(r.subject_id)
    _need_profile(r.profile_id)
    f = _run(profile_id=r.profile_id, subject_id=r.subject_id, question=r.question, topic_id=r.topic_id, mode="ask")
    if f.get("error"):
        raise HTTPException(400, f["error"])
    ans = f.get("answer", {})
    db.x("INSERT INTO qa_history(profile_id,subject_id,question,answer,mode,citations,provider,grounded,ts) VALUES(?,?,?,?,?,?,?,?,?)",
         (r.profile_id, r.subject_id, r.question, ans.get("text"), ans.get("kind"), db.j(ans.get("citations", [])),
          llm.provider.name if llm.live else "offline", int(bool(ans.get("grounded"))), db.now()))
    return {"answer": ans, "topic_id": f.get("topic_id"), "tutor": f.get("tutor"), "check_question": f.get("check_question"),
            "retrieval": {"method": f.get("retrieval_method"), "scope": f.get("scope"), "relevant": f.get("relevant"),
                          "hits": [{k: h[k] for k in ("doc_name", "page", "heading", "score", "semantic", "snippet", "source")} for h in f.get("hits", [])]},
            "events": _events(f), "run_id": f.get("run_id"), "ai": llm.status()["mode"]}


@app.post("/api/tutor")
def tutor_ep(r: TutorReq):
    _need_subject(r.subject_id)
    _need_profile(r.profile_id)
    if r.mode not in tutor.MODES or r.mode == "numerical":
        raise HTTPException(400, "Unknown tutor mode")
    if r.mode == "compare" and not r.compare_with:
        raise HTTPException(400, "Choose a second topic to compare")
    f = _run(profile_id=r.profile_id, subject_id=r.subject_id, topic_id=r.topic_id, mode=r.mode, compare_with=r.compare_with, question=r.question)
    if f.get("error"):
        raise HTTPException(400, f["error"])
    return {"tutor": f.get("tutor"), "socratic": f.get("socratic"), "check_question": f.get("check_question"), "events": _events(f),
            "run_id": f.get("run_id")}


@app.post("/api/tutor/socratic")
def socratic(r: SocraticReq):
    _need_subject(r.subject_id)
    _need_profile(r.profile_id)
    f = _run(profile_id=r.profile_id, subject_id=r.subject_id, topic_id=r.topic_id, mode="socratic", socratic_reply=r.reply, turn=r.turn)
    if f.get("error"):
        raise HTTPException(400, f["error"])
    return {"socratic": f.get("socratic"), "understood": f.get("understood"), "deltas": f.get("deltas"), "remediation": f.get("remediation"),
            "recommendation": f.get("recommendation"), "events": _events(f), "run_id": f.get("run_id")}


@app.post("/api/solve")
def solve(r: SolveReq):
    try:
        return tutor.numerical(r.kind, r.params, r.question)
    except solvers.SolverError as e:
        raise HTTPException(400, str(e))


@app.get("/api/qa/history")
def qa_hist(profile_id: str = "demo", subject_id: str = "cn", limit: int = 30):
    rows = db.q("SELECT * FROM qa_history WHERE profile_id=? AND subject_id=? ORDER BY ts DESC LIMIT ?", (profile_id, subject_id, min(limit, 100)))
    for r in rows:
        r["citations"] = db.unj(r["citations"], [])
    return rows


@app.get("/api/modes")
def modes():
    return [{"id": k, "label": v} for k, v in tutor.MODES.items()]


# ------------------------------------------------------------------ exam prep
@app.get("/api/subjects/{sid}/questions")
def questions(sid: str, topic: str | None = None, difficulty: str | None = None, type: str | None = None, marks: int | None = None,
              limit: int = Query(50, le=300)):
    _need_subject(sid)
    exam.ensure_auto_questions(sid)
    qs = exam.all_questions(sid)
    if topic:
        qs = [q for q in qs if q["topic_id"] == topic]
    if difficulty:
        qs = [q for q in qs if q["difficulty"] == difficulty]
    if type:
        qs = [q for q in qs if q["type"] == type]
    if marks:
        qs = [q for q in qs if q["marks"] == marks]
    return {"total": len(qs), "questions": [exam.public(q) for q in qs[:limit]], "disclaimer": exam.DISCLAIMER}


@app.get("/api/subjects/{sid}/questions/stats")
def qstats(sid: str):
    _need_subject(sid)
    exam.ensure_auto_questions(sid)
    return exam.bank_stats(sid)


@app.post("/api/questions/generate")
def gen_questions(r: GenReq):
    try:
        qs = exam.generate_live(r.subject_id, r.topic_id, r.n)
    except ProviderError as e:
        raise HTTPException(503, f"Live generation unavailable: {e}")
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"generated": len(qs), "questions": [exam.public(q) for q in qs]}


@app.post("/api/quiz")
def make_quiz(r: QuizReq):
    _need_subject(r.subject_id)
    _need_profile(r.profile_id)
    try:
        return exam.generate_quiz(r.profile_id, r.subject_id, r.n, r.topics, r.difficulty, r.types, r.marks, r.kind, r.timed_seconds, r.adaptive)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/quiz/{quiz_id}/submit")
def submit_quiz(quiz_id: str, r: SubmitReq):
    quiz = db.q1("SELECT * FROM quizzes WHERE id=?", (quiz_id,))
    if not quiz:
        raise HTTPException(404, "Unknown quiz")
    if quiz["completed"]:
        raise HTTPException(409, "This quiz was already submitted")
    ids = set(db.unj(quiz["questions"], []))
    answers = {k: v for k, v in r.answers.items() if k in ids}
    for qid in ids:
        answers.setdefault(qid, None)
    f = _run(profile_id=quiz["profile_id"], subject_id=quiz["subject_id"], answers=answers, elapsed_seconds=r.elapsed_seconds)
    if f.get("error"):
        raise HTTPException(400, f["error"])
    grades = f["grades"]
    got = sum(g["score"] * g["marks"] for g in grades)
    total = sum(g["marks"] for g in grades)
    names = {t["id"]: t["name"] for t in knowledge.topics(quiz["subject_id"])}
    by_topic: dict[str, list[float]] = {}
    for g in grades:
        by_topic.setdefault(g["topic_id"], []).append(g["score"])
    result = {"score": round(got, 2), "total": total, "percent": round(100 * got / total, 1) if total else 0,
              "by_topic": [{"topic_id": k, "name": names.get(k, k), "accuracy": round(sum(v) / len(v), 3), "n": len(v)} for k, v in by_topic.items()]}
    db.x("UPDATE quizzes SET completed=?, score=?, result=? WHERE id=?", (db.now(), got, db.j(result), quiz_id))
    weak = sorted(result["by_topic"], key=lambda x: x["accuracy"])[:3]
    return {"result": result, "grades": grades, "deltas": f.get("deltas"), "understood": f.get("understood"), "remediation": f.get("remediation"),
            "recommendation": f.get("recommendation"), "plan_summary": f.get("plan_summary"), "revision": f.get("revision"),
            "weak_in_this_quiz": [w for w in weak if w["accuracy"] < 0.6], "events": _events(f), "run_id": f.get("run_id")}


class CheckReq(BaseModel):
    profile_id: str = "demo"
    subject_id: str = "cn"
    qid: str
    answer: int | str | None = None


@app.post("/api/quiz/check")
def check_one(r: CheckReq):
    """Grade a single question through the full assessment -> mastery -> curriculum agent path."""
    q = exam.question_by_id(r.subject_id, r.qid)
    if not q:
        raise HTTPException(404, "Unknown question")
    f = _run(profile_id=r.profile_id, subject_id=r.subject_id, answers={r.qid: r.answer})
    if f.get("error"):
        raise HTTPException(400, f["error"])
    g, d = f["grades"][0], f["deltas"][0]
    return {**g, "mastery_before": d["before"], "mastery_after": d["after"], "remediation": f.get("remediation"),
            "recommendation": f.get("recommendation"), "events": _events(f)}


@app.post("/api/flashcards/build")
def build_cards(r: CardReq):
    return exam.build_deck(r.profile_id, r.subject_id, r.topics)


@app.get("/api/flashcards/due")
def cards_due(profile_id: str = "demo", subject_id: str = "cn"):
    return {"cards": exam.due_cards(profile_id, subject_id), **exam.deck_stats(profile_id, subject_id)}


@app.post("/api/flashcards/{card_id}/review")
def review(card_id: int, r: ReviewReq):
    try:
        return exam.review_card(r.profile_id, card_id, r.rating)
    except KeyError:
        raise HTTPException(404, "Unknown card")


# ------------------------------------------------------------------ progress / planning
@app.get("/api/progress")
def progress(profile_id: str = "demo", subject_id: str = "cn"):
    _need_profile(profile_id)
    _need_subject(subject_id)
    o = learner.overview(profile_id, subject_id)
    o["recommendation"] = learner.recommend_next(profile_id, subject_id)
    o["profile"] = learner.get_profile(profile_id)
    o["topics"] = [{"id": t["id"], "name": t["name"], "layer": t["layer"]} for t in knowledge.topics(subject_id)]
    return o


@app.get("/api/recommend")
def recommend(profile_id: str = "demo", subject_id: str = "cn"):
    return learner.recommend_next(profile_id, subject_id)


@app.post("/api/confidence")
def confidence(r: ConfidenceReq):
    _need_profile(r.profile_id)
    learner.set_confidence(r.profile_id, r.subject_id, r.topic_id, r.level)
    return {"ok": True}


@app.get("/api/plan")
def get_plan(profile_id: str = "demo", subject_id: str = "cn"):
    return {**planner.get_plan(profile_id, subject_id), "profile": learner.get_profile(profile_id)}


@app.post("/api/plan/generate")
def gen_plan(profile_id: str = "demo", subject_id: str = "cn"):
    _need_profile(profile_id)
    _need_subject(subject_id)
    return planner.build_plan(profile_id, subject_id)


@app.post("/api/plan/sessions/{sid}/complete")
def complete(sid: int, profile_id: str = "demo", minutes: int | None = None):
    try:
        s = planner.complete_session(profile_id, sid, minutes)
    except KeyError:
        raise HTTPException(404, "Unknown session")
    plan = planner.build_plan(profile_id, s["subject_id"])
    return {"session": s, "plan_summary": plan["summary"], "recommendation": learner.recommend_next(profile_id, s["subject_id"])}


@app.post("/api/plan/sessions/{sid}/reschedule")
def resched(sid: int, profile_id: str = "demo"):
    try:
        return planner.reschedule_session(profile_id, sid)
    except KeyError:
        raise HTTPException(404, "Unknown session")


# ------------------------------------------------------------------ agents
@app.get("/api/agents/graph")
def agent_graph():
    return {"nodes": agents.NODES, "edges": [{"from": a, "to": b, "label": c} for a, b, c in agents.EDGES],
            "limits": {"max_remediation_rounds": agents.MAX_REMEDIATION, "max_socratic_turns": agents.MAX_SOCRATIC_TURNS,
                       "recursion_limit": agents.RECURSION_LIMIT}}


@app.get("/api/agents/runs")
def agent_runs(profile_id: str = "demo", limit: int = 10):
    rows = db.q("SELECT id, subject_id, kind, events, ts FROM agent_runs WHERE profile_id=? ORDER BY ts DESC LIMIT ?", (profile_id, min(limit, 50)))
    for r in rows:
        r["events"] = db.unj(r["events"], [])
    return rows


@app.get("/api/about")
def about():
    return {"project": "SYNAPSE - Adaptive AI Learning Assistant", "course": "Agentic AI", "subject_default": "Computer Networks (BCS502)",
            "student": "Priyanka Chockalinga Kaviraj", "usn": "1CR24CS137", "section": "5B",
            "institution": "CMR Institute of Technology, Bengaluru", "academic_year": "2026-2027",
            "auth_note": "The profile selector is a local convenience, not authentication."}


# ------------------------------------------------------------------ static UI
if config.FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=config.FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        f = (config.FRONTEND_DIST / path).resolve()
        if path and f.is_file() and config.FRONTEND_DIST.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(config.FRONTEND_DIST / "index.html")
