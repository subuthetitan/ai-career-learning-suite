import io

import pytest


def test_health_status(client):
    assert client.get("/api/health").json()["ok"] is True
    s = client.get("/api/status").json()
    assert s["ai"]["mode"] == "offline" and "OFFLINE" in s["ai"]["label"]
    assert s["retrieval"]["method"] in ("keyword-bm25-fallback", "not-yet-loaded")


def test_subjects_topics_graph(client):
    subs = client.get("/api/subjects").json()
    assert subs[0]["id"] == "cn" and subs[0]["topic_count"] >= 25
    g = client.get("/api/subjects/cn/graph?profile_id=demo").json()
    assert len(g["nodes"]) >= 25 and any(e["source"] == "binary" and e["target"] == "ip-addressing" for e in g["edges"])
    assert client.get("/api/subjects/cn/topics/tcp").json()["prerequisite_names"]
    assert client.get("/api/subjects/zz/topics").status_code == 404
    assert client.post("/api/subjects/cn/topics", json={"name": "Nope"}).status_code == 400
    assert client.delete("/api/subjects/cn").status_code == 400


def test_upload_validation(client, sample_pdf):
    bad = client.post("/api/subjects/cn/documents", files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 400 and "not allowed" in bad.json()["detail"]
    assert client.post("/api/subjects/cn/documents", files={"file": ("a.pdf", b"not a pdf", "application/pdf")}).status_code == 400
    assert client.post("/api/subjects/cn/documents", files={"file": ("e.txt", b"", "text/plain")}).status_code == 400
    big = client.post("/api/subjects/cn/documents", files={"file": ("big.txt", b"a" * (11 * 1024 * 1024), "text/plain")})
    assert big.status_code == 400
    # path traversal in the filename is neutralised
    ok = client.post("/api/subjects/cn/documents", files={"file": ("../../etc/passwd.txt", b"Routers forward packets using longest prefix match in the forwarding table.", "text/plain")})
    assert ok.status_code == 200 and "/" not in ok.json()["filename"] and ".." not in ok.json()["filename"].replace("passwd", "")
    client.delete(f"/api/documents/{ok.json()['id']}")


def test_mandatory_flow(client, sample_pdf):
    up = client.post("/api/subjects/cn/documents", files={"file": ("Study.pdf", sample_pdf, "application/pdf")})
    assert up.status_code == 200, up.text
    d = up.json()
    assert d["pages"] == 5 and d["chunk_count"] >= 5 and not d["duplicate"]
    dup = client.post("/api/subjects/cn/documents", files={"file": ("Study again.pdf", sample_pdf, "application/pdf")}).json()
    assert dup["duplicate"] and dup["id"] == d["id"]
    assert len(client.get("/api/subjects/cn/documents").json()) == 1

    r = client.post("/api/ask", json={"profile_id": "demo", "subject_id": "cn", "question": "How does the TCP three-way handshake work?"}).json()
    a = r["answer"]
    assert a["grounded"] and a["kind"] == "extractive-offline" and "offline" in a["label"].lower()
    assert a["citations"] and a["citations"][0]["doc_name"] == "Study.pdf" and a["citations"][0]["page"] == 2
    assert "SYN" in a["text"] and "[1]" in a["text"]
    names = [e["agent"] for e in r["events"]]
    assert names[:2] == ["Learner Profile Agent", "Retrieval Agent"] and "Tutor Agent" in names and "Assessment Agent" in names
    assert all(e["duration_ms"] >= 0 and e["summary"] for e in r["events"])
    assert r["retrieval"]["scope"] == "user" and r["check_question"]["topic_id"] == "tcp"

    sub = client.post("/api/ask", json={"question": "What is the network address of 192.168.10.77/26?"}).json()["answer"]
    assert sub["numeric"]["result"]["network"] == "192.168.10.64"

    nf = client.post("/api/ask", json={"question": "Explain quantum chromodynamics gluon confinement"}).json()["answer"]
    assert not nf["grounded"] and nf["kind"] == "not-found" and not nf["citations"]

    # built-in notes fallback is labelled as such
    b = client.post("/api/ask", json={"question": "What are the three SMTP, POP3 and IMAP roles in email?"}).json()["answer"]
    assert b["source_scope"] in ("builtin", "user")
    if b["source_scope"] == "builtin":
        assert "Built-in" in b["label"]

    chunks = client.get(f"/api/documents/{d['id']}/chunks").json()
    assert chunks and client.post(f"/api/documents/{d['id']}/reindex").json()["chunk_count"] == d["chunk_count"]


def test_quiz_submit_updates_mastery_and_plan(client):
    before = client.get("/api/progress?profile_id=me&subject_id=cn").json()
    assert before["total_attempts"] == 0 and before["average_mastery"] == 0.3
    qz = client.post("/api/quiz", json={"profile_id": "me", "subject_id": "cn", "n": 6, "types": ["mcq"], "topics": ["subnetting", "binary"], "adaptive": False}).json()
    assert len(qz["questions"]) == 6 and all("answer" not in q for q in qz["questions"])
    answers = {q["id"]: 0 for q in qz["questions"]}     # arbitrary answers, graded deterministically
    res = client.post(f"/api/quiz/{qz['id']}/submit", json={"answers": answers, "elapsed_seconds": 90}).json()
    assert res["result"]["total"] == 12
    agents = [e["agent"] for e in res["events"]]
    for need in ("Assessment Agent", "Mastery Update Agent", "Curriculum Planning Agent", "Revision Agent"):
        assert need in agents
    assert res["deltas"] and res["recommendation"]["why"]
    assert client.post(f"/api/quiz/{qz['id']}/submit", json={"answers": {}}).status_code == 409
    after = client.get("/api/progress?profile_id=me&subject_id=cn").json()
    assert after["total_attempts"] == 6 and after["study_minutes"] > 0
    plan = client.get("/api/plan?profile_id=me&subject_id=cn").json()
    assert plan["total"] > 0
    sid = plan["sessions"][0]["id"]
    done = client.post(f"/api/plan/sessions/{sid}/complete?profile_id=me").json()
    assert done["session"]["status"] == "done"
    plan = client.get("/api/plan?profile_id=me&subject_id=cn").json()      # the plan is rebuilt after completion
    assert client.post(f"/api/plan/sessions/{plan['sessions'][-1]['id']}/reschedule?profile_id=me").status_code == 200


def test_written_answer_grading(client):
    qz = client.post("/api/quiz", json={"profile_id": "me", "subject_id": "cn", "n": 1, "types": ["short"], "topics": ["dhcp"], "adaptive": False}).json()
    q = qz["questions"][0]
    res = client.post(f"/api/quiz/{qz['id']}/submit", json={"answers": {q["id"]: "The client broadcasts a discover, the server sends an offer, the client sends a request and the server sends an acknowledge with the lease."}}).json()
    g = res["grades"][0]
    assert g["score"] == 1.0 and "offline" in g["grader"]


def test_solve_endpoint(client):
    r = client.post("/api/solve", json={"kind": "crc", "params": {"data": "1101011011", "generator": "10011"}}).json()
    assert r["result"]["remainder"] == "1110" and "never does the arithmetic" in r["computed_by"]
    assert client.post("/api/solve", json={"kind": "subnet", "params": {"cidr": "bad"}}).status_code == 400
    assert client.post("/api/solve", json={"question": "hello"}).status_code == 400


def test_tutor_modes_and_socratic(client):
    for m in ("explain", "analogy", "diagram", "exam", "revision"):
        r = client.post("/api/tutor", json={"topic_id": "congestion", "mode": m}).json()
        assert r["tutor"]["sections"] and r["tutor"]["offline"]
        assert any(e["agent"] == "Tutor Agent" for e in r["events"])
    assert client.post("/api/tutor", json={"topic_id": "tcp", "mode": "compare"}).status_code == 400
    c = client.post("/api/tutor", json={"topic_id": "tcp", "mode": "compare", "compare_with": "udp"}).json()
    assert c["tutor"]["sections"]
    s = client.post("/api/tutor/socratic", json={"profile_id": "me", "topic_id": "dns"}).json()
    assert s["socratic"]["question"] and s["socratic"]["turn"] == 0
    bad = client.post("/api/tutor/socratic", json={"profile_id": "me", "topic_id": "dns", "reply": "no idea", "turn": 0}).json()
    assert bad["understood"] is False and bad["remediation"]["round"] == 1 and bad["socratic"]["next"]["question"]
    good = client.post("/api/tutor/socratic", json={"profile_id": "me", "topic_id": "dns", "turn": 1,
                       "reply": "DNS is a hierarchy of root, TLD and authoritative servers; records include A, AAAA, CNAME, MX and NS; recursive and iterative queries use caching with TTL over UDP port 53."}).json()
    assert good["understood"] is True and good["remediation"] is None
    fin = client.post("/api/tutor/socratic", json={"profile_id": "me", "topic_id": "dns", "turn": 3, "reply": "idk"}).json()
    assert fin["socratic"]["finished"] is True


def test_flashcards_api(client):
    assert client.post("/api/flashcards/build", json={"profile_id": "me", "topics": ["udp"]}).json()["total"] > 0
    due = client.get("/api/flashcards/due?profile_id=me").json()
    cid = due["cards"][0]["id"]
    assert client.post(f"/api/flashcards/{cid}/review", json={"profile_id": "me", "rating": 2}).json()["interval_days"] == 1


def test_custom_subject_flow(client):
    s = client.post("/api/subjects", json={"name": "Operating Systems", "code": "OS1"}).json()
    sid = s["id"]
    text = ("# Processes\n\nA process is a program in execution. The scheduler chooses which ready process runs on the CPU next.\n\n"
            "# Memory management\n\nPaging divides memory into fixed-size frames. A page table maps virtual pages to physical frames.\n\n"
            "# Deadlocks\n\nA deadlock occurs when processes wait forever for resources held by each other. The four Coffman conditions must hold together.\n\n"
            "# File systems\n\nA file system organises data into files and directories on disk using inodes or allocation tables.\n").encode()
    d = client.post(f"/api/subjects/{sid}/documents", files={"file": ("os.md", text, "text/markdown")}).json()
    assert d["chunk_count"] >= 4
    topics = client.get(f"/api/subjects/{sid}/topics").json()
    assert len(topics) >= 4 and topics[1]["prereqs"] == [topics[0]["id"]]
    r = client.post("/api/ask", json={"subject_id": sid, "question": "What does a page table do in paging?"}).json()
    assert r["answer"]["grounded"] and r["answer"]["citations"][0]["doc_name"] == "os.md"
    qs = client.get(f"/api/subjects/{sid}/questions").json()
    assert qs["total"] >= 4
    new = client.post(f"/api/subjects/{sid}/topics", json={"name": "Threads", "prereqs": [topics[0]["id"]], "explanation": "Threads share an address space."}).json()
    assert new["prereqs"] == [topics[0]["id"]]
    # deleting the document removes its chunks and retrieval
    client.delete(f"/api/documents/{d['id']}")
    r2 = client.post("/api/ask", json={"subject_id": sid, "question": "What does a page table do in paging?"}).json()
    assert not r2["answer"]["grounded"]
    assert client.delete(f"/api/subjects/{sid}").status_code == 200


def test_reset_demo_and_profiles(client):
    assert client.post("/api/profiles/demo/reset").status_code == 200
    ps = client.get("/api/profiles").json()
    assert {p["id"] for p in ps} >= {"demo", "me"}
    assert client.put("/api/profiles/me", json={"exam_date": "not-a-date"}).status_code == 400
    assert client.put("/api/profiles/me", json={"exam_date": "2030-01-01", "daily_minutes": 90}).json()["daily_minutes"] == 90


def test_agent_graph_and_runs(client):
    g = client.get("/api/agents/graph").json()
    assert {n["id"] for n in g["nodes"]} >= {"profile", "retrieval", "tutor", "assessment", "mastery", "curriculum", "revision"}
    assert g["limits"]["recursion_limit"] > 0
    runs = client.get("/api/agents/runs?profile_id=me").json()
    assert runs and runs[0]["events"]
