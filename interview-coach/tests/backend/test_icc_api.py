"""API integration tests for IC-C routers (design, resume, library) against a temp SQLite DB."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
_tmp = tempfile.mkdtemp(prefix="icc_test_")
os.environ["IC_DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["IC_PROVIDER"] = "offline"

import pytest
from fastapi.testclient import TestClient

from app.core import llm
from app.main import app
from app.design.scenarios import get_scenario

sys.path.insert(0, str(Path(__file__).parent))
from test_resume_parser import SAMPLE, _make_pdf  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        r = c.post("/api/profiles", json={"name": "Test Student"})
        assert r.status_code == 200, r.text
        c.headers.update({"X-Profile-Id": r.json()["id"]})
        yield c


def _mastery(c):
    from app.core.db import get_db, one
    with get_db() as db:
        return one(db, "SELECT * FROM mastery WHERE profile_id=? AND skill_id='system-design'", (c.headers["X-Profile-Id"],))


def test_routers_mounted(client):
    errs = client.get("/api/health/routers").json()["mount_errors"]
    assert not {"design", "resume", "library"} & set(errs), errs


# ---------------------------------------------------------------- design ---
def test_scenarios_and_components(client):
    sc = client.get("/api/design/scenarios").json()
    assert len(sc) >= 8
    d = client.get("/api/design/scenarios/url-shortener").json()
    assert d["estimates"]["steps"] and "reference" not in d
    assert client.get("/api/design/scenarios/nope").status_code == 404
    assert len(client.get("/api/design/components").json()) >= 15


def test_design_save_load_update_delete(client):
    g = {"nodes": [{"id": "a", "type": "client", "label": "C", "x": 1, "y": 2, "config": {}}], "edges": []}
    r = client.post("/api/design/designs", json={"name": "mine", "scenario_id": "url-shortener", "graph": g, "rationale": "x"}).json()
    did = r["id"]
    got = client.get(f"/api/design/designs/{did}").json()
    assert got["graph"]["nodes"][0]["id"] == "a"
    client.post("/api/design/designs", json={"id": did, "name": "renamed", "scenario_id": "url-shortener", "graph": g})
    assert client.get(f"/api/design/designs/{did}").json()["name"] == "renamed"
    assert len(client.get("/api/design/designs").json()) == 1
    assert client.delete(f"/api/design/designs/{did}").status_code == 200
    assert client.get(f"/api/design/designs/{did}").status_code == 404


def test_design_validation_rejects_bad_input(client):
    bad = {"nodes": [{"id": "a", "type": "quantum_db"}], "edges": []}
    assert client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": bad}).status_code == 422
    big = {"nodes": [{"id": f"n{i}", "type": "client"} for i in range(61)], "edges": []}
    assert client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": big}).status_code == 422
    assert client.post("/api/design/evaluate", json={"scenario_id": "zzz", "graph": {"nodes": [], "edges": []}}).status_code == 404


def test_design_isolated_per_profile(client):
    other = client.post("/api/profiles", json={"name": "Other"}).json()["id"]
    g = {"nodes": [], "edges": []}
    did = client.post("/api/design/designs", json={"name": "private", "graph": g}).json()["id"]
    assert client.get(f"/api/design/designs/{did}", headers={"X-Profile-Id": other}).status_code == 404


def test_evaluate_updates_mastery_and_emits_events(client):
    s = get_scenario("url-shortener")
    before = _mastery(client)
    body = {"scenario_id": "url-shortener", "graph": {"nodes": s["reference"]["nodes"], "edges": s["reference"]["edges"]},
            "rationale": "Because reads dominate we cache with TTL; the alternative is SQL only, trading latency for simplicity. Timeouts and retries protect the queue consumer. At 100 QPS peak one region is fine."}
    r = client.post("/api/design/evaluate", json=body)
    assert r.status_code == 200, r.text
    ev = r.json()
    assert ev["overall"] >= 70
    assert ev["ai_feedback"]["mode"] == "offline" and "Offline" in ev["ai_feedback"]["label"]
    assert ev["mastery"]["skill_id"] == "system-design"
    after = _mastery(client)
    assert after["attempts"] > (before["attempts"] if before else 0)
    from app.core.db import get_db, rows
    with get_db() as db:
        evs = rows(db, "SELECT agent,tool,status FROM agent_events WHERE run_id=?", (ev["run_id"],))
        acts = rows(db, "SELECT kind FROM activity_log WHERE profile_id=? AND kind='design'", (client.headers["X-Profile-Id"],))
    assert {e["agent"] for e in evs} >= {"Design Evaluator", "Design Reviewer", "Mastery Updater"}
    assert acts


def test_empty_design_does_not_record_evidence(client):
    n0 = (_mastery(client) or {"attempts": 0})["attempts"]
    r = client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": {"nodes": [], "edges": []}})
    assert r.json()["overall"] == 0 and "mastery" not in r.json()
    assert _mastery(client)["attempts"] == n0


def test_live_mode_uses_fake_provider(client, monkeypatch):
    monkeypatch.setenv("IC_PROVIDER", "")
    """Live path exercised with an injected fake provider (no real API available in development)."""
    llm._client_factory = lambda provider, system, user: ('{"summary":"Reasonable plan.","reasoning_strengths":["clear read path"],'
                                                           '"reasoning_gaps":["no failure story"],"interviewer_questions":["What if the cache dies?"]}')
    try:
        s = get_scenario("url-shortener")
        r = client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": {"nodes": s["reference"]["nodes"], "edges": s["reference"]["edges"]}})
        fb = r.json()["ai_feedback"]
        assert fb["mode"] == "live" and fb["summary"] == "Reasonable plan." and "subjective" in fb["label"]
        assert r.json()["overall"] == client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": {"nodes": s["reference"]["nodes"], "edges": s["reference"]["edges"]}}).json()["overall"]
        llm._client_factory = lambda provider, system, user: "not json at all"
        llm._cache.clear()
        fb2 = client.post("/api/design/evaluate", json={"scenario_id": "url-shortener", "graph": {"nodes": s["reference"]["nodes"], "edges": []}}).json()["ai_feedback"]
        assert fb2["mode"] == "offline" and "failed" in fb2["label"]
    finally:
        llm._client_factory = None
        llm._cache.clear()


# ---------------------------------------------------------------- resume ---
def test_resume_pdf_upload_and_limits(client):
    pdf = _make_pdf("Skills\nPython, Java, React\nProjects\nChat App\nBuilt with FastAPI and Redis for messaging between users")
    r = client.post("/api/resume/parse", files={"file": ("cv.pdf", pdf, "application/pdf")})
    assert r.status_code == 200, r.text
    assert r.json()["stored"] is False and "Redis" in r.json()["parsed"]["technologies"]
    assert client.post("/api/resume/parse", files={"file": ("cv.txt", b"hello", "text/plain")}).status_code == 415
    assert client.post("/api/resume/parse", files={"file": ("cv.pdf", b"%PDF-1.4" + b"0" * (6 * 1024 * 1024), "application/pdf")}).status_code == 422
    assert client.post("/api/resume/parse", files={"file": ("cv.pdf", b"not pdf", "application/pdf")}).status_code == 422


def test_resume_save_projects_and_questions(client):
    parsed = client.post("/api/resume/parse-text", json={"text": SAMPLE}).json()["parsed"]
    assert client.get("/api/resume/questions").json()["has_data"] is False
    r = client.put("/api/resume/profile", json={"languages": parsed["languages"], "technologies": parsed["technologies"],
                                                "experience": parsed["experience"], "education": parsed["education"]})
    assert r.status_code == 200
    pr = client.post("/api/resume/projects", json={"name": "Campus Bus Tracker", "technologies": ["React", "FastAPI"],
                                                   "results": "300 students used it", "description": "live map"}).json()
    q = client.get("/api/resume/questions", params={"project_id": pr["id"]}).json()
    assert q["count"] > 5 and all(x["id"].startswith(pr["id"]) or x["id"].startswith("resume:") for x in q["questions"])
    assert any("300 students used it" in x["question"] for x in q["questions"])
    pq = client.get("/api/resume/questions", params={"type": "project"}).json()["questions"]
    assert pq and all(x["type"] == "project" for x in pq)
    assert client.put(f"/api/resume/projects/{pr['id']}", json={"name": "Renamed", "technologies": []}).status_code == 200
    assert client.delete(f"/api/resume/projects/{pr['id']}").status_code == 200
    assert client.delete("/api/resume/profile").json()["deleted"]
    assert client.get("/api/resume/questions").json()["has_data"] is False


def test_resume_refine_requires_consent_and_live(client, monkeypatch):
    t = "x" * 40
    assert client.post("/api/resume/refine", json={"text": t}).status_code == 403
    assert client.post("/api/resume/refine", json={"text": t, "consent": True}).status_code == 409  # offline
    monkeypatch.setenv("IC_PROVIDER", "")
    seen = {}

    def fake(provider, system, user):
        seen["user"] = user
        return '{"languages":["Python"],"technologies":[],"projects":[]}'
    llm._client_factory = fake
    try:
        r = client.post("/api/resume/refine", json={"text": "Skills Python and many other things here", "consent": True})
        assert r.status_code == 200 and r.json()["suggestions"]["languages"] == ["Python"]
        assert seen["user"] == "Skills Python and many other things here"  # exactly what the user consented to
    finally:
        llm._client_factory = None
        llm._cache.clear()


# --------------------------------------------------------------- library ---
def test_library_index_topic_search(client):
    idx = client.get("/api/library").json()
    ids = {a["id"] for a in idx["areas"]}
    assert ids == {"dsa", "os", "dbms", "networks", "oop", "system-design", "behavioral"}
    assert idx["total"] >= 45
    t = client.get("/api/library/topics/networks/tcp-vs-udp").json()
    assert "handshake" in t["body"].lower() and t["self_check"] and "a" not in t["self_check"][0]
    assert client.get("/api/library/topics/networks/..%2f..%2fetc").status_code == 404
    assert client.get("/api/library/topics/../../x/y").status_code in (404, 405)
    res = client.get("/api/library/search", params={"q": "deadlock"}).json()["results"]
    assert res and res[0]["key"] == "os/deadlocks"


def test_library_progress_and_selfcheck_evidence(client):
    k = "os/deadlocks"
    assert client.post("/api/library/studied", json={"key": k}).json()["studied"] is True
    assert client.get("/api/library/topics/os/deadlocks").json()["studied"] is True
    r = client.post("/api/library/selfcheck", json={"key": k, "index": 0, "rating": "got_it"}).json()
    assert "mutual exclusion" in r["answer"].lower() and r["mastery"]["skill_id"] == "os"
    assert client.post("/api/library/selfcheck", json={"key": k, "index": 99, "rating": "got_it"}).status_code == 404
    assert client.post("/api/library/selfcheck", json={"key": k, "index": 0, "rating": "bogus"}).status_code == 422
    assert client.get("/api/library").json()["studied"] >= 1
    # light evidence: a single self-rated answer must not imply mastery
    from app.core.db import get_db, one
    with get_db() as db:
        m = one(db, "SELECT score FROM mastery WHERE profile_id=? AND skill_id='os'", (client.headers["X-Profile-Id"],))
    assert m["score"] < 0.5


def test_missing_profile_header_rejected():
    with TestClient(app) as c:
        assert c.post("/api/library/studied", json={"key": "os/deadlocks"}).status_code == 400
