import time

import pytest

from app import db
from app.services import exam, knowledge, learner, planner, tutor, ingest
from app.services.retrieval import tokenize


@pytest.fixture(autouse=True, scope="module")
def _init(client):
    yield


def test_mastery_evidence_and_decay():
    now = time.time()
    fresh = [{"score": 1.0, "difficulty": "medium", "ts": now}] * 5
    old = [{"score": 1.0, "difficulty": "medium", "ts": now - 90 * 86400}] * 5
    none = learner.mastery_from([], None, now)
    assert none["mastery"] == 0.3 and none["status"] == "unknown"
    mf, mo = learner.mastery_from(fresh, None, now), learner.mastery_from(old, None, now)
    assert mf["mastery"] > 0.8 > mo["mastery"] > 0.3     # decays toward the prior
    bad = learner.mastery_from([{"score": 0.0, "difficulty": "hard", "ts": now}] * 4, None, now)
    assert bad["status"] == "weak" and bad["mastery"] < 0.1
    assert learner.mastery_from(fresh, 0.0, now)["mastery"] < mf["mastery"]


def test_prerequisite_gap_recommendation():
    pid = learner.create_profile("t-gap")["id"]
    for _ in range(5):
        learner.record_attempt(pid, "cn", "subnetting", 0.0, "mcq", None, "medium", "host-count")
    rec = learner.recommend_next(pid, "cn")
    assert rec["prerequisite_gap"] is not None
    assert rec["topic_id"] in ("binary", "ip-addressing")      # fix foundations, not subnetting itself
    assert any("Prerequisite gap" in w for w in rec["why"])
    # when the foundation itself is the weak one it is recommended directly
    for _ in range(6):
        learner.record_attempt(pid, "cn", "binary", 0.0, "mcq", None, "medium", "binary-conv")
    assert learner.recommend_next(pid, "cn")["topic_id"] in ("binary", "ip-addressing")


def test_demo_profile_is_synthetic_and_resettable():
    learner.ensure_profiles()
    n = db.q1("SELECT COUNT(*) c FROM attempts WHERE profile_id='demo'")["c"]
    assert n > 30 and db.q1("SELECT COUNT(*) c FROM attempts WHERE profile_id='demo' AND synthetic=0")["c"] == 0
    assert learner.get_profile("demo")["demo"] == 1
    assert db.q1("SELECT COUNT(*) c FROM attempts WHERE profile_id=?", (learner.create_profile('fresh')['id'],))['c'] == 0
    wk = [w["topic_id"] for w in learner.weak_topics("demo", "cn", 5)]
    assert "subnetting" in wk


def test_quiz_is_adaptive_to_weak_topics():
    counts = {}
    for seed in range(12):
        qz = exam.generate_quiz("demo", "cn", 8, seed=seed, types=["mcq"])
        for q in qz["questions"]:
            counts[q["topic_id"]] = counts.get(q["topic_id"], 0) + 1
    weak = sum(counts.get(t, 0) for t in ("subnetting", "binary", "congestion", "error-detection"))
    strong = sum(counts.get(t, 0) for t in ("layering", "dns", "http", "udp"))
    assert weak > strong


def test_quiz_filters_and_no_answers_leak():
    qz = exam.generate_quiz("me", "cn", 5, topics=["tcp"], types=["mcq"], difficulty="easy", adaptive=False)
    assert all(q["topic_id"] == "tcp" and q["difficulty"] == "easy" for q in qz["questions"])
    assert all("answer" not in q and "explanation" not in q for q in qz["questions"])
    with pytest.raises(ValueError):
        exam.generate_quiz("me", "cn", 5, topics=["nope"])


def test_flashcard_sm2():
    pid = learner.create_profile("t-cards")["id"]
    exam.build_deck(pid, "cn", ["tcp"], limit=5)
    c = exam.due_cards(pid, "cn")[0]
    r1 = exam.review_card(pid, c["id"], 2)
    r2 = exam.review_card(pid, c["id"], 3)
    assert r1["interval_days"] == 1 and r2["interval_days"] == 3
    assert exam.review_card(pid, c["id"], 0)["reps"] == 0


def test_plan_prioritises_weak_and_respects_time():
    pid = "demo"
    learner.update_profile(pid, time.strftime("%Y-%m-%d", time.localtime(time.time() + 12 * 86400)), 45)
    p = planner.build_plan(pid, "cn")
    sess = p["sessions"]
    assert sess and max(s["minutes"] for s in sess) <= 45
    per_day = {}
    for s in sess:
        per_day[s["day"]] = per_day.get(s["day"], 0) + s["minutes"]
    assert max(per_day.values()) <= 45
    mins = {}
    for s in sess:
        mins[s["topic_id"]] = mins.get(s["topic_id"], 0) + s["minutes"]
    assert mins.get("subnetting", 0) > mins.get("layering", 0)
    order = [s["topic_id"] for s in sess if s["kind"] in ("learn", "practice")]
    assert order.index("binary") < order.index("subnetting")   # prerequisites first
    s0 = sess[0]
    planner.complete_session(pid, s0["id"])
    again = planner.build_plan(pid, "cn")
    assert any(s["id"] == s0["id"] and s["status"] == "done" for s in planner.get_plan(pid, "cn")["sessions"])
    assert again["summary"]["days"] >= 1


def test_tokenize_stopwords():
    assert "subnet" in tokenize("What are the subnets of this network?")


def test_teach_modes_offline_use_real_notes():
    t = knowledge.topic("cn", "tcp")
    for m in ("explain", "analogy", "diagram", "exam", "revision"):
        out = tutor.teach(t, m)
        assert out["sections"] and out["offline"]
    cmp_ = tutor.teach(t, "compare", other=knowledge.topic("cn", "udp"))
    assert any("UDP" in (s["heading"] or "") for s in cmp_["sections"])
    assert tutor.teach(knowledge.topic("cn", "dns"), "diagram")["diagram"] == "dns"


def test_socratic_evaluator_adapts():
    t = knowledge.topic("cn", "subnetting")
    good = tutor.socratic_evaluate(t, "Subnetting borrows host bits to make smaller networks; mask has n ones, block size is 256 minus the mask octet, hosts are 2^(32-n) - 2, VLSM allocates the largest first and CIDR aggregation shrinks routing tables.")
    bad = tutor.socratic_evaluate(t, "It is about wires")
    assert good["understood"] and not bad["understood"]
    assert "harder" in tutor.socratic_next(t, good, 1)["feedback"]
    assert tutor.socratic_next(t, bad, 1)["question"].startswith("You are close")
