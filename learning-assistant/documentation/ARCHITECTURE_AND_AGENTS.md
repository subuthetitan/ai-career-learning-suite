# Architecture and Agents

This document describes what the code actually does. File references are under `backend/app/`.

## 1. System overview

- **Frontend** (`frontend/`): React SPA. Pages: Today, Library, Ask & Tutor, Practice, Diagrams, Concept map, Study plan, Progress, Agent activity, About.
- **API** (`main.py`): FastAPI with Pydantic request validation and CORS restricted to local origins. Also serves the built UI.
- **Workflow** (`agents.py`): one compiled LangGraph `StateGraph` used by ask, tutor, Socratic, quiz-submit and single-question check endpoints.
- **Services**: `retrieval.py` (ChromaDB + BM25), `ingest.py`, `knowledge.py` (subjects/topics), `learner.py` (mastery, recommendations), `exam.py` (bank, quizzes, grading, flashcards), `planner.py`, `tutor.py`.
- **Deterministic maths**: `solvers.py`.
- **LLM access**: `providers.py` (live mode only).
- **Storage**: SQLite (`data/synapse.db`) for documents, chunks, profiles, attempts, plan sessions, flashcards, Q&A history, agent runs; ChromaDB (`data/chroma`) for vectors; uploads in `data/uploads/` under generated names.

## 2. The agent graph

State (`State` TypedDict) carries the request, loaded profile, retrieved hits, answer, grades, mastery deltas, recommendation and a list of `events` (reducer: list concatenation). Nodes cannot share names with state keys in LangGraph, so node ids are suffixed `_agent` internally.

| Node | Deterministic? | What it does | Tools / data |
|---|---|---|---|
| **Learner Profile Agent** | yes | Loads the profile, computes the per-topic mastery map and the three weakest topics. | `learner.mastery_map`, SQLite `attempts`, `confidence`, `study_log` |
| **Retrieval Agent** | yes | Searches the learner's uploaded chunks first; if nothing relevant, searches the built-in notes; infers the topic (from the hit, or via the built-in notes index, or by name overlap). Emits hits with semantic and BM25 scores. | `retriever.search` (ChromaDB + BM25) |
| **No-material handler** | yes (+LLM for the optional labelled general answer) | Runs when nothing relevant was retrieved. Refuses to invent a grounded answer. In live mode may add a general-knowledge answer labelled "Not from your material". | `tutor.general_answer` |
| **Tutor Agent** | offline: templates; live: LLM prose | `ask` mode: builds the grounded answer. Other modes: `tutor.teach` over the topic notes. `numerical`: solver. `socratic`: opens the dialogue. Also runs a second time as the remediation step. | `tutor.*`, `solvers.*`, `llm` |
| **Assessment Agent** | MCQ grading and Socratic key-point check are deterministic; written-answer grading is LLM in live mode | Without answers: selects a check question at a difficulty derived from mastery. With answers: grades each. With a Socratic reply: evaluates key-point coverage and prepares the next question. | `exam.grade_answers`, `tutor.socratic_evaluate` |
| **Mastery Update Agent** | yes | Writes attempts, logs study time, recomputes mastery, reports before/after deltas. | `learner.record_attempt` |
| **Remediation** | yes (routing) + tutor templates | When average score < 0.6: picks the worst topic, rotates to a different tutor mode (analogy, diagram, revision, explain), reports prerequisite gaps. Bounded to 2 rounds. | `learner.prerequisite_gaps`, `tutor.teach` |
| **Curriculum Planning Agent** | yes | Recomputes "what next" with reasons and rebuilds the study plan, reporting what was added or removed. | `learner.recommend_next`, `planner.build_plan` |
| **Revision Agent** | yes | Adds flashcards for missed questions (unique per profile and front text) and reports due counts. | `exam` flashcards, SM-2 |

### Conditional edges

- After Profile: answers or a Socratic reply go to Assessment; a topic with a non-`ask` mode goes to Tutor; otherwise Retrieval.
- After Retrieval: relevant goes to Tutor, otherwise to the no-material handler.
- After Tutor: `socratic` start ends; everything else goes to Assessment (which prepares a check question and ends).
- After Assessment: graded results continue to Mastery; otherwise end.
- After Mastery: understood (average >= 0.6) or remediation budget exhausted goes to Curriculum; otherwise Remediation.

### Bounded loops

