from __future__ import annotations
import os
from fastapi import APIRouter, Depends
from ..core import llm
from ..core.db import get_db, rows, one, current_profile_id, DB_PATH
from ..core.demo import seed_demo, DEMO_ID

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/status")
def status():
    s = llm.status()
    keys = {k: bool(os.environ.get(k)) for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")}
    keys["OLLAMA_MODEL"] = bool(os.environ.get("OLLAMA_MODEL"))
    with get_db() as db:
        counts = {t: one(db, f"SELECT COUNT(*) n FROM {t}")["n"] for t in ("profiles", "evidence", "interview_sessions", "agent_events", "activity_log")}
    from ..interview.bank import load_bank
    return {**s, "keys_configured": keys, "database": DB_PATH.name, "counts": counts, "question_bank": len(load_bank()),
            "privacy": ["All data is stored locally in SQLite on this machine.", "API keys are read from backend environment variables only and are never sent to the browser.",
                        "In live mode your answer text is sent to the configured provider; in offline mode nothing leaves this machine.",
                        "Profiles are a local selector, not authentication."],
            "offline_note": "Offline demo mode uses deterministic rubric/keyword scoring and curated content. It is labelled as such in every result."}


@router.post("/reset-demo")
def reset_demo():
    with get_db() as db:
        seed_demo(db, force=True)
    return {"ok": True, "profile_id": DEMO_ID}


@router.post("/reset-my-data")
def reset_mine(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        if pid == DEMO_ID:
            seed_demo(db, force=True)
            return {"ok": True, "note": "demo data regenerated"}
        for t in ("mastery", "evidence", "activity_log", "agent_events", "interview_answers", "interview_sessions", "plan_items", "srs_items"):
            db.execute(f"DELETE FROM {t} WHERE profile_id=?", (pid,))
    return {"ok": True}
