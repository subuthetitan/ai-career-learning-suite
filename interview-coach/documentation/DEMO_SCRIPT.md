# In-person demo script (about 12 minutes, offline mode is fine)

Before: `run.bat`, wait for the browser at http://127.0.0.1:3101. Keep Settings showing OFFLINE DEMO MODE to be upfront.

1. **Open** (30 s). Say: "FORGE tracks evidence from every activity and explains what to practise next." Point out: the profile gate says it is a local selector, not authentication. Choose **Priyanka C. K.** (labelled synthetic demo data).
2. **Dashboard** (2 min). Show readiness (hover the note: not a hiring predictor), the recommendation and its WHY text, then the **3D Skill Constellation**: drag to rotate, click Dynamic Programming, show mastery/confidence, recurring mistakes, prerequisites, "Start targeted practice". Toggle 2D (automatic fallback for reduced motion/WebGL failure). Show radar, calendar, trend.
3. **Mock interview** (3 min). Mock Interviews -> Technical -> Adaptive -> 20 min -> Begin. Answer first question briefly and incompletely (e.g. "A hash map gives fast lookup."). Show feedback: nine rubric dimensions, missing concepts, improved outline, evaluator label (rubric, offline). Note the follow-up probing the missing concept. Answer the follow-up properly and show score and decision change. Click "End and get report": show report, download Markdown/PDF.
4. **Agent Activity** (1.5 min). Open it: select the run just created; graph highlights the executed nodes; step through. Say: "these rows are written by the nodes themselves; synthetic demo rows are tagged".
5. **Personalization** (1 min). Back to Overview: the ranking changed for the skills you were assessed on. Roadmap: rebuild plan with a 30-minute budget; note spaced-repetition queue.
6. **Coding Arena** (2 min). Open Dynamic Programming practice from the dashboard, open an easy problem, write/paste a solution, Run (public tests) then Submit: per-test pass/fail, actual vs expected, runtime. Hints are progressive. Say: results come from executing code in an isolated subprocess, never from an LLM.
7. **System Design Studio** (1.5 min). Choose URL shortener, show QPS maths, add Web client, Web server, Relational DB, connect, write one sentence of rationale, Evaluate: scored dimensions, bottlenecks, SPOF, follow-up questions; load the reference overlay.
8. **Analytics** (30 s). Interview, coding and design evidence now appear; show the metric definitions, CSV/PDF export.

Closing technical highlights: LangGraph state machine with conditional edges and bounds; transparent mastery formula; deterministic vs LLM separation; honest offline mode; sandbox model and its limits. Concepts demonstrated: perception-planning-action loop, tool use (mastery/recommend/judge), memory (persisted state), evaluation and self-adjustment, guardrails, human-in-the-loop consent for LLM use.

If asked about live mode: "needs one API key; I tested it only with a mocked provider, not a real API."
