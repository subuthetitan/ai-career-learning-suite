# API and configuration

Base URL `http://127.0.0.1:8101/api` (UI on 3101 proxies `/api`, and the backend also serves the built UI). Every profile-scoped call needs header `X-Profile-Id` (a local selector, not authentication).

Router auto-discovery: every `backend/app/routers/*.py` exposing `router = APIRouter(prefix="/api/<name>")` is mounted at startup; a router that fails to import is reported at `/api/health/routers` instead of crashing the API.

| Area | Endpoints |
|---|---|
| Health | `GET /health` (status, mode live/offline, provider), `GET /health/routers` |
| Profiles | `GET/POST /profiles`, `GET/PUT/DELETE /profiles/me`, `GET /profiles/roles` |
| Dashboard | `GET /dashboard` (readiness, trend, constellation nodes, recommendations, heatmap, ...) |
| Interviews | `GET /interviews/options`, `POST /interviews/start`, `POST /interviews/{id}/answer`, `POST /interviews/{id}/finish`, `GET /interviews/{id}`, `/report`, `/report.md`, `GET /interviews/graph/definition` |
| Roadmap | `GET /roadmap/plan`, `POST /roadmap/plan/regenerate`, `/plan/{id}/done`, `/plan/{id}/reschedule`, `GET /roadmap/roadmap`, `GET /roadmap/srs/due`, `POST /roadmap/srs/review` |
| Analytics | `GET /analytics?days=`, `GET /analytics/export.csv` |
| Activity | `GET /activity/events`, `/activity/runs`, `/activity/log` |
| Settings | `GET /settings/status`, `POST /settings/reset-demo`, `POST /settings/reset-my-data` |
| Coding / Design / Resume / Library | see `documentation/coding.md`, `design.md`, `resume.md`, `library.md` |

## Environment (backend/.env, see `.env.example`)
`GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OLLAMA_MODEL`/`OLLAMA_URL`; optional `IC_PROVIDER` (gemini|openai|anthropic|ollama|offline), model overrides, `IC_LLM_TIMEOUT` (seconds, default 30), `IC_DB_PATH`.
Any single provider is enough. With none, the app runs in OFFLINE DEMO MODE: all deterministic features work, rubric scoring is used, and results say so. Keys are never returned by any endpoint (Settings shows only "configured / not set").

## LLM layer (`core/llm.py`)
`complete_json(schema, system, user)` returns a validated Pydantic object or `None` (offline, call failure, or invalid JSON after one retry). 429s back off; results are cached in memory; the last error is exposed in `/health` and Settings. Callers always keep a deterministic path, and output is labelled with its evaluator.
