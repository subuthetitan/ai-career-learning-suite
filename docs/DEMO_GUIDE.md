# Demo guide

Both demos work offline with no API key. Start the apps with `RUN.bat` (option 3) or the individual launchers.
Exact inputs are given so the result is reproducible. The longer, speaker-oriented scripts are in
[`interview-coach/documentation/DEMO_SCRIPT.md`](../interview-coach/documentation/DEMO_SCRIPT.md) and
[`learning-assistant/documentation/DEMO_SCRIPT.md`](../learning-assistant/documentation/DEMO_SCRIPT.md).

## A. FORGE Interview Coach  (http://localhost:3101)

1. **Choose a profile.** On the first screen pick **Priyanka C. K.** (labelled synthetic demo data) to see a populated dashboard, or create an empty profile to build evidence from zero. The selector is a local convenience, not authentication.
2. **Dashboard.** Read the readiness gauge and the top recommendation with its "why" text. In the 3D Skill Constellation drag to rotate and click *Dynamic Programming*. Use the 2D toggle if WebGL is unavailable.
3. **Mock interview.** Mock Interviews, type **Technical**, level **Adaptive**, **20 min**, Begin. Answer the first question briefly and incompletely, for example:
   `A hash map gives fast lookup.`
   Read the nine-dimension feedback and the evaluator label (offline rubric). Answer the follow-up fully, then **End and get report** (download Markdown or PDF).
4. **Agent Activity.** Open the run you just created: the graph highlights executed nodes, and you can step through the real events.
5. **Coding Arena.** Open any easy Dynamic Programming problem, paste a solution, **Run** (public tests) then **Submit** (hidden tests). Results are produced by executing the code in an isolated subprocess. Ask for a progressive hint.
6. **System Design Studio.** Choose *URL shortener*, add Web client, Web server and Relational DB, connect them, write one sentence of rationale and **Evaluate**. Show the scored dimensions, bottlenecks and single points of failure, then the reference overlay.
7. **Recommendations.** Return to the dashboard: the ranking has changed for the skills you were assessed on. Roadmap shows the daily plan and the revision queue.
8. **Analytics.** Interview, coding and design evidence now appear; export CSV or PDF.

## B. SYNAPSE Learning Assistant, Computer Networks  (http://localhost:3102)

The header badge should read **OFFLINE DEMO MODE**.

1. **Today.** Select the **Demo learner (synthetic data)** profile to see a populated dashboard, or **My profile (empty)** to create evidence live.
2. **Knowledge map.** Open *Concept map*: 28 topics, arrows are prerequisites, colour is mastery. Click *Subnetting and CIDR* to see its prerequisites.
3. **Upload a document.** Library, Choose file, select `learning-assistant/sample_materials/CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf`. Expect "Indexed ... 5 page(s)". Upload it again to see "already indexed".
4. **Document-grounded tutoring.** Ask & Tutor, type:
   `How does the TCP three-way handshake work?`
   The answer shows `[1]` markers and a Sources card (document, page, snippet, score). The side panel shows retrieval scores and the real agent events.
   Then try `What is quantum entanglement?` (refused: not in your material) and `What is the network address of 192.168.10.77/26?` (solver: 192.168.10.64, with steps).
5. **Quiz.** Practice, deselect "Short answer", pick *Subnetting and CIDR* and *Binary representation*, Generate, answer a few wrongly on purpose, Submit. Read the weak topics, the remediation, and "What changed" (mastery before and after, plan rebuilt, flashcards added).
6. **Study plan.** Set an exam date two weeks ahead and 45 min/day, Generate.
7. **Numbers.** Diagrams, *CRC computation*: data `1101011011`, generator `10011`; the remainder is `1110`.

## What each label means

| Label | Meaning |
|---|---|
| Live AI | A configured provider produced the text (not exercised with a real key in this project) |
| Offline demo | Rule-based or extractive output, deterministic, labelled as such |
| Simulated / synthetic | Demo data generated for illustration, flagged in the UI |
| Needs credentials | Feature that only exists in live mode (for example general-knowledge answers) |
