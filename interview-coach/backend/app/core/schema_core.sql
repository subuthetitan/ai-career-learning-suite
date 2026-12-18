CREATE TABLE IF NOT EXISTS profiles (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, education TEXT, year TEXT, college TEXT,
  languages TEXT DEFAULT '[]', existing_skills TEXT DEFAULT '[]',
  target_role TEXT DEFAULT 'software-engineer', experience TEXT DEFAULT 'student',
  interview_date TEXT, minutes_per_day INTEGER DEFAULT 60, confidence INTEGER DEFAULT 3,
  preferred_type TEXT DEFAULT 'technical', is_demo INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS mastery (
  profile_id TEXT NOT NULL, skill_id TEXT NOT NULL,
  score REAL DEFAULT 0, confidence REAL DEFAULT 0, attempts INTEGER DEFAULT 0, correct REAL DEFAULT 0,
  recent_rate REAL DEFAULT 0, last_practiced TEXT, max_difficulty INTEGER DEFAULT 0,
  error_tags TEXT DEFAULT '{}', evidence_weight REAL DEFAULT 0, is_demo INTEGER DEFAULT 0,
  PRIMARY KEY (profile_id, skill_id));
CREATE TABLE IF NOT EXISTS evidence (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, skill_id TEXT NOT NULL,
  outcome REAL, difficulty INTEGER, source TEXT, error_tag TEXT, meta TEXT DEFAULT '{}',
  created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_evidence_p ON evidence(profile_id, created_at);
CREATE TABLE IF NOT EXISTS activity_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, kind TEXT, title TEXT,
  payload TEXT DEFAULT '{}', minutes REAL DEFAULT 0, created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_activity_p ON activity_log(profile_id, created_at);
CREATE TABLE IF NOT EXISTS agent_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, run_id TEXT, agent TEXT, status TEXT,
  tool TEXT, summary TEXT, duration_ms INTEGER DEFAULT 0, outcome TEXT,
  created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_events_p ON agent_events(profile_id, id);
CREATE TABLE IF NOT EXISTS interview_sessions (
  id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, type TEXT, difficulty TEXT, state TEXT DEFAULT '{}',
  status TEXT DEFAULT 'active', score REAL, report TEXT, duration_min INTEGER DEFAULT 20,
  created_at TEXT DEFAULT (datetime('now')), finished_at TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS interview_answers (
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, profile_id TEXT, question_id TEXT, question TEXT,
  answer TEXT, is_followup INTEGER DEFAULT 0, evaluation TEXT DEFAULT '{}', score REAL,
  created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS plan_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL, day TEXT, title TEXT, kind TEXT, ref TEXT,
  skill_ids TEXT DEFAULT '[]', minutes INTEGER DEFAULT 20, why TEXT, done INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now')), is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS srs_items (
  profile_id TEXT NOT NULL, skill_id TEXT NOT NULL, topic TEXT NOT NULL, ease REAL DEFAULT 2.5,
  interval_days REAL DEFAULT 0, due TEXT, reps INTEGER DEFAULT 0, lapses INTEGER DEFAULT 0,
  PRIMARY KEY (profile_id, skill_id, topic));
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
