"""SQLite access. Extra modules add tables via core/schema_<module>.sql (idempotent)."""
from __future__ import annotations
import os, sqlite3, json
from contextlib import contextmanager
from pathlib import Path
from fastapi import Header, HTTPException

BASE = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.environ.get("IC_DB_PATH", BASE / "data" / "forge.db"))
CORE_DIR = Path(__file__).resolve().parent


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB_PATH), timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA journal_mode=WAL")
    return c


@contextmanager
def get_db():
    c = _connect()
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init_db() -> None:
    with get_db() as db:
        for f in sorted(CORE_DIR.glob("schema_*.sql")):
            db.executescript(f.read_text(encoding="utf-8"))


def rows(db, sql: str, params=()) -> list[dict]:
    return [dict(r) for r in db.execute(sql, params).fetchall()]


def one(db, sql: str, params=()):
    r = db.execute(sql, params).fetchone()
    return dict(r) if r else None


def jl(s, default=None):
    try:
        return json.loads(s) if s else default
    except Exception:
        return default


def current_profile_id(x_profile_id: str | None = Header(default=None)) -> str:
    if not x_profile_id:
        raise HTTPException(400, "Missing X-Profile-Id header (select a profile first)")
    with get_db() as db:
        if not one(db, "SELECT id FROM profiles WHERE id=?", (x_profile_id,)):
            raise HTTPException(404, "Unknown profile")
    return x_profile_id
