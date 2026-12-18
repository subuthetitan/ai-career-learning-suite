"""Coding Arena / Algorithm Studio API integration tests (temp SQLite DB, offline provider)."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
_tmp = tempfile.mkdtemp(prefix="icb_test_")
os.environ["IC_DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["IC_PROVIDER"] = "offline"
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core import llm
from app.coding import service as svc

SOL = {"insert-slot": "def insert_slot(sorted_nums, target):\n    import bisect\n    return bisect.bisect_left(sorted_nums, target)\n"}


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as cl:
        r = cl.post("/api/profiles", json={"name": "Coder Test"})
        assert r.status_code == 200, r.text
        cl.headers.update({"X-Profile-Id": r.json()["id"]})
        yield cl


def mastery(c, skill):
    from app.core.db import get_db, one
    with get_db() as db:
        return one(db, "SELECT * FROM mastery WHERE profile_id=? AND skill_id=?", (c.headers["X-Profile-Id"], skill))


def test_mounted(c):
    assert "coding" not in c.get("/api/health/routers").json()["mount_errors"]
    assert "algo" not in c.get("/api/health/routers").json()["mount_errors"]


def test_languages_honest(c):
    langs = {l["id"]: l for l in c.get("/api/coding/languages").json()}
    assert langs["python"]["enabled"]
    for k in ("java", "cpp"):
        assert not langs[k]["enabled"] and langs[k]["reason"]


def test_problem_list_and_detail_hide_hidden_tests(c):
    ps = c.get("/api/coding/problems").json()
    assert len(ps) >= 30
    d = c.get("/api/coding/problems/insert-slot").json()
    assert d["starter"]["python"].startswith("from typing") and d["hidden_test_count"] > 5 and len(d["public_tests"]) >= 2
    assert "ref" not in d and "explanation" not in d
    assert c.get("/api/coding/problems/nope").status_code == 404


def test_run_wrong_then_submit_correct_updates_mastery(c):
    before = mastery(c, "algo-binary-search")
    r = c.post("/api/coding/run", json={"problem_id": "insert-slot", "language": "python", "code": "def insert_slot(sorted_nums, target):\n    return 0\n"}).json()
    assert r["status"] == "Wrong Answer" and r["kind"] == "run" and r["tests"][0]["status"] in ("pass", "fail")
    assert mastery(c, "algo-binary-search") == before  # Run never records mastery
    s = c.post("/api/coding/submit", json={"problem_id": "insert-slot", "language": "python", "code": SOL["insert-slot"], "elapsed_s": 300}).json()
    assert s["status"] == "Accepted" and s["passed"] == s["total"] > 8
    assert s["progress"]["solved"] and s["mastery"][0]["skill_id"] in ("algo-binary-search", "ds-arrays")
    after = mastery(c, "algo-binary-search")
    assert after["attempts"] == 1 and after["score"] > 0
    hidden = [t for t in s["tests"] if t["hidden"]]
    assert hidden and all("expected" not in t and "actual" not in t for t in hidden)
    ev = c.get("/api/activity/events") if False else None


def test_failed_submit_records_low_outcome_with_error_tag(c):
    s = c.post("/api/coding/submit", json={"problem_id": "bracket-check", "language": "python", "code": "def brackets_ok(code):\n    return True\n"}).json()
    assert s["status"] == "Wrong Answer" and s["outcome"] < 0.5 and s["error_tag"] in ("wrong-answer", "missed-edge-case")
    m = mastery(c, "ds-stacks-queues")
    assert m["attempts"] == 1


def test_runtime_error_and_timeout_reported(c):
    r = c.post("/api/coding/submit", json={"problem_id": "bracket-check", "language": "python", "code": "def brackets_ok(code):\n    return 1/0\n"}).json()
    assert r["status"] == "Runtime Error" and "ZeroDivisionError" in r["tests"][0]["error"]
    r = c.post("/api/coding/run", json={"problem_id": "bracket-check", "language": "python", "code": "def brackets_ok(code):\n    while True: pass\n"}).json()
    assert r["status"] == "Time Limit Exceeded"


def test_disabled_language_rejected(c):
    r = c.post("/api/coding/run", json={"problem_id": "insert-slot", "language": "cpp", "code": "int main(){}"})
    assert r.status_code == 422 and "disabled" in r.json()["detail"]


def test_hints_progressive_and_gated(c):
    h1 = c.post("/api/coding/hint", json={"problem_id": "fast-power-mod", "level": 1}).json()
    assert h1["source"] == "curated" and h1["level"] == 1
    locked = c.post("/api/coding/hint", json={"problem_id": "fast-power-mod", "level": 4}).json()
    assert locked["locked"] is True and "text" not in locked
    ok = c.post("/api/coding/hint", json={"problem_id": "fast-power-mod", "level": 4, "confirm": True}).json()
    assert "log" in ok["text"].lower() or len(ok["text"]) > 50
    # hints used are reflected on later evidence
    s = c.post("/api/coding/submit", json={"problem_id": "fast-power-mod", "language": "python", "code": "def power_mod(base, exp, mod):\n    return pow(base, exp, mod)\n"}).json()
    assert s["status"] == "Accepted" and s["outcome"] < 1.0


def test_live_hint_uses_provider_and_rejects_code_leaks(c, monkeypatch):
    calls = []
    def fake(p, system, user):
        calls.append(user)
        return '{"hint": "Think about which side of the window is still valid after each step."}'
    monkeypatch.setenv("IC_PROVIDER", "")
    monkeypatch.setattr(llm, "_client_factory", fake)
    h = c.post("/api/coding/hint", json={"problem_id": "best-k-window", "level": 2, "code": "def best_window_sum(readings, k):\n    return 0  # attempt\n"}).json()
    assert h["source"] == "ai" and calls
    monkeypatch.setattr(llm, "_client_factory", lambda p, s, u: '{"hint": "Just use def best_window_sum(...): return max(...)"}')
    llm._cache.clear()
    h = c.post("/api/coding/hint", json={"problem_id": "best-k-window", "level": 2, "code": "def best_window_sum(readings, k):\n    return 1  # other\n"}).json()
    assert h["source"] == "curated"


def test_attempts_and_progress(c):
    a = c.get("/api/coding/attempts?problem_id=insert-slot").json()
    assert len(a) >= 2 and a[0]["kind"] == "submit"
    ps = {p["id"]: p for p in c.get("/api/coding/problems").json()}
    assert ps["insert-slot"]["progress"]["solved"] and not ps["bst-check"]["progress"]["solved"]


def test_recommend_returns_problems_with_reasons(c):
    rec = c.get("/api/coding/recommend?limit=3").json()
    assert len(rec) == 3 and all(r["kind"] == "problem" and r["why"] and r["problem"]["id"] for r in rec)
    assert len({r["ref"] for r in rec}) == 3


def test_for_skill(c):
    r = c.get("/api/coding/for-skill/algo-dp").json()
    assert r and all("algo-dp" in p["skills"] for p in r)


def test_events_and_activity_written(c):
    from app.core.db import get_db, rows
    with get_db() as db:
        ev = rows(db, "SELECT agent, tool, summary FROM agent_events WHERE profile_id=?", (c.headers["X-Profile-Id"],))
        act = rows(db, "SELECT kind, minutes FROM activity_log WHERE profile_id=?", (c.headers["X-Profile-Id"],))
    assert any(e["agent"] == "Code Judge" and "tests passed" in e["summary"] for e in ev)
    assert any(e["agent"] == "Mastery Updater" for e in ev) and any(a["kind"] == "coding" for a in act)


def test_algo_catalog_and_studied_evidence_is_light_and_capped(c):
    cat = c.get("/api/algo/catalog").json()
    assert {a["id"] for a in cat} >= {"binary-search", "dijkstra", "bfs", "stack"} and all(a["problems"] for a in cat)
    r = c.post("/api/algo/studied", json={"algo_id": "dijkstra", "steps_viewed": 2, "total_steps": 40}).json()
    assert r["recorded"] is False
    r = c.post("/api/algo/studied", json={"algo_id": "dijkstra", "steps_viewed": 40, "total_steps": 40}).json()
    assert r["recorded"] is True
    m1 = mastery(c, "ds-graphs")["score"]
    r2 = c.post("/api/algo/studied", json={"algo_id": "dijkstra", "steps_viewed": 40, "total_steps": 40}).json()
    assert r2["recorded"] is False and mastery(c, "ds-graphs")["score"] == m1
    assert m1 < 0.25  # self-study alone can never look like mastery


def test_validation(c):
    assert c.post("/api/coding/run", json={"problem_id": "insert-slot", "language": "python", "code": "x" * 70000}).status_code == 422
    assert c.post("/api/coding/run", json={"problem_id": "insert-slot", "language": "python", "code": "pass"}, headers={"X-Profile-Id": "ghost"}).status_code == 404
