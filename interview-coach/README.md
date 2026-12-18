# FORGE - AI Interview Intelligence (Interview Coach)

An adaptive interview-preparation platform that combines a LangGraph mock-interview agent, a coding arena with real sandboxed test execution, a system design studio with deterministic architecture checks, an algorithm visualiser, a knowledge library and resume/project question generation - all tied together by one explainable **mastery model** that drives every recommendation.

Ports: UI **http://127.0.0.1:3101**, API **http://127.0.0.1:8101** (the API also serves the built UI). Runs fully **offline**; add one API key to enable live LLM mode.

![FORGE dashboard](../docs/screenshots/ic-01-dashboard.png)

## Screenshots

Captured from the real running application in offline demo mode.

| | |
|---|---|
| ![Skill constellation](../docs/screenshots/ic-02-skill-visualization.png) | ![Mock interview](../docs/screenshots/ic-03-mock-interview.png) |
| Skill visualization | Mock interview |
| ![Coding arena](../docs/screenshots/ic-04-coding-arena.png) | ![System design studio](../docs/screenshots/ic-05-system-design-studio.png) |
| Coding arena | System Design Studio |

![Personalized recommendations](../docs/screenshots/ic-06-personalized-recommendations.png)

## Problem statement
Candidates practise interviews in disconnected tools, get generic feedback, and cannot tell what to practise next. FORGE records evidence from every activity (interviews, code submissions, designs, quizzes), maintains a per-skill mastery estimate with uncertainty, and recommends the next action with a written reason ("Practice Dynamic Programming next: you succeeded on 0 of 6 attempts ... relevant to your software engineer target ...").

## Features
| Area | What exists |
|---|---|
| Onboarding | local profile selector (not authentication), full profile form, empty profile or synthetic demo student |
| Dashboard | readiness (documented formula, not a hiring prediction), trend, ranked recommendations with WHY, 3D Skill Constellation (react-three-fiber; 2D SVG fallback automatic for reduced motion / low-end / WebGL failure), radar, practice calendar, weakest skills, recent feedback, plan |
| Mock interviews | 9 types (technical, DSA, system design, behavioral, HR, project, resume-based, role-specific, mixed), beginner/intermediate/advanced/adaptive, 10-45 min; one question at a time, follow-ups, difficulty adaptation, 134-question bank with rubrics, nine-dimension (or STAR) evaluation, final report as Markdown / PDF / print, optional dictation + read-aloud (browser APIs, feature-detected) |
| Coding Arena | Monaco editor, 44 original problems, Python + JavaScript executed in an isolated subprocess (Java/C++ shown disabled with reason), public + hidden tests, 4 progressive hints, mastery update on submit |
| Algorithm Studio | step-by-step visualisers computed from real algorithm state: binary search, bubble/merge sort, sliding window, two pointers, stack, BFS, DFS, Dijkstra |
| System Design Studio | React Flow canvas, 16 components, 8 scenarios with QPS maths, deterministic graph evaluation across 10 dimensions, reference overlay, save/load, PNG/JSON export |
| Resume & Projects | optional PDF upload (extracted in memory, file discarded), review/edit, manual projects, grounded questions that feed mock interviews |
| Knowledge Library | 51 original topics across DSA, OS, DBMS, networks, OOP, system design, behavioral; search, progress, self-assessment feeding mastery |
| Roadmap | daily plan within your time budget, reschedule/mark done, phase roadmap to interview date, SM-2 style revision queue |
| Analytics | scores over time, difficulty progression, time practised, mistakes, coverage, period comparison, insights, CSV + PDF export, definition of every metric |
| Agent Activity | real graph events (agent, status, tool, summary, duration, outcome) per run, graph with executed-node highlighting and step replay |
| Settings | provider status, reset demo data, privacy notes, About |

## Architecture
```mermaid
flowchart LR
  UI[React + Vite UI :3101] -->|/api, X-Profile-Id| API[FastAPI :8101]
  API --> R[routers auto-discovered]
  R --> INT[interview LangGraph]
  R --> COD[coding judge + sandbox subprocess]
  R --> DES[design evaluator]
  R --> RES[resume parser]
  INT & COD & DES & RES --> CORE[core: mastery / recommend / activity / llm]
  CORE --> DB[(SQLite)]
  CORE -. optional .-> LLM[(Gemini / OpenAI / Anthropic / Ollama)]
```

## Interview agent graph
```mermaid
flowchart TD
  S((start)) --> load_profile --> assess_skills --> plan_interview --> ask_question --> W((wait for answer))
  A((answer)) --> evaluate_answer --> update_mastery --> decide_next
  decide_next -->|follow-up / next| ask_question
  decide_next -->|finish| reflection
  reflection -->|more evidence needed| plan_interview
  reflection -->|enough| report_generator --> update_recommendations --> E((END))
```
Details: `documentation/AGENTIC_DESIGN.md`. Formulas: `documentation/MASTERY_AND_READINESS.md`.