- Remediation: at most `MAX_REMEDIATION = 2` rounds (`agents.py`), enforced in the post-Mastery router.
- Socratic dialogue: at most `MAX_SOCRATIC_TURNS = 4`; the client sends the turn counter, the Assessment node ends the dialogue.
- Graph `recursion_limit = 25`.
- LLM calls: 30 s timeout, 2 retries with backoff on 429/5xx/network errors.

### Events (Agent Activity)

Each node is wrapped by `_node(...)`, which times the function with `time.perf_counter()` and emits `{agent, status, tool, summary, duration_ms, detail}`. A node exception becomes an `error` event and the graph ends cleanly. Events are returned in the API response and persisted in `agent_runs`. Nothing is fabricated: the summary strings are produced from the actual values computed in the node. Prompts and hidden reasoning are not exposed, and keys are never included.

## 3. Information flow

**Ask**: UI -> `POST /api/ask` -> Profile -> Retrieval (hybrid search) -> Tutor (live grounded answer with citation validation, or extractive composer; solver output attached when the question contains an address/prefix or CRC bits) -> Assessment (check question) -> response with answer, citations, retrieval hits and events.

**Quiz submit**: `POST /api/quiz/{id}/submit` -> Profile -> Assessment (grade) -> Mastery -> Curriculum (+ Remediation if needed) -> Revision. The response contains the grades, mastery deltas, weak topics of this quiz, recommendation, plan diff, flashcards added and events.

## 4. How decisions adapt

- **Mastery** (`learner.mastery_from`): `(0.30*1 + sum(w*score) [+0.5*confidence]) / (1 + sum(w) [+0.5])`, where `w = difficulty_weight * 0.5^(age_days/21)` and difficulty weights are 0.8/1.0/1.3. Fresh evidence dominates; old evidence decays toward the 0.30 prior. Status: unknown (no evidence), weak (< 0.45), developing (< 0.70), strong.
- **Prerequisite gaps** (`learner.prerequisite_gaps`): for a topic, walk its prerequisite closure (deepest first); a prerequisite with weak mastery (or no evidence while the topic itself has attempts) is a gap. The recommendation redirects to the deepest gap and states why.
- **Recommendation** (`learner.recommend_next`): ranks topics by need `(1 - mastery) + staleness + unseen bonus`; action is learn / practice / revise by mastery.
- **Adaptive quizzes** (`exam.generate_quiz`): weighted sampling by `(1 - mastery) + 0.15`, difficulty targeted from mastery, repeated questions down-weighted.
- **Study plan** (`planner.build_plan`): topological order so prerequisites come first; minutes proportional to need; prerequisites of weak topics boosted once; session length 10-45 min and per-day cap; if the plan does not fit the days available, all allocations are scaled down repeatedly until every topic fits (so weak topics are not dropped at the tail); the last ~20 % of days are revision with a practice-test session on the final day.
- **Remediation**: a failed assessment re-explains the weakest topic in a different mode and reports the prerequisite to fix first.

## 5. What is agentic here, honestly

The system perceives state (profile, evidence, retrieval quality), makes conditional decisions (route, re-explain, replan), uses tools (retriever, solvers, planner, database) and acts on the world (writes mastery, rebuilds the plan, creates flashcards), with bounded loops. Most decisions are **rule-based by design** so they are explainable and testable; the LLM (live mode only) writes prose, composes grounded answers and grades written answers. In offline mode no LLM is involved at all and the graph runs identically with template tutor output. It is not an autonomous planner that chooses its own tools at run time; the graph topology is fixed.

## 6. Retrieval details

- Chunk size about 800 characters with about 120 overlap, split on blank lines, with heading tracking (markdown `#`, numbered headings, ALL-CAPS lines).
- Vectors: `all-MiniLM-L6-v2` (384-d, normalised), ChromaDB persistent collection with cosine space. Chunks are upserted by deterministic id, so re-indexing never duplicates; deleting a document deletes its vectors.
- Score: `0.65*semantic + 0.35*normalised BM25`. A result set is "relevant" if any hit has semantic >= 0.38 or at least 60 % query-term coverage (50 % in BM25-only mode). Otherwise the answer is a refusal.
- The built-in notes are indexed in the same store with `source = builtin`, so fallback answers can cite them, clearly labelled.

## 7. Security and robustness

Upload size and extension limits, PDF signature check, filenames sanitised (path components stripped), files stored under generated names, parameterised SQL everywhere, React escapes all text, CORS limited to local origins, API keys only from the backend environment, no secrets in responses or logs, provider errors never include the key, schema validation of all LLM JSON (Pydantic), invented citation numbers dropped.
