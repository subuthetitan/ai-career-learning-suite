-- Coding Arena + Algorithm Studio tables (idempotent). Owned by IC-B.
CREATE TABLE IF NOT EXISTS coding_attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, problem_id TEXT NOT NULL, language TEXT NOT NULL,
  kind TEXT NOT NULL,                       -- 'run' (public tests) | 'submit' (public + hidden)
  status TEXT NOT NULL, passed INTEGER DEFAULT 0, total INTEGER DEFAULT 0, runtime_ms REAL DEFAULT 0,
  code TEXT, hints_used INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_coding_att ON coding_attempts(profile_id, problem_id, created_at);
CREATE TABLE IF NOT EXISTS coding_hints (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, problem_id TEXT NOT NULL, level INTEGER NOT NULL,
  source TEXT DEFAULT 'curated', created_at TEXT DEFAULT (datetime('now')));
CREATE INDEX IF NOT EXISTS ix_coding_hint ON coding_hints(profile_id, problem_id);
CREATE TABLE IF NOT EXISTS algo_studied (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, algo_id TEXT NOT NULL, steps_viewed INTEGER DEFAULT 0,
  completed INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
CREATE INDEX IF NOT EXISTS ix_algo_p ON algo_studied(profile_id, algo_id);
