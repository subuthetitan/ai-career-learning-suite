from __future__ import annotations
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from ..core.db import get_db, rows, one, jl, current_profile_id
from ..interview import graph as G, bank

router = APIRouter(prefix="/api/interviews", tags=["interviews"])

TYPES = [("technical", "Technical (CS fundamentals)"), ("dsa", "DSA concepts"), ("system-design", "System design"), ("behavioral", "Behavioral"),
         ("hr", "HR"), ("project", "Project-based"), ("resume", "Resume-based"), ("role-specific", "Role-specific"), ("mixed", "Mixed placement round")]


class StartIn(BaseModel):
    type: str = "technical"
    difficulty: str = Field("adaptive", pattern="^(beginner|intermediate|advanced|adaptive)$")
    duration_min: int = Field(20, ge=5, le=90)


class AnswerIn(BaseModel):
    answer: str = Field(max_length=6000)


@router.get("/options")
def options():
    return {"types": [{"id": a, "label": b} for a, b in TYPES], "difficulties": ["beginner", "intermediate", "advanced", "adaptive"],
            "durations": [10, 20, 30, 45], "bank_size": len(bank.load_bank())}


@router.post("/start")
def start(b: StartIn, pid: str = Depends(current_profile_id)):
    if b.type not in dict(TYPES):
        raise HTTPException(422, "unknown interview type")
    with get_db() as db:
        demo = (one(db, "SELECT is_demo FROM profiles WHERE id=?", (pid,)) or {}).get("is_demo", 0)
    return G.start_session(pid, b.type, b.difficulty, b.duration_min, 0)


def _own(db, sid, pid):
    r = one(db, "SELECT * FROM interview_sessions WHERE id=? AND profile_id=?", (sid, pid))
    if not r:
        raise HTTPException(404, "session not found")
    return r


@router.post("/{sid}/answer")
def answer(sid: str, b: AnswerIn, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        _own(db, sid, pid)
    try:
        return G.submit_answer(sid, b.answer)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.post("/{sid}/finish")
def finish(sid: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        _own(db, sid, pid)
    return G.finish_early(sid)


@router.get("/{sid}")
def get_session(sid: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        r = _own(db, sid, pid)
    st = json.loads(r["state"] or "{}")
    if not st:
        return {"session_id": sid, "status": r["status"]}
    return G.public_state(st)


@router.get("")
def list_sessions(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return rows(db, "SELECT id,type,difficulty,status,score,duration_min,created_at,finished_at,is_demo FROM interview_sessions WHERE profile_id=? ORDER BY created_at DESC LIMIT 100", (pid,))


@router.get("/{sid}/report")
def report(sid: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        r = _own(db, sid, pid)
    rep = jl(r["report"])
    if not rep:
        raise HTTPException(409, "session not finished")
    return rep


@router.get("/{sid}/report.md", response_class=PlainTextResponse)
def report_md(sid: str, pid: str = Depends(current_profile_id)):
    rep = report(sid, pid)
    L = [f"# Interview report ({rep['type']})", "", f"**Overall score:** {rep['overall_score']}/100", "", rep["summary"], "", f"_{rep['evaluator_note']}_", "",
         "## Skill scores", *[f"- {k}: {v}" for k, v in rep["skill_scores"].items()], "", "## Improvement priorities", *[f"- {x}" for x in rep["improvement_priorities"]], "",
         "## Questions and feedback"]
    for i, q in enumerate(rep["questions"], 1):
        L += [f"### {i}. {q['question']}{' (follow-up)' if q['is_followup'] else ''}", f"Score: {q['score']}/100", "", f"Your answer: {q['answer']}", "",
              "Strengths: " + "; ".join(q["strengths"] or ["-"]), "Mistakes: " + "; ".join(q["mistakes"] or ["-"]),
              "Missing: " + "; ".join(q["missing_concepts"] or ["-"]), "Improved outline:", *[f"  - {x}" for x in q["improved_outline"]], f"Practice: {q['practice_exercise']}", ""]
    L += ["## Suggested next session", rep["suggested_next_session"]]
    return "\n".join(L)


@router.get("/graph/definition")
def graph_def():
    return {"nodes": G.NODE_ORDER, "edges": G.GRAPH_EDGES}
