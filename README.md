# AI Career and Learning Suite

**Two agentic AI study tools in one repository: FORGE, an adaptive interview coach, and SYNAPSE, a document-grounded Computer Networks tutor. Both run locally, offline, with no API key.**

| | |
|---|---|
| **FORGE Interview Coach** | LangGraph mock interviews, a coding arena with real test execution, a System Design Studio, and one explainable mastery model behind every recommendation. UI `http://localhost:3101`, API `8101`. |
| **SYNAPSE Learning Assistant** | Upload your own notes, get cited answers (or an honest refusal), deterministic subnetting/CRC solvers, adaptive quizzes and a study plan that rebuilds itself. UI `http://localhost:3102`, API `8102`. |

![FORGE dashboard](docs/screenshots/ic-01-dashboard.png)

The two applications are independent: separate folders, virtual environments, databases and ports. Run either one alone, or both.

- Interview Coach: [`interview-coach/`](interview-coach)
- Learning Assistant (Computer Networks): [`learning-assistant/`](learning-assistant)

---

## Quick start (Windows 10/11)

1. **Clone or download** this repository and open the folder.
2. Install the prerequisites once: [Python 3.10+](https://www.python.org/downloads/) (tick "Add python.exe to PATH") and [Node.js 20+ LTS](https://nodejs.org/).
3. **Double-click `SETUP.bat`.**
4. **Double-click `RUN.bat`** and choose 1 (Interview Coach), 2 (Learning Assistant) or 3 (both). The browser opens automatically.
5. Double-click `STOP.bat` when finished.

> **First-run warning (SYNAPSE).** Setting up the Learning Assistant downloads about **1 GB** of Python packages (PyTorch, ChromaDB, sentence-transformers), needs roughly **3 GB of free disk space** and a working internet connection, and takes **10 to 20 minutes**. A 90 MB embedding model (`all-MiniLM-L6-v2`) is downloaded the first time documents are indexed. After that, start-up takes seconds. The Interview Coach needs about 300 MB and a few minutes. Model and package caches are never committed to this repository.

| File | What it does |
|---|---|
| `SETUP.bat` | Checks Python and Node, creates a `.venv` per app, installs Python and npm packages, builds both web UIs. Asks for confirmation first. `SETUP.bat interview` or `SETUP.bat learning` sets up only one app. |
| `RUN.bat` | Menu: Interview Coach, Learning Assistant, both, or stop. Starts the services, waits until they are healthy and opens your browser. |
| `RUN_INTERVIEW_COACH.bat` | Starts only the Interview Coach. |
| `RUN_LEARNING_ASSISTANT.bat` | Starts only the Learning Assistant. |
| `STOP.bat` | Stops only the processes that these launchers recorded (`.run\*.pid`). Unrelated Python or Node processes are never touched. |

Every launcher works from any location (including paths with spaces), explains what is missing (for example how to install Python), reports a port that is already in use, and keeps the window open on error. `RUN.bat` also accepts arguments for automation: `RUN.bat both nobrowser nopause`.

## What it demonstrates

### FORGE Interview Coach

| Dashboard and skill constellation | Mock interview |
|---|---|
| ![Skill constellation](docs/screenshots/ic-02-skill-visualization.png) | ![Mock interview](docs/screenshots/ic-03-mock-interview.png) |

| Coding Arena | System Design Studio |
|---|---|
| ![Coding arena](docs/screenshots/ic-04-coding-arena.png) | ![System design studio](docs/screenshots/ic-05-system-design-studio.png) |

![Personalized recommendations](docs/screenshots/ic-06-personalized-recommendations.png)

* **Mock interviews** (9 types, adaptive difficulty): a LangGraph agent asks one question at a time, probes weak answers with follow-ups, evaluates each answer on a nine-dimension rubric, updates mastery and writes a report.
* **Coding Arena**: 44 original problems; Python and JavaScript are executed in an isolated subprocess against public and hidden tests. Results are never produced by an LLM.
* **System Design Studio**: React Flow canvas, 8 scenarios, deterministic evaluation on 10 dimensions, reference overlay, save/load, PNG/JSON export, optional 3D architecture view.
* **Mastery model**: every interview answer, code submission, design and quiz adds evidence; mastery, confidence and a ranked "what to practise next" with a written reason are recomputed from it.
* Also: algorithm visualisers, a 51-topic knowledge library, resume and project questions, roadmap with spaced repetition, analytics, and an Agent Activity page showing real graph events.

### SYNAPSE Learning Assistant (Computer Networks)

| Main learning interface | Knowledge map |
|---|---|
| ![Learning interface](docs/screenshots/la-01-learning-interface.png) | ![Knowledge map](docs/screenshots/la-02-knowledge-map.png) |

| Document-grounded tutoring | Quiz and assessment |
|---|---|
| ![Grounded tutoring](docs/screenshots/la-03-document-grounded-tutoring.png) | ![Quiz results](docs/screenshots/la-04-quiz-assessment.png) |

* **Grounded Q&A**: answers carry citations (document, page, snippet, score) from the notes you upload; if the material does not contain the answer, the app says so instead of inventing one.
* **Hybrid retrieval**: `all-MiniLM-L6-v2` embeddings in ChromaDB fused with BM25.
* **Deterministic solvers**: subnetting/CIDR/VLSM, CRC, checksum, parity, sliding window, TCP congestion, Dijkstra, Bellman-Ford. Arithmetic is never delegated to a language model; the solvers are tested against Python's `ipaddress`, an independent CRC and `networkx`.
* **Built-in subject**: Computer Networks (BCS502), 28 topics with original notes and a 164-question bank; other subjects can be added by uploading material.
* **Adaptive loop**: quiz results update a transparent mastery model, detect prerequisite gaps, re-explain in a different mode, add flashcards and rebuild the study plan.
* Also: 10 step-through protocol diagrams, Socratic tutoring, spaced-repetition flashcards, progress charts, Agent Activity panel.

Screenshots were captured from the real running applications in offline demo mode. The 3D scenes use WebGL; the screenshots were rendered with software (SwiftShader) WebGL, which is why they may look slightly different on a machine with a GPU. Demo learners and their histories are synthetic and labelled as such in the UI.

---

## Problem statement

Candidates practise interviews and revise coursework in disconnected tools, receive generic feedback, and cannot tell what to work on next. A general chatbot answers confidently but without sources, is unreliable at arithmetic, and has no memory of what the learner got wrong. This project builds two tools that keep **evidence** of what a learner did, maintain an explainable per-skill estimate, and use it to choose the next action, while keeping everything that must be correct (scores, test results, arithmetic) deterministic.

## Agentic architecture

```mermaid
flowchart LR
  subgraph FORGE[FORGE Interview Coach  :3101 / :8101]
    UI1[React + Vite UI] --> API1[FastAPI]
    API1 --> G1[LangGraph interview agent]
    API1 --> J1[Code judge + sandbox]
    API1 --> E1[Design evaluator]
    G1 & J1 & E1 --> M1[Mastery + recommendation engine]
    M1 --> DB1[(SQLite)]
  end
  subgraph SYNAPSE[SYNAPSE Learning Assistant  :3102 / :8102]
    UI2[React + Vite UI] --> API2[FastAPI]
    API2 --> G2[LangGraph tutoring workflow]
    G2 --> R2[Retriever: ChromaDB + BM25]
    G2 --> S2[Deterministic solvers]
    G2 --> DB2[(SQLite)]
  end
  M1 -. optional, live mode only .-> LLM[(Gemini / OpenAI / Anthropic / Ollama)]
  G2 -. optional, live mode only .-> LLM
```

**Interview agent** (FORGE): `load_profile -> assess_skills -> plan_interview -> ask_question`, then per answer `evaluate_answer -> update_mastery -> decide_next`, looping to a follow-up or the next question, or finishing through `reflection -> report_generator -> update_recommendations`. State is persisted after every call, so the graph "waits" for the candidate. Loops are bounded (at most 2 follow-ups per question, at most 10 questions).

**Tutoring workflow** (SYNAPSE): Learner Profile -> Retrieval -> Tutor -> Assessment -> Mastery Update -> Curriculum Planning -> Revision, with conditional edges (no relevant material, remediation when the quiz is failed) and bounded loops (at most 2 remediation rounds, 4 Socratic turns).

Each node records an event (agent, tool, summary, duration) and the Agent Activity pages display those real events. Full detail, diagrams, formulas, schemas and error handling: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## What is distinctive

* **Rules first, language model second.** Mastery, recommendations, code results, design checks and network arithmetic are deterministic and unit tested. An LLM is optional and only adds prose and qualitative judgement.
* **Honest modes.** Every result is labelled; the header always shows OFFLINE DEMO MODE or LIVE AI.
* **Refusal over invention.** SYNAPSE refuses when the uploaded material does not contain the answer.
* **Explainable recommendations.** Each one states which factors produced it (for example "mastery 16 %, confidence 56 %, repeated mistake `missing-visited-set`").

## Tech stack

| Layer | FORGE | SYNAPSE |
|---|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, react-three-fiber, React Flow, Monaco, Recharts | React 18, TypeScript, Vite, Tailwind CSS, react-three-fiber, React Flow, Recharts |
| Backend | FastAPI, LangGraph, Pydantic, SQLite, pypdf | FastAPI, LangGraph, Pydantic, SQLite, ChromaDB, sentence-transformers, pypdf, python-docx |
| Optional live AI | Gemini, OpenAI, Anthropic, Ollama over HTTPS | Gemini, OpenAI, Anthropic, Ollama over HTTPS |

## Offline demo mode and live AI

No API key is needed for any demonstration. To try live mode, copy `.env.example` to `.env` (git-ignored) in the repository root, set **one** provider key and restart. Keys stay on the backend and are never sent to the browser.

| Label in the UI | Meaning |
|---|---|
| OFFLINE DEMO MODE | Rule-based or extractive output; deterministic and labelled |
| LIVE AI | A configured provider produced the text |
| Synthetic demo data | Generated sample history, flagged in the database and the UI |
| Needs a key | A feature that only exists in live mode (for example general-knowledge answers) |

Environment variables are listed in [`.env.example`](.env.example): `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OLLAMA_MODEL`, `IC_PROVIDER`, `SYNAPSE_PROVIDER`, `SYNAPSE_MODE=offline`, and model overrides.

## Example demo workflow

Exact inputs for both applications are in [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md). In short:

* **Interview Coach**: choose the demo profile, open Mock Interviews, run a 20-minute adaptive technical interview and answer the first question briefly (`A hash map gives fast lookup.`), read the feedback and the follow-up, open Agent Activity, solve a problem in the Coding Arena, evaluate a URL-shortener design, return to the dashboard and see the ranking change.
* **Learning Assistant**: upload `learning-assistant/sample_materials/CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf`, ask `How does the TCP three-way handshake work?`, inspect the page-2 citation, try `What is quantum entanglement?` (refused) and `What is the network address of 192.168.10.77/26?` (solver), take a Subnetting quiz, and watch the weak topics and study plan update.

## Manual installation (alternative to the batch files)

```bat
:: Interview Coach
cd interview-coach
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
cd frontend && npm ci && npm run build && cd ..
cd backend && ..\.venv\Scripts\python -m uvicorn app.main:app --port 8101
:: UI: the API also serves the built UI at http://127.0.0.1:8101 (or run "npm run preview" in frontend for :3101)

:: Learning Assistant
cd learning-assistant
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
cd frontend && npm ci && npm run build && cd ..
cd backend && ..\.venv\Scripts\python -m uvicorn app.main:app --port 8102
:: UI at http://localhost:8102 (or "npm run preview" in frontend for :3102)
```

The databases (`interview-coach/backend/data/forge.db`, `learning-assistant/data/`) are created and seeded automatically on first start. There is nothing to import.

## Repository structure

```
SETUP.bat  RUN.bat  RUN_INTERVIEW_COACH.bat  RUN_LEARNING_ASSISTANT.bat  STOP.bat
.env.example  .gitignore  LICENSE  NOTICE.md  README.md
docs/                      ARCHITECTURE.md  DEMO_GUIDE.md  screenshots/
interview-coach/           FORGE (independent app)
  run.bat  stop.bat  README.md  .env.example
  backend/app/             main.py core/ interview/ coding/ design/ resume/ library/ routers/
  backend/content/         questions/ (134 questions)  library/ (51 topics)
  frontend/src/            routes.tsx modules/ ui/ lib/ store/
  tests/  documentation/
learning-assistant/        SYNAPSE (independent app)
  run.bat  stop.bat  README.md  .env.example
  backend/app/             main.py agents.py solvers.py providers.py db.py services/ content/
  frontend/src/            pages/ components/ diagrams/
  sample_materials/        original CN study notes (PDF + Markdown)
  tests/  scripts/  documentation/
```

## Testing

Verified on Windows 11, Python 3.13, Node 22:

| Suite | Command | Result |
|---|---|---|
| Interview Coach backend | `cd interview-coach && .venv\Scripts\python -m pytest` | 245 passed |
| Learning Assistant backend | `cd learning-assistant && .venv\Scripts\python -m pytest tests --ignore=tests/e2e` (needs `pip install pytest`, see `backend/requirements-dev.txt`) | 64 passed |
| Frontend build (type check + bundle) | run by `SETUP.bat` (`npm run build`) | succeeds for both apps |

Browser end-to-end scripts (Playwright) are included under each app's `tests/e2e/` and need `pip install playwright` plus `python -m playwright install chromium` and a running app. They were run during development (Interview Coach 14-step acceptance flow, Learning Assistant 23 tests) but were **not** re-run as part of preparing this repository; the screenshots above were produced by driving the real applications with Playwright.

## Known limitations

* **Live AI mode has never been run against a real provider.** No API key was available during development. The provider code is covered only by tests with a fake provider and mocked HTTP. Model names in `.env.example` are defaults and may need updating.
* **Offline AI is rule-based.** FORGE scores interview answers by rubric keyword and concept coverage, which can reward keyword-stuffed answers and cannot judge reasoning. SYNAPSE offline answers are extractive (sentences copied from retrieved text) and written answers are graded by keyword coverage. Everything offline is labelled as such.
* **The code sandbox is demo-grade.** FORGE runs submissions in a separate process with a Windows Job Object and Python audit hooks; this is not production isolation (see `interview-coach/documentation/CODE_EXECUTION_SECURITY.md`). Python and JavaScript only; Java and C++ are disabled.
* **Mastery and readiness are heuristics**, not validated predictors of interview or exam outcomes.
* SYNAPSE has no OCR (scanned PDFs without a text layer are rejected), reads DOCX as one page, and its auto-derived topics for uploaded subjects are only as good as the headings in the material.
* Demo learner histories are synthetic. The question banks are original, "VTU-style" in format, and are not official previous-year papers.
* Voice input and read-aloud depend on browser support and were not tested end to end. A resume-based interview was not run end to end.
* 3D scenes were checked with software WebGL only, not on a real GPU; they fall back to 2D when WebGL is unavailable. The Roadmap and Settings pages have no 3D.
* Windows only (batch launchers, Job Object sandbox). Single-user local apps; the profile selector is not authentication.
* The faculty reference repositories were not accessible during development ("Repository not found"); both apps were built from the written specification.

## Credits and attribution

* Original work by the student; see [`NOTICE.md`](NOTICE.md) for third-party libraries, fonts, the embedding model and their licences.
* All study notes, interview questions, coding problems and sample documents were written for this project.
* Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0), downloaded from Hugging Face on first use and not stored in this repository.

## Student information

| | |
|---|---|
| Name | Priyanka Chockalinga Kaviraj |
| USN | 1CR24CS137 |
| Year and semester | Third year, fifth semester (Section 5B) |
| Department | Computer Science and Engineering |
| Institution | CMR Institute of Technology, Bengaluru |
| Subject | Agentic AI (Learning Assistant subject: Computer Networks, BCS502) |
| Academic year | 2026-2027 |

Released under the [MIT License](LICENSE).
