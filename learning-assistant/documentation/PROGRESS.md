# Progress checklist

- [x] Backend core: config, SQLite schema (idempotent), seeding of built-in subject, topics and notes
- [x] Deterministic solvers (subnet/CIDR/VLSM, CRC, checksum, parity, delay, window, sliding window, congestion, Dijkstra, Bellman-Ford, handshake) with independent-computation tests
- [x] Content: 28 topics with original notes; 164 questions (129 MCQ, 35 short/long with rubrics); sample PDF/MD
- [x] Ingestion (PDF/TXT/MD/DOCX), limits, chunking, duplicates, delete, re-index
- [x] Retrieval: MiniLM + ChromaDB + BM25 fusion, BM25 fallback, relevance gate
- [x] Grounded Q&A with citations; offline extractive composer; live grounded path with citation validation (mock-tested)
- [x] Tutor: 8 modes, Socratic evaluator, numerical routing
- [x] Mastery model, error tags, prerequisite gaps, recommendation with reasons, demo profile (synthetic) and reset
- [x] Exam engine: adaptive quizzes, timed tests, filters, rubric grading, flashcards (SM-2), live generation (schema validated, mock-tested)
- [x] Planner: roadmap from exam date and daily time, complete/reschedule, auto-rebuild
- [x] LangGraph workflow with conditional edges, bounded loops, real events, persisted runs
- [x] Providers: Gemini, OpenAI, Anthropic, Ollama over httpx; retries, timeouts, cache; mocked-transport tests
- [x] Frontend: 10 pages, concept map, 10 diagrams, dark mode, keyboard and reduced-motion support
- [x] Launchers: run.bat (nobrowser, nowait, setup, nopause), stop.bat, scripts/start.ps1 (detached processes, PID files)
- [x] Tests: 64 pytest (unit/API/agents/providers/semantic), 23 Playwright E2E; screenshots inspected at three sizes
- [x] Documentation: README, ARCHITECTURE_AND_AGENTS, VIVA_NOTES, DEMO_SCRIPT, API_CONFIG
- [ ] Live LLM mode against a real provider (no key available during development)
- [ ] OCR for scanned PDFs (out of scope)

## Defects found and fixed during testing
- Planner: prerequisite boost was applied once per weak topic, inflating foundations; now applied once per prerequisite.
- Planner: when time was short, later topics in dependency order were silently dropped; now allocations scale down until all fit.
- Derived topics: short sections were merged into one topic; merging is now limited to heading-less clustering.
- Retrieval: topic inference for uploaded documents picked "layering" for TCP questions; now mapped via the built-in notes index.
- Extractive answers: ubiquitous query terms outranked rare ones; sentences are now weighted by term rarity and the sentence after the best match is included.
- Launcher: child processes inherited the caller's pipes and hung output capture; servers are now started detached via WMI.
- UI: overlapping chart labels and mobile overflow on Progress; concept-map layout was too small.
