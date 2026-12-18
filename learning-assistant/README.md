# SYNAPSE - Adaptive AI Learning Assistant (Computer Networks, BCS502)

A local, installable study workspace that turns your own study material into grounded answers, adaptive quizzes, a personal mastery model and a self-updating study plan. It ships with original notes and a 164-question bank for **Computer Networks (BCS502)** and lets you add any other subject by uploading material.

Part of the [AI Career and Learning Suite](../README.md); this folder is also fully runnable on its own (or use `SETUP.bat` and `RUN_LEARNING_ASSISTANT.bat` from the repository root).

> Course project: Agentic AI, CMR Institute of Technology, Bengaluru (Section 5B, AY 2026-2027). Student details are in the app under *About*.

![SYNAPSE learning interface](../docs/screenshots/la-01-learning-interface.png)

## Screenshots

Captured from the real running application in offline demo mode.

| | |
|---|---|
| ![Knowledge map](../docs/screenshots/la-02-knowledge-map.png) | ![Document-grounded tutoring](../docs/screenshots/la-03-document-grounded-tutoring.png) |
| Knowledge map | Document-grounded tutoring |

![Quiz results](../docs/screenshots/la-04-quiz-assessment.png)

## Problem statement

Students revise from scattered notes, cannot tell which topics are actually weak, and do not know what to study next. A generic chatbot answers confidently but without sources, is unreliable at arithmetic (subnetting, CRC), and does not remember what you got wrong. SYNAPSE addresses this with:

1. answers that cite the exact document, page and passage they came from, and refuse when the material does not contain the answer;
2. numerical problems solved by tested Python code, never by a language model;
3. a transparent mastery model, prerequisite-gap detection and a study plan that rebuilds itself after each session;
4. an agentic workflow (LangGraph) whose real events you can inspect.

## Features

**Visual design (UI rework):** warm paper light theme and a "midnight library" dark theme (Fraunces / Figtree / JetBrains Mono, self-hosted). 3D views (react-three-fiber, lazy-loaded, 2D fallback when WebGL is unavailable, static under reduced motion): the layered knowledge galaxy (Today hero and Concept map, with a 2D map toggle), a 3D packet view of the protocol diagrams (driven by the same step list as the sequence view), and 3D subnet bit blocks. Flashcards use a CSS 3D flip.

| Area | What works |
|---|---|
| Subjects | Computer Networks (BCS502) built in: 28 topics with original notes (explanation, worked example, common mistakes, quick revision, exam points). Extra subjects through uploads, with automatic topic derivation (headings, or similarity clustering) and manual topic editing. |
| Ingestion | PDF, TXT, MD, DOCX; 10 MB limit; type and signature checks; page-aware extraction; overlapping chunks with doc/page/heading metadata; duplicate detection by SHA-256; re-index and delete (removes vectors too). |
| Retrieval | `all-MiniLM-L6-v2` embeddings in persistent ChromaDB fused with BM25 keyword scoring. If the model cannot load, BM25 alone is used and the UI says so. |
| Grounded Q&A | Real citations (document, page, snippet, score). Not found means a clear refusal. General-knowledge answers only in live mode and always labelled "Not from your material". |
| Tutor modes | Explain from the beginning, analogy, diagram, exam-oriented, Socratic dialogue (evaluates your reply, adapts, bounded to 4 turns), quick revision, compare two concepts, numerical solver. |
| Solvers | Subnetting/CIDR/VLSM, CRC (compute and verify), Internet checksum, parity, delays, window utilisation, sliding-window simulation, congestion control (Tahoe/Reno), Dijkstra, Bellman-Ford, TCP handshake numbers. Verified against `ipaddress`, an independent CRC, and `networkx`. |
| Diagrams | 10 step-through interactive diagrams (handshake and teardown, DNS, FTP active/passive, HTTP, sliding window GBN/SR, CRC, subnet bits, routing, congestion, encapsulation). Algorithmic ones are driven by the solvers. |
| Exam prep | Curated bank (129 MCQ + 35 short/long with rubrics), adaptive quizzes, timed tests, filters (topic, difficulty, marks 2/5/10, type), flashcards with SM-2 spaced repetition, rubric grading. |
| Personalisation | Evidence-weighted, time-decayed mastery per topic, error tags, confidence self-assessment, prerequisite gaps, "what next" with explicit reasons, exam-date roadmap, complete/reschedule sessions, progress charts. |
| Agentic workflow | LangGraph graph: Learner Profile -> Retrieval -> Tutor -> Assessment -> Mastery Update -> Curriculum Planning -> Revision, with conditional edges and bounded loops. Agent Activity panel shows real events with timings. |
| Modes | Visible **LIVE AI** vs **OFFLINE DEMO MODE** indicator. Offline mode is fully functional and every simulated output is labelled. |

