import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

import pytest

from app.design.evaluator import evaluate_design
from app.design.scenarios import SCENARIOS, derive_estimates, get_scenario, COMPONENT_TYPES

GOOD_RATIONALE = (
    "I chose a relational database because correctness matters more than raw write speed; the alternative, "
    "a NoSQL store, would trade consistency for scale we do not need. Reads are cached with a short TTL so data may "
    "be briefly stale, but critical reads go to the database. Timeouts and retries protect each dependency, with "
    "idempotent writes and a fallback when the queue is down. Auth uses tokens over TLS. At about 100 QPS peak a "
    "single region is enough; the main bottleneck would be the database, so replicas are added. Cost stays low."
)


def ref_design(s):
    r = s["reference"]
    return {"nodes": r["nodes"], "edges": r["edges"]}


def test_at_least_eight_scenarios_with_required_fields():
    assert len(SCENARIOS) >= 8
    ids = [s["id"] for s in SCENARIOS]
    assert len(set(ids)) == len(ids)
    for s in SCENARIOS:
        for k in ("functional", "non_functional", "scale", "latency_target_ms", "constraints", "prompts", "needs", "reference"):
            assert s[k], (s["id"], k)
        for n in s["reference"]["nodes"]:
            assert n["type"] in COMPONENT_TYPES, (s["id"], n["type"])
        node_ids = {n["id"] for n in s["reference"]["nodes"]}
        for e in s["reference"]["edges"]:
            assert e["source"] in node_ids and e["target"] in node_ids, (s["id"], e)


def test_qps_math():
    est = derive_estimates({"dau": 86_400, "actions_per_user_per_day": 10, "read_write_ratio": 9, "peak_factor": 2,
                            "avg_object_kb": 1, "retention_years": 1})
    assert est["avg_qps"] == 10.0
    assert est["peak_qps"] == 20.0
    assert est["write_qps"] == 2.0 and est["read_qps"] == 18.0
    assert len(est["steps"]) == 5


@pytest.mark.parametrize("s", SCENARIOS, ids=lambda s: s["id"])
def test_reference_architectures_score_well(s):
    res = evaluate_design(s, ref_design(s), GOOD_RATIONALE)
    assert res["overall"] >= 80, [f["check_id"] for f in res["findings"]]
    assert not [f for f in res["findings"] if f["severity"] == "critical"]


@pytest.mark.parametrize("s", SCENARIOS, ids=lambda s: s["id"])
def test_empty_design_scores_zero(s):
    res = evaluate_design(s, {"nodes": [], "edges": []}, "")
    assert res["overall"] == 0
    assert any(f["check_id"] == "has_client" for f in res["findings"])


def test_client_not_connected_is_critical_and_capped():
    s = get_scenario("url-shortener")
    d = ref_design(s)
    d = {"nodes": d["nodes"], "edges": [e for e in d["edges"] if e["source"] != "c"]}
    res = evaluate_design(s, d, GOOD_RATIONALE)
    ids = {f["check_id"] for f in res["findings"]}
    assert "client_reaches_backend" in ids
    assert res["overall"] <= 40 and res["overall_capped_by_critical"]


def test_missing_db_flagged():
    s = get_scenario("url-shortener")
    d = ref_design(s)
    nodes = [n for n in d["nodes"] if n["type"] not in ("sql_db",)]
    ids_kept = {n["id"] for n in nodes}
    edges = [e for e in d["edges"] if e["source"] in ids_kept and e["target"] in ids_kept]
    res = evaluate_design(s, {"nodes": nodes, "edges": edges}, GOOD_RATIONALE)
    assert "persistent_storage" in {f["check_id"] for f in res["findings"]}


def test_small_system_not_penalised_for_lacking_microservices():
    s = get_scenario("campus-event-registration")
    simple = {
        "nodes": [
            {"id": "c", "type": "client", "label": "Browser", "config": {}},
            {"id": "a", "type": "app_server", "label": "App", "config": {}},
            {"id": "d", "type": "sql_db", "label": "DB", "config": {"entities": "events, registrations", "backup": True}},
            {"id": "q", "type": "queue", "label": "Mail", "config": {"retry": True}},
            {"id": "w", "type": "worker", "label": "Mailer", "config": {}},
            {"id": "u", "type": "auth", "label": "SSO", "config": {}},
        ],
        "edges": [{"source": "c", "target": "a"}, {"source": "a", "target": "d"}, {"source": "a", "target": "q"},
                  {"source": "q", "target": "w"}, {"source": "a", "target": "u"}],
    }
    res = evaluate_design(s, simple, GOOD_RATIONALE)
    ids = {f["check_id"] for f in res["findings"]}
    assert not ids & {"spof_front", "spof_data", "cdn_for_media", "stateless_scale", "monitoring_present", "cache_for_reads"}
    assert res["overall"] >= 80


def test_same_simple_design_penalised_at_large_scale():
    s = get_scenario("realtime-chat")
    simple = {
        "nodes": [
            {"id": "c", "type": "client", "label": "App", "config": {}},
            {"id": "a", "type": "app_server", "label": "Server", "config": {}},
            {"id": "d", "type": "sql_db", "label": "DB", "config": {}},
        ],
        "edges": [{"source": "c", "target": "a"}, {"source": "a", "target": "d"}],
    }
    res = evaluate_design(s, simple, "")
    ids = {f["check_id"] for f in res["findings"]}
    assert {"spof_front", "spof_data", "async_needed", "realtime_channel", "rationale_present"} <= ids
    assert res["overall"] < 50
    assert res["improvements"] and res["followup_questions"]


def test_queue_without_worker_and_lb_with_replicas():
    s = get_scenario("url-shortener")
    d = {
        "nodes": [
            {"id": "c", "type": "client", "label": "B", "config": {}},
            {"id": "a", "type": "app_server", "label": "A", "config": {"replicas": 3}},
            {"id": "d", "type": "sql_db", "label": "D", "config": {"entities": "x"}},
            {"id": "q", "type": "queue", "label": "Q", "config": {}},
        ],
        "edges": [{"source": "c", "target": "a"}, {"source": "a", "target": "d"}, {"source": "a", "target": "q"}],
    }
    ids = {f["check_id"] for f in evaluate_design(s, d, "")["findings"]}
    assert "queue_has_consumer" in ids and "lb_for_replicas" in ids and "queue_retry" in ids


def test_evaluation_is_deterministic_and_dimensions_present():
    s = get_scenario("food-ordering")
    a = evaluate_design(s, ref_design(s), GOOD_RATIONALE)
    b = evaluate_design(s, ref_design(s), GOOD_RATIONALE)
    assert a == b
    assert [d["id"] for d in a["dimensions"]] == ["requirements", "bottlenecks", "scalability", "availability",
                                                 "consistency", "data_model", "security", "redundancy",
                                                 "failure_handling", "tradeoffs"]


def test_reference_overlay_lists_missing_components():
    s = get_scenario("file-sharing")
    d = {"nodes": [{"id": "c", "type": "client", "label": "B", "config": {}}, {"id": "a", "type": "app_server", "label": "A", "config": {}}], "edges": [{"source": "c", "target": "a"}]}
    res = evaluate_design(s, d, "")
    assert "object_storage" in res["reference_overlay"]["missing_types"]
    assert res["reference_overlay"]["nodes"]
