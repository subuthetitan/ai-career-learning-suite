"""Coding Arena service layer: bank access, execution, evidence recording, hints, recommendations."""
from __future__ import annotations
import json, threading, time, uuid
from functools import lru_cache
from pydantic import BaseModel, Field

from ..core import llm
from ..core.activity import emit_event, log_activity
from ..core.db import one, rows
from ..core.mastery import record_evidence, get_mastery
from ..core.recommend import rank_skills
from ..core.taxonomy import skill_name
from .bank import load_all
from .sandbox import run_tests, detect_languages

_slots = threading.BoundedSemaphore(3)
PREVIEW = 1500


class Busy(Exception):
    pass


@lru_cache(maxsize=1)
def bank() -> dict:
    return {p.id: p for p in load_all()}


def get_problem(pid: str):
    return bank().get(pid)


def lang_enabled(language: str) -> dict:
    for l in detect_languages():
        if l["id"] == language:
            return l
    return {"id": language, "enabled": False, "reason": "unknown language"}


def _shrink(v):
    s = json.dumps(v)
    return v if len(s) <= PREVIEW else {"_truncated": True, "preview": s[:PREVIEW] + " ..."}


def execute(problem, language: str, code: str, include_hidden: bool) -> dict:
    l = lang_enabled(language)
    if not l["enabled"]:
        raise ValueError(f"{language} is disabled: {l['reason']}")
    tests = problem.public_tests() + (problem.hidden_tests() if include_hidden else [])
    if not _slots.acquire(timeout=20):
        raise Busy("The code runner is busy. Try again in a moment.")
    try:
        rep = run_tests(language, code, problem.spec(language), tests)
    finally:
        _slots.release()
    for t in rep["tests"]:
        for k in ("actual", "expected"):
            if k in t:
                t[k] = _shrink(t[k])
    # attach the input of public tests so students can reproduce failures
    for t, src in zip(rep["tests"], tests):
        if not src.hidden:
            t["input"] = _shrink(src.args)
    return rep


ERR_TAG = {"Wrong Answer": "wrong-answer", "Runtime Error": "runtime-error", "Time Limit Exceeded": "inefficient-complexity",
           "Compile Error": "syntax-error", "Memory Limit Exceeded": "memory-blowup"}


def outcome_for(rep: dict, hints_used: int) -> tuple[float, str | None]:
    total = max(1, rep["total"])
    if rep["status"] == "Accepted":
        return max(0.6, 1.0 - 0.08 * min(hints_used, 4)), None
    frac = rep["passed"] / total
    tag = ERR_TAG.get(rep["status"], "wrong-answer")
    if rep["status"] == "Wrong Answer" and any(t["status"] == "fail" and t["hidden"] for t in rep["tests"]) and \
            all(t["status"] == "pass" for t in rep["tests"] if not t["hidden"]):
        tag = "missed-edge-case"
    return round(min(0.5, 0.5 * frac), 3), tag


def hints_used(db, pid: str, problem_id: str) -> int:
    r = one(db, "SELECT COALESCE(MAX(level),0) AS m FROM coding_hints WHERE profile_id=? AND problem_id=?", (pid, problem_id))
    return int(r["m"])


def record_attempt(db, pid: str, problem, language: str, code: str, kind: str, rep: dict, elapsed_s: float = 0) -> dict:
    hu = hints_used(db, pid, problem.id)
    db.execute("INSERT INTO coding_attempts(profile_id,problem_id,language,kind,status,passed,total,runtime_ms,code,hints_used) VALUES(?,?,?,?,?,?,?,?,?,?)",
               (pid, problem.id, language, kind, rep["status"], rep["passed"], rep["total"], rep["runtime_ms"], code[:20000], hu))
    run_id = "coding-" + uuid.uuid4().hex[:8]
    emit_event(db, pid, run_id, "Code Judge", "done" if rep["status"] == "Accepted" else "error", "sandbox.run_tests",
               f"{problem.title} ({language}, {kind}): {rep['passed']}/{rep['total']} tests passed - {rep['status']}",
               int(rep["wall_ms"]), rep["status"])
    out = {"run_id": run_id}
    if kind == "submit":
        outcome, tag = outcome_for(rep, hu)
        states = []
        for i, sk in enumerate(problem.skills):
            st = record_evidence(db, pid, sk, outcome, problem.difficulty, "coding", tag,
                                 {"problem": problem.id, "status": rep["status"], "language": language, "hints": hu})
            states.append({"skill_id": sk, "name": skill_name(sk), "mastery": st.score, "confidence": st.confidence, "attempts": st.attempts})
        lang_skill = "lang-python" if language == "python" else "lang-js"
        record_evidence(db, pid, lang_skill, min(outcome, 0.9), 1, "coding", tag, {"problem": problem.id})
        mins = max(1.0, min(45.0, elapsed_s / 60.0)) if elapsed_s else 5.0
        log_activity(db, pid, "coding", f"{problem.title}: {rep['status']}", {"problem": problem.id, "passed": rep["passed"], "total": rep["total"],
                     "language": language, "difficulty": problem.difficulty}, minutes=round(mins, 1))
        emit_event(db, pid, run_id, "Mastery Updater", "done", "record_evidence",
                   "Recorded evidence (coding source, outcome %.2f) for %s" % (outcome, ", ".join(problem.skills)), 3, f"outcome {outcome}")
        out.update(outcome=outcome, error_tag=tag, mastery=states)
    return out


