from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from typing import Any, Iterable

from . import config

_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS subjects(id TEXT PRIMARY KEY, name TEXT NOT NULL, code TEXT, builtin INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS topics(
  subject_id TEXT NOT NULL, id TEXT NOT NULL, name TEXT NOT NULL, layer TEXT, prereqs TEXT DEFAULT '[]',
  body TEXT DEFAULT '{}', position INTEGER DEFAULT 0, PRIMARY KEY(subject_id, id));
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, filename TEXT NOT NULL, stored_name TEXT, ext TEXT, size INTEGER,
  pages INTEGER, chunk_count INTEGER, sha256 TEXT, status TEXT, indexer TEXT, created REAL);
CREATE TABLE IF NOT EXISTS chunks(
  id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, doc_id TEXT NOT NULL, doc_name TEXT, page INTEGER, idx INTEGER,
  heading TEXT, topic_id TEXT, text TEXT NOT NULL, source TEXT DEFAULT 'user');
CREATE INDEX IF NOT EXISTS ix_chunks_subject ON chunks(subject_id);
CREATE INDEX IF NOT EXISTS ix_chunks_doc ON chunks(doc_id);
CREATE TABLE IF NOT EXISTS profiles(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, demo INTEGER DEFAULT 0, exam_date TEXT, daily_minutes INTEGER DEFAULT 60,
  created REAL);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, subject_id TEXT NOT NULL, topic_id TEXT NOT NULL,
  qid TEXT, kind TEXT, score REAL NOT NULL, difficulty TEXT, error_tag TEXT, ts REAL NOT NULL, session TEXT, synthetic INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_attempts_p ON attempts(profile_id, subject_id);
CREATE TABLE IF NOT EXISTS confidence(
  profile_id TEXT, subject_id TEXT, topic_id TEXT, level REAL, ts REAL, PRIMARY KEY(profile_id, subject_id, topic_id));
CREATE TABLE IF NOT EXISTS study_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT, subject_id TEXT, topic_id TEXT, minutes REAL, kind TEXT, ts REAL, synthetic INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS quizzes(
  id TEXT PRIMARY KEY, profile_id TEXT, subject_id TEXT, kind TEXT, questions TEXT, created REAL, timed_seconds INTEGER,
  completed REAL, score REAL, result TEXT);
CREATE TABLE IF NOT EXISTS flashcards(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT, subject_id TEXT, topic_id TEXT, front TEXT, back TEXT,
  ease REAL DEFAULT 2.5, interval REAL DEFAULT 0, reps INTEGER DEFAULT 0, due REAL, UNIQUE(profile_id, subject_id, front));
CREATE TABLE IF NOT EXISTS plan_sessions(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT, subject_id TEXT, day TEXT, topic_id TEXT, minutes INTEGER,
  kind TEXT, status TEXT DEFAULT 'planned', reason TEXT, created REAL, synthetic INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS qa_history(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT, subject_id TEXT, question TEXT, answer TEXT, mode TEXT,
  citations TEXT, provider TEXT, grounded INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS revision_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT, subject_id TEXT, topic_id TEXT, kind TEXT, ts REAL, synthetic INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS generated_questions(
  id TEXT PRIMARY KEY, subject_id TEXT, topic_id TEXT, payload TEXT, source TEXT, created REAL);
CREATE TABLE IF NOT EXISTS agent_runs(
  id TEXT PRIMARY KEY, profile_id TEXT, subject_id TEXT, kind TEXT, events TEXT, ts REAL);
"""

_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False, isolation_level=None)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA foreign_keys=ON")
    return _conn


def reset_connection() -> None:
    global _conn
    if _conn is not None:
        _conn.close()
    _conn = None


def init() -> None:
    with _lock:
        conn().executescript(SCHEMA)


@contextmanager
def tx():
    with _lock:
        c = conn()
        c.execute("BEGIN")
        try:
            yield c
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise


def q(sql: str, params: Iterable[Any] = ()) -> list[dict]:
    with _lock:
        return [dict(r) for r in conn().execute(sql, tuple(params)).fetchall()]


def q1(sql: str, params: Iterable[Any] = ()) -> dict | None:
    rows = q(sql, params)
    return rows[0] if rows else None


def x(sql: str, params: Iterable[Any] = ()) -> int:
    with _lock:
        return conn().execute(sql, tuple(params)).lastrowid or 0


def now() -> float:
    return time.time()


def j(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False)


def unj(s: str | None, default: Any = None) -> Any:
    try:
        return json.loads(s) if s else default
    except (TypeError, ValueError):
        return default
