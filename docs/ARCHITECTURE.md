# Architecture

This document describes what the code does today. Deeper per-app notes live in
[`interview-coach/documentation/`](../interview-coach/documentation) and
[`learning-assistant/documentation/`](../learning-assistant/documentation).

Both apps follow the same shape: a React single-page app talks to a FastAPI backend over `/api`;
the backend keeps state in SQLite, runs a LangGraph workflow for the agentic parts, and only calls an
external LLM when a provider is configured (live mode). Without a key everything runs in a labelled
**offline demo mode**.

| | FORGE Interview Coach | SYNAPSE Learning Assistant |
|---|---|---|
| Ports (UI / API) | 3101 / 8101 | 3102 / 8102 |
| Frontend | React 18, TypeScript, Vite, Tailwind, react-three-fiber (3D), React Flow, Monaco, Recharts | React 18, TypeScript, Vite, Tailwind, react-three-fiber (3D), React Flow, Recharts |
| Backend | FastAPI, LangGraph, SQLite, pypdf | FastAPI, LangGraph, SQLite, ChromaDB, sentence-transformers, pypdf, python-docx |
| State | `backend/data/forge.db` (created on first start) | `data/synapse.db`, `data/chroma/`, `data/uploads/` (created on first start) |
| Models | none required; optional Gemini / OpenAI / Anthropic / Ollama | `all-MiniLM-L6-v2` embeddings (local, 90 MB); optional Gemini / OpenAI / Anthropic / Ollama |

## 1. FORGE Interview Coach

### Components

```mermaid
flowchart LR
  UI[React + Vite :3101] -->|/api, X-Profile-Id| API[FastAPI :8101]
  API --> R[routers auto-discovered from app/routers]
  R --> INT[interview LangGraph]
  R --> COD[coding judge + sandbox subprocess]
  R --> DES[design evaluator]
  R --> RES[resume parser]
  INT & COD & DES & RES --> CORE[core: mastery, recommend, activity, llm]
  CORE --> DB[(SQLite)]
  CORE -. optional .-> LLM[(Gemini / OpenAI / Anthropic / Ollama)]
```

* `backend/app/main.py` mounts every module in `app/routers/` that exposes a `router`; mount failures are recorded rather than crashing the app. It also serves the built UI.
* `core/mastery.py` and `core/recommend.py` hold the mastery and recommendation formulas (see `documentation/MASTERY_AND_READINESS.md`). Every activity writes an `evidence` row; mastery, confidence, recommendations and readiness are recomputed from evidence.
* `core/llm.py` picks a provider from environment variables and reports the mode (`live` or `offline`); `/api/health` exposes it.

### Interview agent

