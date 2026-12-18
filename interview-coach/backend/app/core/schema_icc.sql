-- Tables owned by the System Design / Resume / Library modules (idempotent).
CREATE TABLE IF NOT EXISTS design_designs (
  id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, scenario_id TEXT, name TEXT NOT NULL,
  graph TEXT NOT NULL DEFAULT '{}', rationale TEXT DEFAULT '', last_eval TEXT,
  created_at TEXT DEFAULT (datetime('now')), updated_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_design_p ON design_designs(profile_id, updated_at);
CREATE TABLE IF NOT EXISTS library_progress (
  profile_id TEXT NOT NULL, topic_key TEXT NOT NULL, studied INTEGER DEFAULT 0,
  selfcheck TEXT DEFAULT '{}', updated_at TEXT DEFAULT (datetime('now')),
  PRIMARY KEY (profile_id, topic_key));
CREATE TABLE IF NOT EXISTS resume_profiles (
  profile_id TEXT PRIMARY KEY, data TEXT NOT NULL DEFAULT '{}', updated_at TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS resume_projects (
  id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, data TEXT NOT NULL DEFAULT '{}',
  created_at TEXT DEFAULT (datetime('now')), updated_at TEXT DEFAULT (datetime('now')));
CREATE INDEX IF NOT EXISTS ix_resproj_p ON resume_projects(profile_id);
