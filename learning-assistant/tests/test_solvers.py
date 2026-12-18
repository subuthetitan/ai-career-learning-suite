import ipaddress
import math
import random

import networkx as nx
import pytest

from app import solvers


def test_subnet_matches_ipaddress_module_random():
    rnd = random.Random(5)
    for _ in range(200):
        ip = ".".join(str(rnd.randint(0, 255)) for _ in range(4))
        p = rnd.randint(8, 30)
        r = solvers.subnet_info(f"{ip}/{p}")["result"]
        n = ipaddress.ip_network(f"{ip}/{p}", strict=False)
        assert r["network"] == str(n.network_address)
        assert r["broadcast"] == str(n.broadcast_address)
        assert r["mask"] == str(n.netmask)
        assert r["usable_hosts"] == n.num_addresses - 2
        hosts = list(n.hosts()) if n.num_addresses <= 4096 else None
        if hosts:
            assert r["first_host"] == str(hosts[0]) and r["last_host"] == str(hosts[-1])


def test_known_subnet_example():
    r = solvers.subnet_info("192.168.10.77/26")["result"]
    assert (r["network"], r["broadcast"], r["usable_hosts"]) == ("192.168.10.64", "192.168.10.127", 62)
    assert r["class"] == "C"


def test_mask_form_and_errors():
    assert solvers.subnet_info("10.1.2.3 255.255.0.0")["result"]["prefix"] == 16
    for bad in ("300.1.1.1/24", "10.0.0.1/33", "10.0.0/24", "10.0.0.1 255.0.255.0"):
        with pytest.raises(solvers.SolverError):
            solvers.subnet_info(bad)


def test_split_matches_ipaddress():
    r = solvers.subnet_split("192.168.10.0/24", 4)["result"]
    exp = [str(s) for s in ipaddress.ip_network("192.168.10.0/24").subnets(new_prefix=26)]
    assert [s["network"] for s in r["subnets"]] == exp
    assert r["hosts_per_subnet"] == 62
    r5 = solvers.subnet_split("10.0.0.0/16", 5)["result"]
    assert r5["new_prefix"] == 19 and r5["subnet_count"] == 8


def test_vlsm_book_example():
    r = solvers.vlsm("172.16.0.0/22", [200, 400, 50, 100])["result"]["allocations"]
    assert [a["network"] for a in r] == ["172.16.0.0/23", "172.16.2.0/24", "172.16.3.0/25", "172.16.3.128/26"]
    with pytest.raises(solvers.SolverError):
        solvers.vlsm("10.0.0.0/24", [200, 200])


def _crc_ref(data, gen):
    r = len(gen) - 1
    a = int(data + "0" * r, 2)
    g = int(gen, 2)
    while a.bit_length() >= len(gen):
        a ^= g << (a.bit_length() - len(gen))
    return bin(a)[2:].zfill(r)


def test_crc_random_vs_reference_and_roundtrip():
    rnd = random.Random(9)
    for _ in range(200):
        data = "".join(rnd.choice("01") for _ in range(rnd.randint(4, 24)))
        gen = "1" + "".join(rnd.choice("01") for _ in range(rnd.randint(2, 6)))
        r = solvers.crc_divide(data, gen)["result"]
        assert r["remainder"] == _crc_ref(data, gen)
        assert solvers.crc_check(r["codeword"], gen)["result"]["valid"]
        flipped = list(r["codeword"])
        flipped[0] = "0" if flipped[0] == "1" else "1"
        # a single bit error is always detected when the generator has >= 2 terms with x^0 term
        if gen[-1] == "1":
            assert not solvers.crc_check("".join(flipped), gen)["result"]["valid"]


def test_crc_textbook():
    r = solvers.crc_divide("1101011011", "10011")["result"]
    assert r["remainder"] == "1110" and r["codeword"] == "11010110111110"
    with pytest.raises(solvers.SolverError):
        solvers.crc_divide("12", "101")


def test_checksum_and_parity():
    r = solvers.internet_checksum(["4500", "003C", "1C46", "4000", "4006", "0000", "AC10", "0A63", "AC10", "0A0C"])["result"]
    assert r["checksum"] == "B1E6"  # well-known IPv4 header example
    assert solvers.parity_bit("1011001", True)["result"]["parity_bit"] == 0
    assert solvers.parity_bit("1011000", True)["result"]["parity_bit"] == 1