A real `langgraph.StateGraph` over a typed state, persisted as JSON in `interview_sessions.state` after every call (this is how the graph "waits" for the candidate's answer).

```mermaid
flowchart TD
  S((start)) --> load_profile --> assess_skills --> plan_interview --> ask_question --> W((wait for answer))
  A((answer)) --> evaluate_answer --> update_mastery --> decide_next
  decide_next -->|follow-up or next| ask_question
  decide_next -->|finish| reflection
  reflection -->|more evidence needed| plan_interview
  reflection -->|enough| report_generator --> update_recommendations --> E((END))
```

Bounds: `recursion_limit=40`, at most 2 follow-ups per question, at most 10 questions, at least 3 primary questions, and a wall-clock limit. Every node writes an `agent_events` row (agent, status, tool, summary, duration, outcome); the Agent Activity page reads only those rows.

Deterministic versus LLM: question selection, mastery, recommendations, planning, code test results and design checks are deterministic. Offline answer evaluation is rubric based (concept-group coverage plus lexical heuristics). In live mode an LLM judgement is blended 50/50 with the rubric and validated with Pydantic; on failure the rubric score is used and the error is shown in Settings.

### Coding Arena

44 original problems under `backend/app/coding/bank/`, each with public and hidden tests. Submissions run through `coding/sandbox.py`: a separate subprocess inside a Windows Job Object (memory cap, one active process, kill on close) with a Python audit hook that denies sockets, subprocess, file writes and similar. Python and JavaScript only; Java and C++ are shown as disabled. This is demo-grade isolation, not a security boundary (`documentation/CODE_EXECUTION_SECURITY.md`). Test results always come from executing code, never from an LLM.

### System Design Studio

The React Flow canvas serialises a component graph. `design/evaluator.py` scores it deterministically on 10 dimensions against 8 scenarios (QPS arithmetic, single points of failure, missing cache or queue, and so on). An LLM may add reasoning feedback in live mode only.

### Other modules

Algorithm Studio (step lists computed from real algorithm state), Knowledge Library (51 topics under `content/library`), Resume and Projects (PDF text extracted in memory and discarded), Roadmap (daily plan within a minute budget plus an SM-2 style revision queue), Analytics (CSV and PDF export).

### Database

Created and seeded on first start by `core/db.py` (`schema_core.sql`, `schema_icc.sql`, `schema_coding.sql`) and `core/demo.py`. Main tables: `profiles`, `evidence`, `mastery`, `interview_sessions`, `interview_answers`, `agent_events`, `coding_attempts`, `coding_hints`, `design_designs`, `resume_profiles`, `resume_projects`, `plan_items`, `srs_items`, `library_progress`, `algo_studied`, `activity_log`, `kv`. The demo profile's 8-week history is synthetic (`is_demo=1`, labelled in the UI).

## 2. SYNAPSE Learning Assistant

### Components

```mermaid
flowchart LR
  UI[React UI :3102] -- /api proxy --> API[FastAPI :8102]
  API --> G[LangGraph workflow]
  G --> R[Retriever: ChromaDB + BM25]
  G --> S[Solvers: deterministic maths]
  G --> DB[(SQLite)]
  G -. live mode only .-> LLM[LLM provider]
  R --> DB
  Docs[Uploads PDF/TXT/MD/DOCX] --> ING[Ingest + chunk] --> R
```

### Agent graph

One compiled `StateGraph` (`backend/app/agents.py`) serves ask, tutor, Socratic, quiz-submit and check-question endpoints.

```mermaid
flowchart TD
  START --> P[Learner Profile Agent]
  P -->|question| RT[Retrieval Agent]
  P -->|topic + mode| T[Tutor Agent]
  P -->|answers submitted| A[Assessment Agent]
  RT -->|relevant| T
  RT -->|nothing relevant| N[No-material handler] --> END
  T --> A
  A -->|check question prepared| END
  A -->|graded| M[Mastery Update Agent]
  M -->|understood| C[Curriculum Planning Agent]
  M -->|not understood, max 2 rounds| RM[Remediation] --> C
  C --> V[Revision Agent] --> END
```

Bounded loops: remediation at most 2 rounds, Socratic dialogue at most 4 turns, `recursion_limit=25`, LLM calls 30 s timeout with 2 retries. Each node is wrapped to time itself and emit `{agent, status, tool, summary, duration_ms}`; events are returned by the API and stored in `agent_runs`. The topology is fixed; it is not an autonomous planner that chooses its own tools.

### Retrieval (RAG)

* Chunks of about 800 characters with about 120 overlap, split on blank lines, tracking headings and page numbers.
* Embeddings `all-MiniLM-L6-v2` (384-d, normalised) in a persistent ChromaDB collection (cosine). Chunk ids are deterministic so re-indexing never duplicates; deleting a document deletes its vectors.
* Score = `0.65 * semantic + 0.35 * normalised BM25`. A result set counts as relevant if some hit has semantic score >= 0.38 or at least 60 % query-term coverage; otherwise the answer is a refusal. If the model cannot load, BM25 alone is used and the UI says so.
* Offline answers are extractive: sentences from the retrieved chunks with real citations (document, page, snippet, score).

### Solvers

`solvers.py` computes subnetting/CIDR/VLSM, CRC, Internet checksum, parity, delays, sliding window, TCP congestion (Tahoe/Reno), Dijkstra, Bellman-Ford and TCP handshake numbers in plain Python. Tests compare them to Python's `ipaddress`, an independent CRC and `networkx`. A language model is never used for arithmetic.

### Adaptation

* Mastery per topic: `(0.30 + sum(w*score) [+0.5*confidence]) / (1 + sum(w) [+0.5])` with `w = difficulty_weight * 0.5^(age_days/21)` (difficulty weights 0.8 / 1.0 / 1.3). A transparent heuristic, not a validated psychometric model.
* Prerequisite gaps walk the prerequisite closure and redirect the recommendation to the deepest weak prerequisite.
* Adaptive quizzes sample questions by `(1 - mastery) + 0.15`.
* Study plan: topological order, minutes proportional to need, last ~20 % of days for revision.

### Database

SQLite created on first start (`backend/app/db.py`): `subjects`, `topics`, `documents`, `chunks`, `profiles`, `attempts`, `confidence`, `quizzes`, `generated_questions`, `plan_sessions`, `flashcards`, `revision_log`, `study_log`, `qa_history`, `agent_runs`. The demo learner is synthetic (`synthetic=1`). Built-in Computer Networks content (28 topics, 164 questions) lives in `backend/app/content/` and is written to the database on startup.

## 3. Error handling and safety

* Uploads (SYNAPSE): extension and size limits, PDF signature check, sanitised names, generated storage names, duplicate detection by SHA-256.
* Parameterised SQL throughout; CORS restricted to localhost origins.
* API keys are read from the backend environment only, never returned to the browser, logged or stored.
* LLM JSON is schema-validated; invented citation numbers are dropped; any failure falls back to the deterministic path and is surfaced.
* Browser features (WebGL, speech) are feature-detected; 3D views fall back to 2D.

## 4. Design decisions

* **Rules first, LLM second.** Anything that must be correct or explainable (mastery, recommendations, code results, subnet arithmetic, design checks) is deterministic and unit tested. The LLM adds prose and judgement and is optional.
* **Honest modes.** Each result is labelled Live AI, Offline demo, or needs-credentials; offline output is never presented as a model answer.
* **Two independent apps.** Each has its own venv, database, ports and launcher so either can be run, graded or removed alone.
