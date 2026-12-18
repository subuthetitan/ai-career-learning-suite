# Agentic design (matches the code)

## Interview agent (LangGraph, `backend/app/interview/graph.py`)
A real `langgraph.StateGraph` over a typed state (profile, session type, topic queue, difficulty, question history, answer history, follow-up count, evaluation, remaining time, score, weaknesses).
Entry is conditional on `phase`:

    start : load_profile -> assess_skills -> plan_interview -> ask_question -> END   (waits for the candidate)
    answer: evaluate_answer -> update_mastery -> decide_next
              -> ask_question (follow-up | next question) -> END
              -> reflection -> plan_interview (more evidence needed) | report_generator -> update_recommendations -> END

The state is persisted as JSON in `interview_sessions.state` after every invocation; each answer re-enters the graph with that state. This is how the graph "waits": the HTTP request ends at the END of the `ask_question` branch.

Bounds: `recursion_limit=40`, `MAX_FOLLOWUPS=2` per question, `MAX_QUESTIONS=10`, minimum 3 primary questions (reflection loops back to planning if evidence is thin), wall-clock session duration (time-out forces `finish`).

| Node | Deterministic or LLM | What it does |
|---|---|---|
| load_profile | deterministic | reads profile from SQLite |
| assess_skills | deterministic | mastery snapshot + `rank_skills` priorities |
| plan_interview | deterministic | filters the question bank by interview type, orders topics by priority, avoids recently asked questions |
| ask_question | deterministic (bank) | picks the unasked question closest to the current difficulty; emits follow-ups chosen by decide_next. Public view never contains rubric/model answer |
| evaluate_answer | rubric always; LLM only in live mode | concept-group coverage + lexical heuristics; live mode blends 50/50 with a schema-validated LLM judgement, both reported |
| update_mastery | deterministic | `record_evidence` per skill, error tag from missing concept/misconception |
| decide_next | deterministic policy (LLM only rephrases the follow-up in live mode) | follow-up if incomplete (score 15-60) or very strong (>=85, probe edge cases); adaptive difficulty +/-1 at >=75 / <=40; finish on count/time |
| reflection | deterministic | is more assessment needed? |
| report_generator | deterministic | per-question scores, skill scores, priorities |
| update_recommendations | deterministic | re-ranks skills, queues revision items, stores the report |

Every node writes an `agent_events` row (agent, status, tool, summary, duration, outcome) via `emit_event`; the Agent Activity page reads those rows and nothing else. Coding, design and planning modules emit events too. Events for the seeded demo history are tagged `is_demo` and shown as "synthetic".

## Why it is agentic
It perceives (profile, mastery, history), plans (topic selection, difficulty), acts (asks, probes, adapts), observes the effect of its own action (evaluation) and updates persistent state that changes later plans and recommendations. The conditional edges (follow-up vs next vs finish vs gather more evidence) are decided from observed outcomes.

## Honest limits
* Offline scoring checks that expected concepts are mentioned; it cannot verify the reasoning. It is labelled in every result.
* In live mode LLM output is validated with Pydantic; invalid or failed calls fall back to the rubric and the error is shown in Settings. Live mode was **not** exercised against a real provider during development (mocked-client tests only).
