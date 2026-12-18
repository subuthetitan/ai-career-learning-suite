# Viva notes (specific to this implementation)

**What is agentic here?** The interview engine is a real LangGraph StateGraph (10 nodes, conditional edges). It perceives (profile, mastery), plans (topic order and difficulty), acts (asks, probes), evaluates its own interaction and updates persistent state that changes later plans. See AGENTIC_DESIGN.md.

**Where is the LLM used?** Only optionally: blended answer judgement, follow-up phrasing, AI hints, resume refinement (with consent), design reasoning feedback. All with Pydantic validation, timeouts, one retry, and deterministic fallback.

**What happens without an API key?** OFFLINE DEMO MODE. Selection, mastery, recommendations, planning, code execution and design checks are unaffected. Answer scoring uses concept-group keyword coverage plus lexical heuristics, labelled "rubric-based" in every result.

**Is offline scoring reliable?** No, not like an LLM. It can miss correct answers phrased unusually and reward keyword listing; it cannot check reasoning. We mitigate with synonym lists, min-match thresholds, misconception detection and a minimum-length cap, and we label it.

**How is mastery computed?** Evidence-weighted average with 30-day half-life decay and a prior K=2.5: mastery = S/(W+K), confidence = W/(W+K). Two correct answers give about 0.39, never "mastered". Tested.

**How is a recommendation chosen?** priority = 0.35 deficit + 0.25 role weight + 0.15 prerequisite gap + 0.10 staleness + 0.10 repeated mistakes + 0.05 urgency. Never random; each item has a generated "why".

**Readiness score?** Role-weighted mean mastery. Not a validated employability prediction (said in the UI).

**How does the graph wait for an answer?** State is persisted as JSON per session; the HTTP request ends at END of the ask branch; the answer request re-enters through a conditional entry point. Bounds: recursion_limit 40, max 2 follow-ups, max 10 questions, session time limit.

**Are Agent Activity events real?** Yes: each node writes an agent_events row via emit_event; the page reads only that table. Seeded demo history is tagged and shown as "synthetic".

**How is code executed safely?** Separate process, temp dir, stripped env, wall-clock timeout, Windows Job Object memory/process limits, output caps, audit hook blocking network/subprocess. It is demo-grade, not production sandboxing (CODE_EXECUTION_SECURITY.md). Test results always come from execution, never from an LLM.

**How are designs evaluated?** Deterministic graph checks scaled to the scenario (SPOFs, unreachable nodes, missing cache/queue/CDN where the scenario needs them, etc.); offline feedback is templated and labelled.

**Privacy?** Local SQLite; keys only in backend env; resume PDFs are processed in memory and discarded; in live mode answer text goes to the provider; no face/voice/emotion inference. Profile selector is not authentication.

**Limitations?** Offline scoring, demo sandbox, synthetic demo data, no real-provider testing, single user, Java/C++ disabled.

**Why a prior K in mastery?** To avoid overconfidence from few samples and to express uncertainty (confidence).

**How does spaced repetition work?** SM-2 style: answers below 60 enter the queue; ratings adjust ease and interval.
