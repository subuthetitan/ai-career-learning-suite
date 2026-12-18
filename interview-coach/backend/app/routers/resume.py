from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ..core import llm
from ..core.activity import emit_event, log_activity
from ..core.db import current_profile_id, get_db, jl, one, rows
from ..resume import parser as rp

router = APIRouter(prefix="/api/resume", tags=["resume"])


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=90)
    description: str = Field("", max_length=1500)
    technologies: list[str] = Field(default_factory=list, max_length=20)
    responsibilities: str = Field("", max_length=1200)
    challenges: str = Field("", max_length=1200)
    results: str = Field("", max_length=600)


class ExperienceIn(BaseModel):
    title: str = Field(max_length=140)
    period: str = Field("", max_length=60)
    details: str = Field("", max_length=800)
    technologies: list[str] = Field(default_factory=list, max_length=15)


class ResumeProfileIn(BaseModel):
    languages: list[str] = Field(default_factory=list, max_length=30)
    technologies: list[str] = Field(default_factory=list, max_length=40)
    experience: list[ExperienceIn] = Field(default_factory=list, max_length=10)
    education: list[str] = Field(default_factory=list, max_length=6)


class ParseTextIn(BaseModel):
    text: str = Field(min_length=30, max_length=rp.MAX_TEXT_CHARS)


# ---------------------------------------------------------------- parsing ---
@router.post("/parse")
async def parse_pdf(file: UploadFile = File(...), pid: str = Depends(current_profile_id)):
    """Extract text from an uploaded PDF *in memory* (never written to disk) and parse it heuristically.

    Nothing is stored here: the client reviews the result and saves approved fields via PUT /profile.
    """
    name = (file.filename or "").lower()
    if not name.endswith(".pdf") or (file.content_type and "pdf" not in file.content_type.lower()):
        raise HTTPException(415, "Only PDF files are accepted")
    data = await file.read(rp.MAX_PDF_BYTES + 1)
    await file.close()
    try:
        text = rp.extract_pdf_text(data)
    except rp.ResumeError as e:
        raise HTTPException(422, str(e))
    finally:
        del data
    return _parse_response(text, pid)


@router.post("/parse-text")
def parse_text(body: ParseTextIn, pid: str = Depends(current_profile_id)):
    return _parse_response(body.text, pid)


def _parse_response(text: str, pid: str) -> dict[str, Any]:
    parsed = rp.parse_resume_text(text)
    with get_db() as db:
        emit_event(db, pid, "resume-" + uuid.uuid4().hex[:6], "Resume Parser", "done", "heuristic_parser",
                   f"Parsed {len(text)} chars: {len(parsed['projects'])} project(s), {len(parsed['languages'])} language(s), {len(parsed['technologies'])} technologies (deterministic)",
                   5, "parsed")
    return {"parsed": parsed, "text": text, "chars": len(text), "stored": False,
            "note": "Heuristic extraction (no AI). The file was processed in memory and discarded. Nothing is saved until you approve it."}


# ------------------------------------------------------- saved structured ---
def _saved(db, pid: str) -> dict[str, Any]:
    r = one(db, "SELECT data, updated_at FROM resume_profiles WHERE profile_id=?", (pid,))
    data = jl(r["data"], {}) if r else {}
    return {"languages": data.get("languages", []), "technologies": data.get("technologies", []),
            "experience": data.get("experience", []), "education": data.get("education", []),
            "updated_at": r["updated_at"] if r else None}


def _projects(db, pid: str) -> list[dict[str, Any]]:
    out = []
    for r in rows(db, "SELECT * FROM resume_projects WHERE profile_id=? ORDER BY created_at", (pid,)):
        out.append({"id": r["id"], **jl(r["data"], {})})
    return out