def test_delay_and_window():
    d = solvers.delays(8000, 1e6, 2e6, 2e8)["result"]
    assert math.isclose(d["transmission_s"], 0.008) and math.isclose(d["propagation_s"], 0.01)
    assert math.isclose(d["total_s"], 0.018)
    w = solvers.window_throughput(1000, 1e6, 0.049, 1)["result"]
    assert math.isclose(w["utilization"], 1 / 50) and w["window_for_full_utilization"] == 50
    assert solvers.window_throughput(1000, 1e6, 0.049, 100)["result"]["utilization"] == 1.0


def test_sliding_window_gbn_vs_sr():
    gbn = solvers.sliding_window("gbn", 8, 4, [2])["result"]
    sr = solvers.sliding_window("sr", 8, 4, [2])["result"]
    assert gbn["completed"] and sr["completed"]
    assert sr["total_transmissions"] == 9          # 8 frames + 1 retransmission of frame 2
    assert gbn["total_transmissions"] == 8 + 2 + 1 + 1 or gbn["total_transmissions"] > sr["total_transmissions"]
    none = solvers.sliding_window("gbn", 8, 4, [])["result"]
    assert none["total_transmissions"] == 8


def test_congestion_tahoe_reno():
    ev = {8: "dupack"}
    tahoe = solvers.congestion("tahoe", 12, 16, ev)["result"]["series"]
    reno = solvers.congestion("reno", 12, 16, ev)["result"]["series"]
    assert [p["cwnd"] for p in reno[:5]] == [1, 2, 4, 8, 16]
    assert reno[5]["cwnd"] == 17 and reno[6]["cwnd"] == 18
    assert tahoe[8]["cwnd"] == 1.0 and tahoe[8]["phase"] == "slow-start"
    assert reno[8]["cwnd"] == reno[7]["cwnd"] / 2 and reno[8]["phase"] == "congestion-avoidance"
    to = solvers.congestion("reno", 12, 16, {8: "timeout"})["result"]["series"]
    assert to[8]["cwnd"] == 1.0


def test_dijkstra_and_bellman_ford_vs_networkx():
    G = nx.Graph()
    for u, nb in solvers.SAMPLE_GRAPH.items():
        for v, w in nb.items():
            G.add_edge(u, v, weight=w)
    ref = nx.single_source_dijkstra_path_length(G, "A")
    d = solvers.dijkstra(solvers.SAMPLE_GRAPH, "A")["result"]["distances"]
    b = solvers.bellman_ford(solvers.SAMPLE_GRAPH, "A")["result"]["distances"]
    assert d == b == ref
    rnd = random.Random(2)
    for _ in range(30):
        n = rnd.randint(4, 8)
        g = {str(i): {} for i in range(n)}
        for _ in range(n * 2):
            a, c = rnd.sample(range(n), 2)
            w = rnd.randint(1, 9)
            g[str(a)][str(c)] = w
            g[str(c)][str(a)] = w
        H = nx.Graph([(u, v, {"weight": w}) for u, nb in g.items() for v, w in nb.items()])
        H.add_nodes_from(g)
        ref = nx.single_source_dijkstra_path_length(H, "0")
        got = solvers.dijkstra(g, "0")["result"]["distances"]
        assert {k: v for k, v in got.items() if v is not None} == ref


def test_dijkstra_rejects_negative():
    with pytest.raises(solvers.SolverError):
        solvers.dijkstra({"A": {"B": -1}, "B": {}}, "A")


def test_handshake_and_dispatch():
    s = solvers.tcp_handshake(2000, 9000)["result"]["segments"]
    assert s[1]["ack"] == 2001 and s[2]["ack"] == 9001
    assert solvers.solve("subnet", {"cidr": "10.0.0.1/8"})["result"]["usable_hosts"] == 2 ** 24 - 2
    with pytest.raises(solvers.SolverError):
        solvers.solve("nope", {})
    with pytest.raises(solvers.SolverError):
        solvers.solve("subnet", {})


def test_detect_numeric_query():
    k, p = solvers.detect_numeric_query("What is the network address of 192.168.10.77/26?")
    assert k == "subnet" and p["cidr"] == "192.168.10.77/26"
    k, p = solvers.detect_numeric_query("Divide 192.168.10.0/24 into 4 subnets")
    assert k == "subnet_split" and p["parts"] == 4
    assert solvers.detect_numeric_query("What is TCP?") is None