## Tech stack

React 18 + TypeScript + Vite + Tailwind CSS, React Flow (concept map), Recharts, Lucide, self-hosted Source Serif 4 and Inter. FastAPI, Pydantic v2, SQLite (stdlib), LangGraph, ChromaDB, sentence-transformers, pypdf, python-docx, reportlab (sample PDF only). Providers (live mode) are called over plain HTTPS with `httpx`: Gemini, OpenAI, Anthropic, Ollama.

## Architecture

```mermaid
flowchart LR
  UI[React UI :3102] -- /api proxy --> API[FastAPI :8102]
  API --> G[LangGraph workflow]
  G --> R[Retriever: ChromaDB + BM25]
  G --> S[Solvers: deterministic]
  G --> DB[(SQLite)]
  G -. live mode only .-> LLM[LLM provider]
  R --> DB
  Docs[Uploads PDF/TXT/MD/DOCX] --> ING[Ingest + chunk] --> R
```

### Agent graph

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
  M -->|not understood, max 2 rounds| RM[Remediation: re-explain + prerequisite check] --> C
  C --> V[Revision Agent] --> END
```

See `documentation/ARCHITECTURE_AND_AGENTS.md` for what each node does, what is deterministic and what is LLM-driven.

## Folder structure

```
learning-assistant/
  run.bat  stop.bat  .env.example  .gitignore
  backend/app/        main.py agents.py providers.py solvers.py db.py config.py
                      services/ (retrieval ingest knowledge learner exam planner tutor)
                      content/  (topics_cn.py questions_cn.py)
  frontend/src/       pages/ components/ diagrams/
  sample_materials/   original sample study notes (PDF + MD)
  scripts/            make_sample.py  start.ps1
  tests/              unit/API/agent tests, tests/e2e (Playwright)
  documentation/      ARCHITECTURE_AND_AGENTS.md VIVA_NOTES.md DEMO_SCRIPT.md PROGRESS.md API_CONFIG.md
```

## Setup and run (Windows)

Requirements: Python 3.10+ (tested on 3.13), Node 20+ (tested on 22), internet for the first run. **Warning: the first run downloads about 1 GB of Python packages (PyTorch, ChromaDB, sentence-transformers), needs about 3 GB of free disk space and takes 10-20 minutes; a 90 MB embedding model is downloaded once into `.cache/` (git-ignored).**

```
run.bat                 :: first run: creates .venv, installs everything, builds the UI, starts, opens the browser
run.bat nobrowser       :: do not open a browser
run.bat nowait          :: start and return immediately
run.bat setup           :: install and build only, do not start
run.bat nopause         :: never pause on success
stop.bat                :: stops only the processes recorded in .run\*.pid
```

URLs: UI **http://localhost:3102** (Vite preview, proxies `/api`), the backend also serves the built UI at **http://localhost:8102**, API health at http://localhost:8102/api/health.

Developers: `cd frontend && npm run dev` (port 5173 with proxy), `.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8102`.

## Environment variables

Copy `.env.example` to `.env` (git-ignored). Any one provider enables live mode: `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or Ollama (`OLLAMA_HOST`, `OLLAMA_MODEL`). Optional: `SYNAPSE_PROVIDER`, `*_MODEL`, `SYNAPSE_MODE=offline`, `SYNAPSE_LLM_TIMEOUT`, `SYNAPSE_MAX_UPLOAD_MB`. Keys live only in the backend process; they are never sent to the browser, logged or stored. Details in `documentation/API_CONFIG.md`.

## Offline demo mode (no API key)

With no key the app runs in OFFLINE DEMO MODE and everything above works except LLM features:

