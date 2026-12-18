# In-person demo script (about 8 minutes)

**Before the demo:** run `run.bat` (about 10 seconds after the first install; the first ever run downloads dependencies). The browser opens at http://localhost:3102. Confirm the header badge: with no key it says **OFFLINE DEMO MODE**. Say so out loud: "No API key, so everything you see is deterministic or extractive and labelled as such."

Tip: choose the profile **My profile (empty)** for the live flow so the evidence is created in front of the audience; use **Demo learner (synthetic data)** to show a populated dashboard.

## 1. Open and orient (45 s)
- Open **Today**. Point out the "What to do next" card with its reasons (Demo learner shows a prerequisite gap: subnetting depends on binary and IPv4 addressing).
- Say: "Every recommendation says why, from numbers in the database."

## 2. Select the subject and show the concept map (45 s)
- Subject is **Computer Networks (BCS502)**. Open **Concept map**: 28 topics, arrows are prerequisites, colour/width is mastery. Click *Subnetting and CIDR* to show its prerequisites.

## 3. Upload the study document (45 s)
- **Library** -> Choose file -> `sample_materials\CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf`.
- Expect "Indexed ... 5 page(s), N chunks via semantic (all-MiniLM-L6-v2) + keyword". Upload it again: "already indexed", nothing duplicated.

## 4-5. Grounded question with sources (90 s)
- **Ask & Tutor** -> type `How does the TCP three-way handshake work?`
- Expect an answer built from the document, `[1]` markers, and a Sources card: *CN_Study_Notes...pdf, page 2*, snippet, score. Label: "Offline extractive answer".
- Show the right panel: retrieval scores and the **real agent events** (Profile -> Retrieval -> Tutor -> Assessment with durations).
- Click the chip `What is quantum entanglement?`: the app refuses ("could not find this in your material"). Then `What is the network address of 192.168.10.77/26?`: network 192.168.10.64 computed by the solver, with steps.
- Answer the "Check your understanding" question to show mastery changing.

## 6-8. Quiz, weak topics (120 s)
- **Practice** -> deselect "Short answer" (MCQ only), select topics *Subnetting and CIDR* and *Binary representation...*, Generate.
- Answer the questions (answer a few wrongly on purpose), Submit.
- Expect: score, per-topic accuracy, **Weak topics identified**, a re-explanation in a different mode with a prerequisite hint, "What changed" (mastery before -> after, next recommendation, plan rebuilt, flashcards added) and the agent events including Mastery Update, Curriculum Planning, Revision.

## 9. Study plan (45 s)
- **Study plan**: set an exam date two weeks ahead and 45 min/day, Generate. Weak topics get more time, prerequisites come first. Mark a session Done: the plan is rebuilt.

## 10. Progress (45 s)
- **Progress**: KPIs, mastery-by-topic chart (grey = no evidence), repeated error tags, recommended next step.

## Extra highlights (if time permits)
- **Diagrams -> CRC computation**: data `1101011011`, generator `10011`; step through; remainder `1110` (computed by the backend).
- **Diagrams -> TCP congestion**: toggle Tahoe/Reno, add a loss at round 9, watch cwnd.
- **Tutor modes -> Socratic** on DNS: reply "no idea" (tutor adapts, re-explains) then give a full answer (moves on).
- **Agent activity**: the LangGraph workflow, highlighted nodes for the last run, bounded loops.
- **Dark mode**, keyboard navigation (Tab shows the skip link first), 390 px width (phone layout).

## Agentic AI concepts demonstrated
Tool use (retriever, solvers, planner), RAG with citations and refusal, state and memory (SQLite profile), conditional routing and bounded loops (LangGraph), planning and replanning, evaluation and feedback (assessment -> mastery), human-in-the-loop study (Socratic), deterministic vs LLM responsibilities, graceful degradation (offline mode), observability (real event log).

## If asked "does it work with a real model?"
"Live mode is implemented for Gemini, OpenAI, Anthropic and Ollama and unit-tested with mocked HTTP, but I could not test it against a real key in development. With a key in `.env` the badge turns to LIVE AI, and citations are validated against the retrieved chunks."
