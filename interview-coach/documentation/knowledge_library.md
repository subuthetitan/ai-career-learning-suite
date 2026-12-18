# Knowledge Library (module doc)

Content: `backend/content/library/<area>/<topic>.md`, 51 original topics in 7 areas (DSA 9, OS 7, DBMS 7, Networks 7, OOP 6, System design 8, Behavioral 7). Loader: `backend/app/library/loader.py`; API: `backend/app/routers/library.py`.

**Add a topic**: drop a markdown file in an area folder with front-matter `title, summary, order, skills[] (taxonomy ids), related[{kind: coding|design|interview|algorithm|library, ref, label}], self_check[{q, a}]`. Body sections: Overview, Explanation, Example, Common interview question, Common mistake. A new folder becomes a new area automatically. Slugs are `[a-z0-9-]` only and are resolved through the loaded index, never as paths (traversal tested).

**Progress & evidence**: `POST /studied` toggles progress (no mastery change). `POST /selfcheck` reveals the model answer (answers are not sent with the topic payload) and records self-rated evidence with source `quiz` (weight 0.5 in the mastery model) to the topic's first skill. Test: one `got_it` leaves the skill score < 0.5.

**Accuracy**: written by the author from standard textbook material in original wording; not peer reviewed. Treat as study notes.