- Q&A is **extractive**: sentences copied from the retrieved chunks, composed with citations, labelled "Offline extractive answer".
- Tutor modes use templates over the real built-in notes, labelled as offline.
- Written answers are graded by **rubric keyword coverage** (labelled as not an AI judgement).
- General-knowledge answers and live question generation are unavailable and say so.

Offline output is never presented as a live response, and the header badge always shows the active mode. Offline mode can also be forced with `SYNAPSE_MODE=offline` (or `POST /api/mode`).

## Example workflows

1. **Mandatory demo flow**: Library -> upload `sample_materials/CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf` -> Ask "How does the TCP three-way handshake work?" -> read the answer and the page-2 citation -> Practice -> generate a Subnetting/Binary quiz -> answer -> see weak topics and what changed -> Study plan -> Progress.
2. **Prerequisite repair**: fail a few subnetting questions; the recommendation points to binary representation or IPv4 addressing first and says why.
3. **Numbers**: Ask & Tutor -> Numerical solver -> `192.168.10.77/26` or CRC `1101011011` / `10011`; open the matching diagram to step through it.
4. **Your own subject**: Library -> create "Operating Systems" -> upload notes -> topics appear -> ask questions, quiz, plan.

## Data sources

All study notes and questions are original text written for this project. The sample PDF is original. Question bank is *illustrative VTU-style format, not official previous-year questions*. The demo learner's history is **synthetic** and flagged as such in the database (`synthetic=1`) and the UI.

## Testing (real results from this repository)

| Suite | Command | Result |
|---|---|---|
| Unit, API, agents, providers (mocked HTTP), retrieval | `.venv\Scripts\python -m pytest tests --ignore=tests/e2e` | **64 passed** |
| Browser E2E (Playwright, Chromium): mandatory flow, diagrams, concept map, 10 routes x 2 viewports overflow check, dark theme, skip link | `.venv\Scripts\python -m pytest tests/e2e` (app running) | **23 passed** |
| TypeScript | `cd frontend && npm run typecheck` | clean |
| Production build | `cd frontend && npm run build` | succeeds |
| Launcher | `run.bat setup`, `run.bat nobrowser nopause`, `stop.bat` | verified; health endpoints answered on 8102 and 3102 |

Highlights: subnet maths checked against Python's `ipaddress` on 200 random inputs; CRC against an independent integer implementation on 200 random inputs plus a textbook case; Dijkstra and Bellman-Ford against `networkx`; every rubric's model answer scores at least 0.75 and "I do not know" scores below 0.5; semantic retrieval tests run with the real embedding model and ChromaDB. Screenshots at 1440x900, 1024x700 and 390x844 were produced into `tests/e2e_output/` and inspected.

**Not tested:** live LLM mode against a real provider. No API key was available during development. The provider code, retry/timeout handling, citation validation and schema validation are unit-tested with a mocked HTTP transport and a fake provider only. No lint tool is configured.

## Known limitations

- Live mode has never touched a real API (see above). Model names in `.env.example` are defaults and may need updating.
- Offline answers are extractive and can be terse; offline grading is keyword coverage, not understanding.
- Scanned PDFs without a text layer are rejected (no OCR). DOCX is read as one page.
- Mastery is a transparent heuristic (prior 0.30, difficulty weights, 21-day half-life), not a psychometrically validated model.
- Study plans are heuristic: weights, session caps and the revision-phase split are fixed constants.
- Windows launchers only. The profile selector is a local convenience, not authentication.
- TCP congestion diagram is a simplified per-RTT model in units of MSS.
- Auto-derived topics for uploaded subjects are only as good as the headings in the material.

## Future work

OCR for scanned notes, per-user authentication, cross-subject analytics, more subjects with authored notes, FSRS scheduling, exporting plans to a calendar, richer live-mode evaluation harness once a key is available.

## Credits

- Built from the project specification. The faculty reference repository `dsumathiphd/agentic-ai-learning-assistant` was **not accessible during development** ("Repository not found"), so it was not inspected; the workflow here is inferred from the task description.
- Libraries: FastAPI, LangGraph, ChromaDB, sentence-transformers (`all-MiniLM-L6-v2`), React, React Flow, Recharts, Tailwind CSS, Playwright.
