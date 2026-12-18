from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..coding import service as svc
from ..coding.sandbox import detect_languages
from ..core.db import current_profile_id, get_db, one, rows, jl

router = APIRouter(prefix="/api/coding", tags=["coding"])


class RunIn(BaseModel):
    problem_id: str = Field(max_length=80)
    language: str = Field("python", max_length=20)
    code: str = Field(max_length=60000)
    elapsed_s: float = Field(0, ge=0, le=86400)


class HintIn(BaseModel):
    problem_id: str = Field(max_length=80)
    level: int = Field(ge=1, le=4)
    code: str | None = Field(None, max_length=60000)
    confirm: bool = False


def _problem(pid: str):
    p = svc.get_problem(pid)
    if not p:
        raise HTTPException(404, "Unknown problem")
    return p


@router.get("/languages")
def languages():
    return detect_languages()


@router.get("/problems")
def problems(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        prog = svc.progress_map(db, pid)
    out = []
    for p in svc.bank().values():
        s = p.summary()
        s["progress"] = prog.get(p.id, {"attempts": 0, "submits": 0, "solved": False, "best": 0.0, "last_status": None})
        out.append(s)
    return out


@router.get("/problems/{problem_id}")
def problem_detail(problem_id: str, pid: str = Depends(current_profile_id)):
    p = _problem(problem_id)
    d = p.detail()
    with get_db() as db:
        d["progress"] = svc.progress_map(db, pid).get(p.id, {"attempts": 0, "submits": 0, "solved": False, "best": 0.0, "last_status": None})
        d["hints_used"] = svc.hints_used(db, pid, p.id)
        last = one(db, "SELECT code, language FROM coding_attempts WHERE profile_id=? AND problem_id=? ORDER BY id DESC LIMIT 1", (pid, p.id))
    d["last_code"] = last
    d["public_tests"] = [{"label": t.label, "input": svc._shrink(t.args), "expected": svc._shrink(t.expected)} for t in p.public_tests()]
    d["hidden_test_count"] = len(p.hidden_tests())
    d["limits"] = {"per_test_s": 2.0, "memory_mb": 256}
    return d


def _run(body: RunIn, pid: str, kind: str):
    p = _problem(body.problem_id)
    try:
        rep = svc.execute(p, body.language, body.code, include_hidden=(kind == "submit"))
    except svc.Busy as e:
        raise HTTPException(429, str(e))
    except ValueError as e:
        raise HTTPException(422, str(e))
    with get_db() as db:
        extra = svc.record_attempt(db, pid, p, body.language, body.code, kind, rep, body.elapsed_s)
        prog = svc.progress_map(db, pid).get(p.id)
    rep.update(extra)
    rep["kind"] = kind
    rep["problem_id"] = p.id
    rep["progress"] = prog
    rep["source"] = "executed in isolated subprocess (never inferred by an AI model)"
    if kind == "submit":
        rep["explanation_unlocked"] = True
        if rep["status"] == "Accepted":
            rep["complexity"] = {"time": p.time, "space": p.space}
    return rep


@router.post("/run")
def run(body: RunIn, pid: str = Depends(current_profile_id)):
    return _run(body, pid, "run")


@router.post("/submit")
def submit(body: RunIn, pid: str = Depends(current_profile_id)):
    return _run(body, pid, "submit")


@router.post("/hint")
def hint(body: HintIn, pid: str = Depends(current_profile_id)):
    p = _problem(body.problem_id)
    with get_db() as db:
        n = one(db, "SELECT COUNT(*) AS n FROM coding_attempts WHERE profile_id=? AND problem_id=?", (pid, p.id))["n"]
        h = svc.make_hint(p, body.level, body.code, n, body.confirm)
        if not h.get("locked"):
            db.execute("INSERT INTO coding_hints(profile_id,problem_id,level,source) VALUES(?,?,?,?)", (pid, p.id, body.level, h["source"]))
            from ..core.activity import emit_event
            emit_event(db, pid, "coding-hint", "Hint Coach", "done", "curated_hints" if h["source"] == "curated" else "llm.complete_json",
                       f"Gave level {body.level} hint for {p.title} ({h['source']})", 1, h["label"])
    return h


@router.get("/attempts")
def attempts(problem_id: str | None = None, pid: str = Depends(current_profile_id)):
    q = "SELECT id,problem_id,language,kind,status,passed,total,runtime_ms,hints_used,created_at FROM coding_attempts WHERE profile_id=?"
    args: list = [pid]
    if problem_id:
        q += " AND problem_id=?"
        args.append(problem_id)
    with get_db() as db:
        return rows(db, q + " ORDER BY id DESC LIMIT 100", tuple(args))


@router.get("/attempts/{attempt_id}")
def attempt(attempt_id: int, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        r = one(db, "SELECT * FROM coding_attempts WHERE id=? AND profile_id=?", (attempt_id, pid))
    if not r:
        raise HTTPException(404, "Not found")
    return r


@router.get("/recommend")
def recommend(limit: int = 3, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        profile = one(db, "SELECT * FROM profiles WHERE id=?", (pid,))
        return svc.recommend_problems(db, profile, max(1, min(limit, 6)))


@router.get("/for-skill/{skill_id}")
def for_skill(skill_id: str, pid: str = Depends(current_profile_id)):
    """Problems that exercise a skill (used by the constellation 'Start targeted practice' button)."""
    with get_db() as db:
        prog = svc.progress_map(db, pid)
    ps = [p for p in svc.bank().values() if skill_id in p.skills]
    ps.sort(key=lambda p: (bool(prog.get(p.id, {}).get("solved")), p.difficulty, p.id))
    return [dict(p.summary(), solved=bool(prog.get(p.id, {}).get("solved"))) for p in ps]
