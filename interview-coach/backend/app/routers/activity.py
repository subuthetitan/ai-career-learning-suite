from __future__ import annotations
from fastapi import APIRouter, Depends, Query
from ..core.db import get_db, rows, current_profile_id
from ..core.activity import log_activity

router = APIRouter(prefix="/api/activity", tags=["activity"])


@router.get("/events")
def events(run_id: str | None = None, limit: int = Query(200, le=1000), after_id: int = 0, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        if run_id:
            return rows(db, "SELECT * FROM agent_events WHERE profile_id=? AND run_id=? AND id>? ORDER BY id LIMIT ?", (pid, run_id, after_id, limit))
        return rows(db, "SELECT * FROM agent_events WHERE profile_id=? AND id>? ORDER BY id DESC LIMIT ?", (pid, after_id, limit))


@router.get("/runs")
def runs(pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return rows(db, """SELECT run_id, MIN(created_at) started, MAX(created_at) ended, COUNT(*) events, SUM(duration_ms) total_ms,
                           SUM(status='error') errors, MIN(agent) first_agent, MAX(is_demo) is_demo FROM agent_events WHERE profile_id=? AND run_id IS NOT NULL
                           GROUP BY run_id ORDER BY MAX(id) DESC LIMIT 40""", (pid,))


@router.get("/log")
def log(limit: int = 100, pid: str = Depends(current_profile_id)):
    with get_db() as db:
        return rows(db, "SELECT * FROM activity_log WHERE profile_id=? ORDER BY id DESC LIMIT ?", (pid, limit))
