# Viva Notes (specific to this implementation)

**1. What problem does it solve?**
Students cannot see which topics are weak, get ungrounded chatbot answers, and have no adaptive plan. SYNAPSE grounds answers in the student's own material with citations, computes numerical answers with tested code, models mastery per topic, detects prerequisite gaps and rebuilds the study plan after each session.

**2. Where exactly is the "agentic" part?**
A LangGraph workflow (`agents.py`) with seven agents (Learner Profile, Retrieval, Tutor, Assessment, Mastery Update, Curriculum Planning, Revision) plus a remediation step. They observe state, branch with conditional edges (relevant or not, understood or not), call tools (retriever, solvers, planner, SQLite) and act (update mastery, rebuild the plan, create flashcards). Loops are bounded (2 remediation rounds, 4 Socratic turns, recursion limit 25).

**3. Which parts use an LLM and which do not?**
Only in live mode: Tutor prose, grounded-answer composition, written-answer grading, optional question generation. Everything else is deterministic: retrieval, MCQ grading, mastery maths, recommendations, planning, all numerical solvers. This is deliberate, so decisions are explainable and testable.

**4. What happens without an API key?**
OFFLINE DEMO MODE. Everything works: extractive answers (sentences copied from retrieved chunks, with citations), templated tutor modes over the built-in notes, rubric keyword grading. Every simulated output is labelled and the header badge shows the mode. The system never claims live output when offline.

**5. How do you prevent hallucinated citations?**
Citations are built from the retrieved chunk records (document name, page, snippet, score), not from model text. In live mode the model is told to cite `[n]`; each marker is checked against the retrieved set, invented numbers are dropped and the rest renumbered; if no valid marker remains the answer falls back to the extractive composer. If nothing relevant was retrieved the app refuses. Tested in `tests/test_providers.py`.

**6. How is relevance decided ("not in your material")?**
Hybrid score of MiniLM cosine similarity (65 %) and BM25 (35 %). A hit set is relevant if some hit has similarity at least 0.38 or at least 60 % query-term coverage. Otherwise "not found". Tested with a nonsense query.

**7. What is RAG and where is it here?**
Retrieval-Augmented Generation: retrieve relevant chunks first, then answer from them. Chunks are embedded with all-MiniLM-L6-v2, stored in ChromaDB (persistent), fused with BM25. If the embedding model is unavailable, BM25 alone is used and the UI reports the fallback.

**8. How is mastery computed?**
`(0.30 + sum(w*score)) / (1 + sum(w))`, with `w = difficulty weight (0.8/1.0/1.3) * 0.5^(age/21 days)`; confidence adds a small pseudo-observation. Fresh correct answers raise it; old evidence decays toward the 0.30 prior. Weak < 0.45, strong >= 0.70. It is a transparent heuristic, not a validated psychometric model (a limitation).

**9. How does prerequisite-gap detection work?**
Topics form a DAG (for example binary -> IPv4 addressing -> subnetting -> routing). For a struggling topic the system walks its prerequisites (deepest first); a weak or unseen prerequisite is a gap and the recommendation redirects there, stating the numbers. Tested in `test_prerequisite_gap_recommendation`.

**10. How is the study plan generated?**
From exam date, daily minutes and mastery: topological order, time proportional to need, prerequisites of weak topics boosted, sessions of 10-45 minutes, scaled down if the time is short (instead of dropping later topics), and a revision phase with a test session. Completing or rescheduling sessions rebuilds it; completed sessions stay.

**11. Why does a language model never do the arithmetic?**
LLMs make arithmetic mistakes. Subnetting, CRC, delays, windows, congestion and routing are computed by `solvers.py` and verified against independent computations (`ipaddress`, an integer CRC, `networkx`) in tests.

**12. Explain a few of the networking results shown.**
192.168.10.77/26: mask 255.255.255.192, block size 64, network .64, broadcast .127, 62 usable hosts. CRC of 1101011011 with generator 10011: append four zeros, XOR-divide, remainder 1110, codeword 11010110111110. Slow start doubles cwnd per RTT to ssthresh, then +1 MSS per RTT; Reno halves on triple duplicate ACK, Tahoe and both on timeout reset to 1.

**13. How does the Socratic tutor work?**
It asks first, then checks your reply against the topic's key points by token coverage (deterministic). Understood: next question is harder. Not understood: a leading question plus a re-explanation in a different mode and a prerequisite check. Capped at four turns.

**14. How are written answers graded?**
Offline: each rubric concept has keyword alternatives; the score is the fraction of concepts matched, with feedback naming missed concepts and labelled "not an AI judgement". Live: the LLM grades against the same rubric, output validated with Pydantic, falling back to the offline method on failure (and saying so).

**15. How do you handle PDFs, duplicates, deletion?**
`pypdf` extracts text per page; chunks keep page numbers. Duplicate content (SHA-256) is not indexed twice. Deleting a document removes its chunks and vectors. Scanned PDFs are rejected with a clear message (no OCR).

**16. Security considerations?**
Local only. Keys only in backend env. Upload limits (10 MB, allow-listed extensions, PDF signature check), sanitised filenames, generated storage names, parameterised SQL, escaped output, CORS limited to localhost. The profile selector is not authentication.

**17. What are the limitations?**
Live mode was never run against a real API (mock-tested only). Offline answers are extractive and terse. Mastery and planning are heuristics. No OCR. Windows launchers only. Question bank is illustrative, not official VTU papers. The faculty reference repository was inaccessible, so the design was inferred from the specification.

**18. What would you do next?**
OCR, authentication, FSRS scheduling, more authored subjects, a live-mode evaluation harness, calendar export.

**19. Why LangGraph rather than plain functions?**
Explicit nodes and conditional edges make the workflow inspectable (the Agent Activity panel mirrors it), enforce recursion limits, and match the course topic. The topology is fixed; it is not a free-roaming autonomous agent.

**20. How was it tested?**
64 backend tests (solvers vs independent computation, content integrity, services, API, agents, mocked providers, real-model semantic retrieval) and 23 Playwright tests (full demo flow, diagrams, concept map, overflow checks on 10 routes at two viewports, dark theme, skip link). Details in README.
