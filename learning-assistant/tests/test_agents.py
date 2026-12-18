from app import agents
from app.services import exam, learner


def _names(f):
    return [e["agent"] for e in f["events"]]


def test_ask_path_without_material_skips_tutor_and_assessment():
    f = agents.run(profile_id="me", subject_id="cn", question="zzzz qqqq xxxx", mode="ask")
    assert _names(f) == ["Learner Profile Agent", "Retrieval Agent", "Retrieval Agent"]
    assert f["answer"]["kind"] == "not-found"
    assert "NOTHING RELEVANT" in f["events"][1]["summary"]


def test_assess_path_correct_answers_go_straight_to_curriculum():
    pid = learner.create_profile("agent-ok")["id"]
    qs = [q for q in exam.all_questions("cn") if q["type"] == "mcq" and q["topic_id"] == "udp"][:3]
    f = agents.run(profile_id=pid, subject_id="cn", answers={q["id"]: q["answer"] for q in qs})
    assert f["understood"] is True and f.get("remediation") is None
    assert _names(f) == ["Learner Profile Agent", "Assessment Agent", "Mastery Update Agent", "Curriculum Planning Agent", "Revision Agent"]
    d = f["deltas"][0]
    assert d["topic_id"] == "udp" and d["after"] > d["before"]


def test_assess_path_wrong_answers_trigger_bounded_remediation_and_prereq_check():
    pid = learner.create_profile("agent-bad")["id"]
    qs = [q for q in exam.all_questions("cn") if q["type"] == "mcq" and q["topic_id"] == "subnetting"][:4]
    wrong = {q["id"]: (q["answer"] + 1) % len(q["options"]) for q in qs}
    f = agents.run(profile_id=pid, subject_id="cn", answers=wrong)
    assert f["understood"] is False and f["remediation"]["round"] == 1
    assert _names(f).count("Tutor Agent") == 1 and "Curriculum Planning Agent" in _names(f)
    assert f["remediation"]["topic_id"] == "subnetting"
    assert f["remediation"]["prerequisite_gap"], "unseen prerequisites of a failed topic must be reported"
    assert f["revision"]["flashcards_added"] == 4
    # remediation is bounded
    f2 = agents.run(profile_id=pid, subject_id="cn", answers=wrong, remediation_round=agents.MAX_REMEDIATION)
    assert "Tutor Agent" not in _names(f2) and f2.get("remediation") is None


def test_events_are_real_timings_and_graph_compiles_with_limits():
    f = agents.run(profile_id="demo", subject_id="cn", question="What is subnetting and CIDR?", mode="ask")
    assert all(isinstance(e["duration_ms"], float) and e["tool"] for e in f["events"])
    assert f["events"][0]["detail"]["weak"]
    assert agents.RECURSION_LIMIT <= 30 and agents.MAX_REMEDIATION == 2


def test_node_error_becomes_event_and_ends_cleanly():
    f = agents.run(profile_id="me", subject_id="cn", topic_id="nonexistent", mode="explain")
    assert f.get("error") and any(e["status"] == "error" for e in f["events"])