# --------------------------------------------------------------- progress -----
def progress_map(db, pid: str) -> dict[str, dict]:
    res: dict[str, dict] = {}
    for r in rows(db, "SELECT problem_id, kind, status, passed, total, created_at FROM coding_attempts WHERE profile_id=? ORDER BY id", (pid,)):
        d = res.setdefault(r["problem_id"], {"attempts": 0, "submits": 0, "solved": False, "best": 0.0, "last_status": None})
        if r["kind"] == "submit":
            d["submits"] += 1
            if r["status"] == "Accepted":
                d["solved"] = True
            d["best"] = max(d["best"], r["passed"] / max(1, r["total"]))
        d["attempts"] += 1
        d["last_status"] = r["status"]
    return res


# ----------------------------------------------------------------- hints ------
class HintOut(BaseModel):
    hint: str = Field(min_length=5, max_length=700)


HINT_LABELS = {1: "Conceptual nudge", 2: "Data structure / approach", 3: "Detailed reasoning", 4: "Full solution explanation"}


def make_hint(problem, level: int, code: str | None, attempts: int, confirm: bool) -> dict:
    if level not in (1, 2, 3, 4):
        raise ValueError("level must be 1..4")
    if level == 4:
        if attempts < 1 and not confirm:
            return {"locked": True, "level": 4, "label": HINT_LABELS[4],
                    "message": "The full explanation unlocks after your first attempt, or when you confirm you want to see it."}
        return {"level": 4, "label": HINT_LABELS[4], "source": "curated", "text": problem.explanation,
                "complexity": {"time": problem.time, "space": problem.space}}
    base = problem.hints[level - 1]
    if llm.is_live() and code and len(code.strip()) > 20:
        sys_p = ("You are a coding tutor giving ONE short hint for a practice problem. Never write code, never give the full algorithm "
                 "or final answer. Level 1 = conceptual nudge, 2 = suggest a data structure or technique, 3 = reason about what is wrong "
                 "or missing in the student's attempt without fixing it. Max 3 sentences. Reply as JSON {\"hint\": \"...\"}.")
        user = (f"Problem: {problem.title}\n{problem.statement}\nHint level: {level}\nStudent code:\n{code[:3000]}\n"
                f"Reference hint for this level (do not reveal more than this): {base}")
        out = llm.complete_json(HintOut, sys_p, user)
        if out is not None and "```" not in out.hint and "def " not in out.hint and problem.fn not in out.hint:
            return {"level": level, "label": HINT_LABELS[level], "source": "ai", "text": out.hint,
                    "note": "AI-written hint personalised to your code. Test results are always from real execution."}
    return {"level": level, "label": HINT_LABELS[level], "source": "curated", "text": base,
            "note": "Curated hint (offline mode)." if not llm.is_live() else "Curated hint."}


# -------------------------------------------------------------- recommend -----
def recommend_problems(db, profile: dict, limit: int = 3) -> list[dict]:
    mastery = get_mastery(db, profile["id"])
    prog = progress_map(db, profile["id"])
    ranked = rank_skills(db, profile, mastery, limit=40)
    out, seen = [], set()
    for r in ranked:
        sk = r["skill_id"]
        cands = [p for p in bank().values() if sk in p.skills and p.id not in seen]
        if not cands:
            continue
        m = mastery[sk]
        target = 1 if m.attempts == 0 else min(3, max(1, m.max_difficulty + (1 if m.recent_rate >= 0.7 and m.attempts >= 2 else 0)))
        unsolved = [p for p in cands if not prog.get(p.id, {}).get("solved")]
        pool = unsolved or cands
        best = min(pool, key=lambda p: (abs(p.difficulty - target), p.difficulty, p.id))
        seen.add(best.id)
        ladder = (f"Difficulty {best.difficulty} is {'one rung above' if best.difficulty > m.max_difficulty else 'in line with'} your highest attempted level ({m.max_difficulty or 'none yet'})."
                  if m.attempts else "Starting at an easier problem because there is no evidence for this skill yet.")
        out.append({"kind": "problem", "ref": best.id, "problem": best.summary(), "skill_ids": best.skills, "primary_skill": sk,
                    "priority": r["priority"], "why": r["why"].replace("Practice ", f"Try '{best.title}' to practise ", 1) + " " + ladder,
                    "already_solved": bool(prog.get(best.id, {}).get("solved"))})
        if len(out) >= limit:
            break
    return out