## Deterministic vs LLM
Everything essential is deterministic (selection, mastery, recommendations, planning, code test results, design graph checks). An LLM (if configured) only adds: blended qualitative answer judgement, follow-up phrasing, AI hints, resume refinement (after an explicit consent dialog), design reasoning feedback. The LLM never produces test results. Every result carries its evaluator label.

## Setup and run (Windows)
Part of the [AI Career and Learning Suite](../README.md); this folder is also fully runnable on its own. Requirements: Python 3.10+ (tested 3.13), Node 20+ (tested 22). From the repository root you can instead double-click `SETUP.bat` and `RUN_INTERVIEW_COACH.bat`.

```
run.bat              REM first run installs venv + npm deps + builds UI, starts both services, opens browser
run.bat nobrowser    REM same without opening a browser
run.bat setup        REM install/build only
run.bat nopause      REM never pause on success
stop.bat             REM stops only the processes recorded in .run\*.pid
```
Optional live AI: copy `.env.example` to `.env` (in this folder, in `backend\`, or in the repository root) and set one key. Live mode has never been run against a real provider. Dev mode: `cd frontend && npm run dev` (proxy to 8101).

## Folder structure
```
backend/app/{main.py, core/, interview/, coding/, design/, resume/, routers/}  backend/content/{questions,library}
frontend/src/{routes.tsx, lib/, ui/, modules/<page>/}   tests/{test_core.py, backend/, e2e/}   documentation/
```

## Offline demo behaviour
No key = OFFLINE DEMO MODE (amber badge everywhere). Interview scoring is rubric/keyword-based concept coverage: transparent, deterministic, and weaker than an LLM judge (it checks that expected ideas are mentioned, not that the reasoning is right). Design and coding feedback are fully deterministic. Nothing is silently substituted: AI-only features report that they need a key.

## Testing (real results from this build)
* `pytest` (core + coding + design + resume + interview): **245 passed**.
* Frontend: `npm run build` (tsc --noEmit + vite build) clean; IC-B reported 16 vitest tests.
* Real app via `run.bat nobrowser`: health endpoints OK; no router mount errors.
* `tests/e2e/acceptance.py` (Playwright, Chromium, offline): the 14-step acceptance flow **passed** (profile -> technical interview -> answer -> feedback -> mastery change -> changed recommendation -> coding problem -> real tests Accepted -> design studio -> build + evaluate -> dashboard -> analytics shows interview, coding and design evidence).
* `tests/e2e/screenshots.py`: all 11 pages at 1440x900, 1024x700 and 390x844; no horizontal overflow or console errors after fixes (screenshots in `tests/e2e/screenshots/`, git-ignored).
* Live LLM mode was **not** exercised against a real provider (no key available); it is covered by tests with a fake provider (JSON extraction, validation failure fallback, blended scoring).

## Known limitations
* Offline answer scoring is keyword-based (see above). Short, keyword-stuffed answers can score higher than they deserve; an LLM key reduces this.
* Code sandbox is local-demo grade (Windows Job Objects + audit hooks), not production isolation. Java/C++ disabled. See `documentation/CODE_EXECUTION_SECURITY.md`.
* Readiness is a practice indicator, not a validated predictor.
* Voice input depends on the browser's Web Speech API (Chrome/Edge). No face/voice/emotion analysis is performed.
* Demo history is synthetic. The 3D views were checked with software WebGL only and fall back to 2D.
* Single-user local app; the profile selector is not authentication.

## Future work
Embedding-based answer similarity (all-MiniLM) as a local semantic scorer, more questions, Java/C++ runners when toolchains exist, spaced-repetition for coding problems.

## Credits
Faculty reference repositories (dsumathiphd/interview-coach and agentic-ai-learning-assistant): not accessible during development; this implementation was built from the written specification. Libraries: FastAPI, LangGraph, React, Vite, Tailwind, three.js / react-three-fiber, React Flow, Monaco, Recharts, jsPDF.
Project: Priyanka Chockalinga Kaviraj (1CR24CS137), 3rd year CSE, CMR Institute of Technology Bengaluru, Section 5B, Agentic AI, AY 2026-2027.

More docs: `documentation/` (AGENTIC_DESIGN, MASTERY_AND_READINESS, API_CONFIG, CODE_EXECUTION_SECURITY, coding_arena, system_design_studio, resume_projects, knowledge_library, VIVA_NOTES, DEMO_SCRIPT, PROGRESS).

