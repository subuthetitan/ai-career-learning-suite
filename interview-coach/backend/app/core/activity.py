from __future__ import annotations
import json
from datetime import datetime, timezone


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def log_activity(db, profile_id, kind, title, payload=None, minutes=0.0, is_demo=0, created_at=None):
    db.execute("INSERT INTO activity_log(profile_id,kind,title,payload,minutes,created_at,is_demo) VALUES(?,?,?,?,?,?,?)",
               (profile_id, kind, title, json.dumps(payload or {}), minutes, created_at or now_iso(), is_demo))


def emit_event(db, profile_id, run_id, agent, status, tool, summary, duration_ms=0, outcome="", is_demo=0, created_at=None):
    """Record a REAL event from a graph node / module. status: started|running|done|error|skipped."""
    cur = db.execute("INSERT INTO agent_events(profile_id,run_id,agent,status,tool,summary,duration_ms,outcome,created_at,is_demo) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (profile_id, run_id, agent, status, tool, summary, int(duration_ms), outcome, created_at or now_iso(), is_demo))
    return cur.lastrowid
