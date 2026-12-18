# API keys and configuration

## Modes

| Mode | Condition | Behaviour |
|---|---|---|
| LIVE AI | A provider key (or Ollama host) is set and `SYNAPSE_MODE` is not `offline` | Tutor prose, grounded-answer composition, written-answer grading and question generation use the LLM. Failures are reported, never silently replaced by offline output (except that grading falls back to the offline rubric and says so in the `grader` field). |
| OFFLINE DEMO MODE | No key, or `SYNAPSE_MODE=offline` | Deterministic local logic. Every simulated output is labelled. |

`GET /api/status` returns the active mode, provider, model, call and failure counters. `POST /api/mode {"offline": true|false}` toggles forced-offline at run time (not persisted).

## Setting a key

1. Copy `.env.example` to `.env` in the project root (it is git-ignored).
2. Fill in **one** of: `GEMINI_API_KEY` (alias `GOOGLE_API_KEY`), `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `OLLAMA_HOST` / `OLLAMA_MODEL` for a local model.
3. Restart with `stop.bat` then `run.bat`.

If several are set, precedence is Gemini, OpenAI, Anthropic, Ollama; override with `SYNAPSE_PROVIDER`.

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_MODEL` | `gemini-2.0-flash` | model id |
| `OPENAI_MODEL` | `gpt-4o-mini` | model id |
| `ANTHROPIC_MODEL` | `claude-3-5-haiku-latest` | model id |
| `OLLAMA_MODEL` / `OLLAMA_HOST` | `llama3.1` / `http://localhost:11434` | local model |
| `SYNAPSE_MODE` | `auto` | `offline` forces offline |
| `SYNAPSE_LLM_TIMEOUT` | `30` | seconds per call |
| `SYNAPSE_MAX_UPLOAD_MB` | `10` | upload limit |
| `SYNAPSE_DATA_DIR`, `SYNAPSE_DB`, `SYNAPSE_CACHE` | `data/`, `data/synapse.db`, `.cache/` | storage locations |
| `SYNAPSE_DISABLE_EMBEDDINGS` | `0` | `1` forces BM25-only retrieval |

Model ids are defaults that may be retired by providers; change them in `.env` if a call is rejected.

## Safety properties

- Keys are read from the backend environment only. They are not returned by any endpoint, not logged, not written to the database and not included in error messages (verified by `tests/test_providers.py`).
- Calls: 30 s timeout, 2 retries with backoff on 429, 5xx and network errors, small in-memory response cache.
- LLM JSON (graded answers, generated questions) is validated with Pydantic; invalid output is rejected.
- Live mode has **not** been exercised against a real provider in this repository (mock transport only).

## Embedding model

`sentence-transformers/all-MiniLM-L6-v2` downloads once (about 90 MB) into `.cache/hf`. If it cannot be loaded (offline, blocked), retrieval degrades to BM25 and the Library page and *About* show the reason.

## Ports

UI 3102 (Vite preview with `/api` proxy), API 8102 (also serves the built UI). Change only by editing `scripts/start.ps1`, `frontend/vite.config.ts` and `backend/app/config.py`.
