# System Design Studio (module doc)

Files: `backend/app/design/scenarios.py` (8 scenarios + QPS math), `backend/app/design/evaluator.py` (pure, deterministic), `backend/app/routers/design.py`, `frontend/src/modules/design/*`, tables `design_designs` (core/schema_icc.sql).

## What is deterministic vs AI
- **Deterministic (always, offline too):** `evaluate_design(scenario, graph, rationale)` runs ~25 named checks (`check_id`), each with a dimension, severity (critical/major/minor), message, fix and follow-up question. Dimension score = weighted share of passed checks (critical 4, major 3, minor 1). Overall = weighted mean of ten dimensions x10 (0-100); capped at 40 while any critical check fails. Same input always gives the same output (tested).
- **Scaled to scenario tier** (small/medium/large from the scenario definition, plus computed peak QPS): e.g. SPOF, CDN, monitoring, stateless scale-out, replicated data are only demanded from medium+; a campus tool is not penalised for lacking them (tested), whereas the same minimal graph fails on the large chat scenario (tested).
- **Rationale scoring** is keyword/structure based (length, trade-off vocabulary, numbers, failure vocabulary). It cannot judge whether the reasoning is correct; it only checks that reasoning was attempted. Documented in the UI ("Method").
- **Written feedback:** offline = template text built from the findings and labelled "Offline / simulated". Live = `llm.complete_json(AIFeedback, ...)` with the findings and rationale; labelled subjective; on any failure the offline text is shown with a label saying the live call failed. Live path unit-tested with an injected fake provider only; never run against a real API.

## Side effects of `POST /api/design/evaluate`
`emit_event` x4 (Design Evaluator load + checks, Design Reviewer, Mastery Updater, real durations), `record_evidence(system-design, outcome=overall/100, difficulty=scenario.difficulty, source='design', error_tag=first failed check)`, `log_activity(kind='design')`. An empty canvas records nothing.

## Limits / honesty
Graph limits 60 nodes / 150 edges, config <= 2 KB, rationale <= 4000 chars. Reachability ignores edge direction (users draw arrows either way). The evaluator does not understand arbitrary labels; it reads component *types* and config. 3D architecture view was not built (optional; editor kept practical).
