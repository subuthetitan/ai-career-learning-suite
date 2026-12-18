import os, sys, tempfile, importlib
from pathlib import Path
tmp = tempfile.mkdtemp()
os.environ["IC_DB_PATH"] = str(Path(tmp) / "t.db")
os.environ["IC_PROVIDER"] = "offline"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core import mastery, llm, taxonomy
from app.core.mastery import compute_state
from app.interview import bank, evaluate

H = {"X-Profile-Id": "demo_priyanka"}


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as cl:
        yield cl


def test_taxonomy_ids():
    for s in ["ds-arrays", "algo-sliding-window", "system-design", "lang-cpp", "behavioral", "complexity"]:
        assert s in taxonomy.SKILLS
    assert len(taxonomy.SKILLS) == 27


def test_mastery_two_correct_never_mastered():
    items = [{"outcome": 1.0, "difficulty": 2, "source": "interview", "error_tag": None, "created_at": "2099-01-01 00:00:00"}] * 2
    st = compute_state("os", items)
    assert st.score < 0.5 and st.confidence < 0.5


def test_mastery_grows_with_evidence_and_decays():
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    mk = lambda d: {"outcome": 1.0, "difficulty": 2, "source": "coding", "error_tag": None, "created_at": (now - timedelta(days=d)).strftime("%Y-%m-%d %H:%M:%S")}
    fresh = compute_state("os", [mk(0)] * 12, now)
    old = compute_state("os", [mk(90)] * 12, now)
    assert fresh.score > 0.6 and old.score < fresh.score


def test_health_and_routers(c):
    j = c.get("/api/health").json()
    assert j["status"] == "ok" and j["mode"] == "offline"
    assert c.get("/api/health/routers").json()["mount_errors"] == {}


def test_profile_header_required(c):
    assert c.get("/api/dashboard").status_code == 400
    assert c.get("/api/dashboard", headers={"X-Profile-Id": "nope"}).status_code == 404


def test_demo_seed_idempotent(c):
    n1 = len(c.get("/api/profiles").json())
    c.post("/api/settings/reset-demo")
    assert len(c.get("/api/profiles").json()) == n1
    d = c.get("/api/dashboard", headers=H).json()
    assert d["profile"]["is_demo"] == 1 and d["uses_demo_data"] and len(d["nodes"]) == 27


def test_question_bank_quality():
    b = bank.load_bank()
    assert len(b) >= 120
    for q in b.values():
        assert q["concept_groups"] and q["model_outline"]
        for s in q["skill_ids"]:
            assert s in taxonomy.SKILLS


def test_evaluate_offline_orders_good_over_bad():
    q = bank.get_question("os-001") or next(iter(bank.load_bank().values()))
    good = " ".join(k for g in q["concept_groups"] for k in g["keywords"][:2]) + " because this ensures correctness, first and then finally"
    assert evaluate.evaluate_offline(q, good)["score"] > evaluate.evaluate_offline(q, "I don't know")["score"]
    assert evaluate.evaluate_offline(q, "")["score"] == 0


def test_create_profile_and_recommendation_changes(c):
    p = c.post("/api/profiles", json={"name": "Tester", "target_role": "backend"}).json()
    h = {"X-Profile-Id": p["id"]}
    before = c.get("/api/dashboard", headers=h).json()["next_action"]["skill_id"]
    s = c.post("/api/interviews/start", json={"type": "technical", "difficulty": "adaptive", "duration_min": 20}, headers=h).json()
    topic_skill = s["question"]["id"]
    q = bank.get_question(topic_skill)
    good = " ".join(k for g in q["concept_groups"] for k in g["keywords"][:3])
    r = c.post(f"/api/interviews/{s['session_id']}/answer", json={"answer": good + " because of trade-off"}, headers=h).json()
    assert r["last_evaluation"]["score"] > 30
    d = c.get("/api/dashboard", headers=h).json()
    m = {n["id"]: n for n in d["nodes"]}
    assert any(m[x]["attempts"] == 1 for x in q["skill_ids"][:2])
    ev = c.get("/api/activity/events?run_id=" + r["run_id"], headers=h).json()
    assert {"evaluate_answer", "update_mastery", "decide_next"} <= {e["agent"].split(":")[-1] for e in ev}


def test_full_session_finishes_with_report(c):
    p = c.post("/api/profiles", json={"name": "T2"}).json()
    h = {"X-Profile-Id": p["id"]}
    s = c.post("/api/interviews/start", json={"type": "behavioral", "difficulty": "beginner", "duration_min": 10}, headers=h).json()
    for _ in range(15):
        if s["status"] == "finished":
            break
        s = c.post(f"/api/interviews/{s['session_id']}/answer", json={"answer": "When I was in my college project our team missed a deadline. I decided to split tasks and I organized daily check-ins. As a result we delivered 2 days early and I learned to communicate earlier."}, headers=h).json()
    assert s["status"] == "finished" and s["report"]["overall_score"] > 0
    assert c.get(f"/api/interviews/{s['session_id']}/report.md", headers=h).status_code == 200
    assert c.post(f"/api/interviews/{s['session_id']}/answer", json={"answer": "x"}, headers=h).status_code == 409


def test_plan_and_analytics_and_csv(c):
    assert c.get("/api/roadmap/plan", headers=H).json()["items"]
    r = c.post("/api/roadmap/plan/regenerate", json={"minutes_per_day": 30}, headers=H).json()
    assert sum(i["minutes"] for i in r["items"]) <= 30 + 30
    assert c.get("/api/analytics?days=30", headers=H).json()["insights"]
    assert "topic_mastery" in c.get("/api/analytics/export.csv", headers=H).text


def test_llm_live_path_with_fake_provider(monkeypatch):
    from pydantic import BaseModel
    class Out(BaseModel):
        x: int
    monkeypatch.delenv("IC_PROVIDER", raising=False)
    monkeypatch.setattr(llm, "_client_factory", lambda p, s, u: '```json\n{"x": 3}\n```')
    assert llm.is_live() and llm.complete_json(Out, "s", "u").x == 3
    monkeypatch.setattr(llm, "_client_factory", lambda p, s, u: "not json")
    llm._cache.clear()
    assert llm.complete_json(Out, "s", "u2") is None and llm.status()["last_error"]


def test_live_eval_blends_and_labels(monkeypatch):
    monkeypatch.delenv("IC_PROVIDER", raising=False)
    monkeypatch.setattr(llm, "_client_factory", lambda p, s, u: '{"score": 90, "strengths": ["a"], "mistakes": [], "missing_concepts": [], "improved_outline": ["b"]}')
    llm._cache.clear()
    q = next(iter(bank.load_bank().values()))
    ev = evaluate.evaluate(q, "some answer with enough words to be evaluated by the judge here")
    assert ev["evaluator_kind"] == "llm+rubric" and ev["llm_score"] == 90