@router.get("/profile")
def get_profile(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return {**_saved(db, pid), "projects": _projects(db, pid)}


@router.put("/profile")
def put_profile(body: ResumeProfileIn, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        db.execute("""INSERT INTO resume_profiles(profile_id,data,updated_at) VALUES(?,?,datetime('now'))
                      ON CONFLICT(profile_id) DO UPDATE SET data=excluded.data, updated_at=datetime('now')""",
                   (pid, body.model_dump_json()))
        log_activity(db, pid, "resume", "Saved resume profile", {"languages": len(body.languages), "experience": len(body.experience)}, minutes=5)
        return {**_saved(db, pid), "projects": _projects(db, pid)}


@router.delete("/profile")
def delete_profile(pid: str = Depends(current_profile_id)):
    """Delete all saved resume data for this profile (privacy control)."""
    with get_db() as db:
        db.execute("DELETE FROM resume_profiles WHERE profile_id=?", (pid,))
        db.execute("DELETE FROM resume_projects WHERE profile_id=?", (pid,))
    return {"deleted": True}


@router.get("/projects")
def list_projects(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return _projects(db, pid)


@router.post("/projects")
def add_project(body: ProjectIn, pid: str = Depends(current_profile_id)):
    prid = "pr_" + uuid.uuid4().hex[:8]
    with get_db() as db:
        if len(_projects(db, pid)) >= 15:
            raise HTTPException(409, "Project limit (15) reached")
        db.execute("INSERT INTO resume_projects(id,profile_id,data) VALUES(?,?,?)", (prid, pid, body.model_dump_json()))
        log_activity(db, pid, "resume", f"Added project: {body.name}", {"project": prid}, minutes=5)
    return {"id": prid, **body.model_dump()}


@router.put("/projects/{project_id}")
def update_project(project_id: str, body: ProjectIn, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        cur = db.execute("UPDATE resume_projects SET data=?, updated_at=datetime('now') WHERE id=? AND profile_id=?",
                         (body.model_dump_json(), project_id, pid))
    if not cur.rowcount:
        raise HTTPException(404, "Project not found")
    return {"id": project_id, **body.model_dump()}


@router.delete("/projects/{project_id}")
def delete_project(project_id: str, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        cur = db.execute("DELETE FROM resume_projects WHERE id=? AND profile_id=?", (project_id, pid))
    if not cur.rowcount:
        raise HTTPException(404, "Project not found")
    return {"deleted": project_id}


# ------------------------------------------------------------- AI refine ---
class RefineProject(BaseModel):
    name: str = Field(max_length=90)
    description: str = Field("", max_length=600)
    technologies: list[str] = Field(default_factory=list, max_length=15)


class RefineOut(BaseModel):
    languages: list[str] = Field(default_factory=list, max_length=30)
    technologies: list[str] = Field(default_factory=list, max_length=40)
    projects: list[RefineProject] = Field(default_factory=list, max_length=10)


class RefineIn(BaseModel):
    consent: bool = False
    text: str = Field(min_length=30, max_length=20000)  # exactly the text shown in the consent dialog


@router.get("/refine/status")
def refine_status():
    s = llm.status()
    return {"available": llm.is_live(), "provider": s.get("provider"), "mode": s.get("mode"),
            "explain": "AI refinement sends the resume text you see in the consent dialog to your configured AI provider. "
                       "It is disabled in offline mode."}


@router.post("/refine")
def refine(body: RefineIn, pid: str = Depends(current_profile_id)):
    if not body.consent:
        raise HTTPException(403, "Explicit consent is required before any resume text is sent to an AI provider.")
    if not llm.is_live():
        raise HTTPException(409, "Offline mode: no AI provider configured. The heuristic parse above is the offline result.")
    system = ("Extract structured facts from the resume text. Only include skills, technologies and projects that are explicitly "
              "present in the text; never invent or embellish. Return JSON with keys languages, technologies, "
              "projects (name, description, technologies).")
    out = llm.complete_json(RefineOut, system, body.text)
    with get_db() as db:
        emit_event(db, pid, "resume-" + uuid.uuid4().hex[:6], "Resume Parser", "done" if out else "error", "llm.complete_json",
                   f"AI refinement {'returned suggestions' if out else 'failed'} ({len(body.text)} chars sent after consent)", 0, "live" if out else "failed")
    if out is None:
        raise HTTPException(502, "AI refinement failed: " + str(llm.status().get("last_error") or "unknown error"))
    return {"suggestions": out.model_dump(), "provider": llm.provider(), "note": "AI suggestions: review before saving."}


# ------------------------------------------------------------ questions ---
@router.get("/questions")
def questions(project_id: str | None = Query(default=None, max_length=40), type: str | None = Query(default=None, pattern="^(project|resume)$"),
              limit: int = Query(default=40, ge=1, le=100), pid: str = Depends(current_profile_id)):
    """Grounded interview questions for the resume-based / project-based mock interview types.

    Consumed by the mock interview engine. Each item: id, type, question, category, skill_ids, difficulty, intent, project.
    Offline: templates filled from the fields the user entered. Questions never assert an achievement the user did not state.
    """
    with get_db() as db:
        saved = _saved(db, pid)
        projects = _projects(db, pid)
    if project_id:
        projects = [p for p in projects if p["id"] == project_id]
        if not projects:
            raise HTTPException(404, "Project not found")
    qs = rp.build_question_set(saved, projects)
    if type:
        qs = [q for q in qs if q["type"] == type]
    return {"source": "offline-template", "count": len(qs[:limit]), "questions": qs[:limit],
            "has_data": bool(projects or saved["languages"] or saved["experience"])}
