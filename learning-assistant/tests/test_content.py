import ipaddress
import re

from app.content.topics_cn import TOPICS, TOPIC_BY_ID
from app.services import exam


def test_topics_complete_and_acyclic():
    assert len(TOPICS) >= 25
    for t in TOPICS:
        for k in ("explanation", "example", "mistakes", "revision", "exam"):
            assert t[k], (t["id"], k)
        for p in t["prereqs"]:
            assert p in TOPIC_BY_ID
    seen, stack = set(), set()

    def dfs(x):
        assert x not in stack, "cycle"
        if x in seen:
            return
        stack.add(x)
        for p in TOPIC_BY_ID[x]["prereqs"]:
            dfs(p)
        stack.discard(x)
        seen.add(x)
    for t in TOPICS:
        dfs(t["id"])
    # required prerequisite chain from the brief
    assert "binary" in TOPIC_BY_ID["ip-addressing"]["prereqs"]
    assert "ip-addressing" in TOPIC_BY_ID["subnetting"]["prereqs"]


def test_required_topics_present():
    need = {"http", "dns", "ftp", "smtp", "tcp", "udp", "congestion", "flow-control", "ip-addressing", "subnetting", "routing-dv",
            "routing-ls", "icmp", "nat", "ethernet", "error-detection", "mac-arp", "lan-switching", "physical", "encryption", "firewall", "tls"}
    assert need <= set(TOPIC_BY_ID)


def test_question_bank_size_and_integrity():
    qs = exam.all_questions("cn")
    assert len(qs) >= 150
    ids = [q["id"] for q in qs]
    assert len(ids) == len(set(ids))
    for q in qs:
        assert q["topic_id"] in TOPIC_BY_ID
        assert q["difficulty"] in ("easy", "medium", "hard") and q["marks"] in (2, 5, 10)
        if q["type"] == "mcq":
            assert 2 <= len(q["options"]) <= 5 and 0 <= q["answer"] < len(q["options"]) and q["explanation"]
            assert len(set(q["options"])) == len(q["options"])
        else:
            assert q["rubric"] and q["model_answer"]
    stats = exam.bank_stats("cn")
    assert stats["by_type"]["mcq"] >= 100 and stats["by_type"]["short"] + stats["by_type"].get("long", 0) >= 20


def test_numeric_mcqs_verified_independently():
    by = {q["question"]: q for q in exam.all_questions("cn")}
    q = by["The network address of 192.168.10.77/26 is:"]
    assert q["options"][q["answer"]] == str(ipaddress.ip_interface("192.168.10.77/26").network.network_address)
    q = by["The broadcast address of 192.168.10.77/26 is:"]
    assert q["options"][q["answer"]] == str(ipaddress.ip_network("192.168.10.64/26").broadcast_address)
    q = by["The last usable host of 10.0.0.0/20 is:"]
    assert q["options"][q["answer"]] == str(list(ipaddress.ip_network("10.0.0.0/20").hosts())[-1])
    q = by["The number of usable hosts in a /27 subnet is:"]
    assert int(q["options"][q["answer"]]) == 2 ** 5 - 2
    q = by["A channel has bandwidth 4 kHz and SNR 255 (linear). Its Shannon capacity is:"]
    assert q["options"][q["answer"]] == "32 kbps"
    q = by["CIDR aggregation of 192.168.0.0/24 and 192.168.1.0/24 gives:"]
    assert q["options"][q["answer"]] == str(ipaddress.collapse_addresses([ipaddress.ip_network("192.168.0.0/24"), ipaddress.ip_network("192.168.1.0/24")]).__next__())


def test_every_rubric_model_answer_scores_high():
    for q in exam.all_questions("cn"):
        if q["type"] != "mcq":
            g = exam.grade_written_offline(q, q["model_answer"])
            assert g["score"] >= 0.75, (q["id"], g["missed"])
            assert exam.grade_written_offline(q, "I do not know")["score"] < 0.5, q["id"]
