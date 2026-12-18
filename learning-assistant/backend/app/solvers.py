"""Deterministic networking solvers. The LLM never does arithmetic: every number shown to
the learner (subnet math, CRC, delays, window throughput, congestion, routing) comes from here.
Each solver returns a dict with `result` and a list of human-readable `steps`."""
from __future__ import annotations

import heapq
import math
import re
from typing import Any


class SolverError(ValueError):
    pass


# ---------------------------------------------------------------- IPv4 / subnetting
def _ip_to_int(ip: str) -> int:
    parts = ip.strip().split(".")
    if len(parts) != 4:
        raise SolverError(f"'{ip}' is not a dotted-quad IPv4 address")
    v = 0
    for p in parts:
        if not p.isdigit() or not 0 <= int(p) <= 255:
            raise SolverError(f"Octet '{p}' must be 0-255")
        v = (v << 8) | int(p)
    return v


def _int_to_ip(v: int) -> str:
    return ".".join(str((v >> s) & 255) for s in (24, 16, 8, 0))


def _bin_ip(v: int) -> str:
    return ".".join(format((v >> s) & 255, "08b") for s in (24, 16, 8, 0))


def _mask(prefix: int) -> int:
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF if prefix else 0


def parse_cidr(text: str) -> tuple[int, int]:
    text = text.strip()
    if "/" in text:
        ip, pre = text.split("/", 1)
        if not pre.isdigit() or not 0 <= int(pre) <= 32:
            raise SolverError("Prefix length must be 0-32")
        return _ip_to_int(ip), int(pre)
    m = re.match(r"^(\S+)\s+(\d+\.\d+\.\d+\.\d+)$", text)
    if m:
        mask = _ip_to_int(m.group(2))
        bits = bin(mask)[2:].zfill(32)
        if "01" in bits:
            raise SolverError("Subnet mask must be contiguous 1s followed by 0s")
        return _ip_to_int(m.group(1)), bits.count("1")
    raise SolverError("Give an address as a.b.c.d/prefix")


def ip_class(first_octet: int) -> str:
    if first_octet < 128:
        return "A"
    if first_octet < 192:
        return "B"
    if first_octet < 224:
        return "C"
    if first_octet < 240:
        return "D (multicast)"
    return "E (reserved)"


def subnet_info(cidr: str) -> dict[str, Any]:
    ip, p = parse_cidr(cidr)
    mask = _mask(p)
    net = ip & mask
    bcast = net | (~mask & 0xFFFFFFFF)
    total = 2 ** (32 - p)
    if p >= 31:
        usable = 2 if p == 31 else 1
        first, last = net, bcast
    else:
        usable = total - 2
        first, last = net + 1, bcast - 1
    steps = [
        f"Address {_int_to_ip(ip)} in binary: {_bin_ip(ip)}",
        f"Prefix /{p} means the first {p} bits are the network part, the remaining {32 - p} bits are host bits.",
        f"Subnet mask: {_bin_ip(mask)} = {_int_to_ip(mask)}",
        f"Network address = address AND mask = {_bin_ip(net)} = {_int_to_ip(net)}",
        f"Broadcast address = network with all {32 - p} host bits set to 1 = {_int_to_ip(bcast)}",
        f"Total addresses = 2^{32 - p} = {total}; usable hosts = {total} - 2 = {usable}"
        if p < 31 else f"/{p} is a special case (point-to-point or single host): usable = {usable}",
    ]
    return {
        "result": {
            "address": _int_to_ip(ip), "prefix": p, "mask": _int_to_ip(mask),
            "wildcard": _int_to_ip(~mask & 0xFFFFFFFF), "network": _int_to_ip(net),
            "broadcast": _int_to_ip(bcast), "first_host": _int_to_ip(first),
            "last_host": _int_to_ip(last), "total_addresses": total, "usable_hosts": usable,
            "class": ip_class(ip >> 24), "binary_address": _bin_ip(ip), "binary_mask": _bin_ip(mask),
            "network_bits": p, "host_bits": 32 - p,
        },
        "steps": steps,
    }


def subnet_split(cidr: str, parts: int) -> dict[str, Any]:
    ip, p = parse_cidr(cidr)
    if parts < 2 or parts > 4096:
        raise SolverError("Number of subnets must be between 2 and 4096")
    borrow = math.ceil(math.log2(parts))
    np_ = p + borrow
    if np_ > 30:
        raise SolverError(f"Splitting /{p} into {parts} subnets needs /{np_}, which leaves no usable hosts")
    net = ip & _mask(p)
    size = 2 ** (32 - np_)
    count = 2 ** borrow
    subs = []
    for i in range(min(count, 64)):
        n = net + i * size
        subs.append({"index": i + 1, "network": f"{_int_to_ip(n)}/{np_}",
                     "first_host": _int_to_ip(n + 1), "last_host": _int_to_ip(n + size - 2),
                     "broadcast": _int_to_ip(n + size - 1)})
    steps = [
        f"Need at least {parts} subnets, so borrow b host bits with 2^b >= {parts}: b = {borrow} (2^{borrow} = {count}).",
        f"New prefix = {p} + {borrow} = /{np_}; mask {_int_to_ip(_mask(np_))}.",
        f"Each subnet has 2^{32 - np_} = {size} addresses ({size - 2} usable). Block size = {size}.",
        f"Subnets start at {_int_to_ip(net)} and step by {size} in the affected octet.",
    ]
    return {"result": {"new_prefix": np_, "borrowed_bits": borrow, "subnet_count": count,
                       "hosts_per_subnet": size - 2, "subnets": subs, "mask": _int_to_ip(_mask(np_))},
            "steps": steps}


def vlsm(cidr: str, host_needs: list[int]) -> dict[str, Any]:
    ip, p = parse_cidr(cidr)
    net = ip & _mask(p)
    pool = 2 ** (32 - p)
    needs = sorted(((h, i) for i, h in enumerate(host_needs)), reverse=True)
    cursor = net
    out, steps = [], []
    for h, i in needs:
        if h < 1:
            raise SolverError("Each requirement must be at least 1 host")
        bits = max(2, math.ceil(math.log2(h + 2)))
        size = 2 ** bits
        if cursor + size > net + pool:
            raise SolverError("Not enough address space for the requested subnets")
        pre = 32 - bits
        out.append({"requested_hosts": h, "network": f"{_int_to_ip(cursor)}/{pre}", "size": size,
                    "usable": size - 2, "first_host": _int_to_ip(cursor + 1),
                    "last_host": _int_to_ip(cursor + size - 2), "broadcast": _int_to_ip(cursor + size - 1)})
        steps.append(f"{h} hosts need {h}+2={h + 2} addresses -> 2^{bits}={size} -> /{pre}; allocate at {_int_to_ip(cursor)}.")
        cursor += size
    return {"result": {"allocations": out, "addresses_used": cursor - net, "pool": pool}, "steps":
            ["Sort requirements largest-first (keeps blocks aligned), then allocate sequentially."] + steps}


def same_subnet(a: str, b: str, prefix: int) -> dict[str, Any]:
    ia, ib, m = _ip_to_int(a), _ip_to_int(b), _mask(prefix)
    same = (ia & m) == (ib & m)
    return {"result": {"same_subnet": same, "network_a": _int_to_ip(ia & m), "network_b": _int_to_ip(ib & m)},
            "steps": [f"{a} AND mask = {_int_to_ip(ia & m)}", f"{b} AND mask = {_int_to_ip(ib & m)}",
                      "Same network part -> same subnet (direct delivery)." if same else
                      "Different network parts -> a router is required."]}


# ---------------------------------------------------------------- CRC
def crc_divide(data: str, generator: str) -> dict[str, Any]:
    if not re.fullmatch(r"[01]+", data or ""):
        raise SolverError("Data must be a binary string such as 1101011011")
    if not re.fullmatch(r"1[01]+", generator or ""):
        raise SolverError("Generator must be binary, start with 1, and have at least 2 bits (e.g. 10011)")
    r = len(generator) - 1
    work = list(data + "0" * r)
    steps = [f"Generator {generator} has degree {r}; append {r} zeros: {''.join(work)}"]
    rows = []
    for i in range(len(data)):
        if work[i] == "1":
            before = "".join(work[i:i + len(generator)])
            for j, g in enumerate(generator):
                work[i + j] = "0" if work[i + j] == g else "1"
            rows.append({"shift": i, "xor_with": generator, "before": before,
                         "after": "".join(work[i:i + len(generator)])})
            steps.append(f"Bit {i} is 1: XOR {before} with {generator} -> {''.join(work[i:i + len(generator)])}")
    rem = "".join(work[len(data):])
    codeword = data + rem
    return {"result": {"remainder": rem, "codeword": codeword, "rows": rows, "degree": r},
            "steps": steps + [f"Remainder (CRC) = {rem}; transmit {data} + {rem} = {codeword}"]}


def crc_check(codeword: str, generator: str) -> dict[str, Any]:
    if not re.fullmatch(r"[01]+", codeword or "") or not re.fullmatch(r"1[01]+", generator or ""):
        raise SolverError("Codeword and generator must be binary strings")
    work = list(codeword)
    for i in range(len(codeword) - len(generator) + 1):
        if work[i] == "1":
            for j, g in enumerate(generator):
                work[i + j] = "0" if work[i + j] == g else "1"
    rem = "".join(work[-(len(generator) - 1):])
    ok = set(rem) <= {"0"}
    return {"result": {"remainder": rem, "valid": ok},
            "steps": [f"Divide received codeword by {generator}; remainder = {rem}.",
                      "Zero remainder: no error detected." if ok else "Non-zero remainder: error detected."]}


def internet_checksum(words_hex: list[str]) -> dict[str, Any]:
    total = 0
    steps = []
    for w in words_hex:
        v = int(w, 16)
        if not 0 <= v <= 0xFFFF:
            raise SolverError("Each word must be 16-bit hex")
        total += v
        steps.append(f"add {v:04X} -> sum {total:X}")
        while total > 0xFFFF:
            total = (total & 0xFFFF) + (total >> 16)
            steps.append(f"wrap carry -> {total:04X}")
    cs = (~total) & 0xFFFF
    steps.append(f"one's complement of {total:04X} = {cs:04X}")
    return {"result": {"sum": f"{total:04X}", "checksum": f"{cs:04X}"}, "steps": steps}


def parity_bit(bits: str, even: bool = True) -> dict[str, Any]:
    if not re.fullmatch(r"[01]+", bits or ""):
        raise SolverError("Bits must be binary")
    ones = bits.count("1")
    p = ones % 2 if even else (ones + 1) % 2
    return {"result": {"parity_bit": p, "codeword": bits + str(p)},
            "steps": [f"{ones} ones in the data.", f"{'Even' if even else 'Odd'} parity: append {p} so the total number of ones is {'even' if even else 'odd'}."]}


# ---------------------------------------------------------------- delay and throughput
_UNITS = {"bps": 1, "kbps": 1e3, "mbps": 1e6, "gbps": 1e9}
_SIZE = {"b": 1, "bit": 1, "bits": 1, "B": 8, "byte": 8, "bytes": 8, "KB": 8000, "MB": 8e6}


def delays(length_bits: float, rate_bps: float, distance_m: float, speed_mps: float = 2e8,
           processing_s: float = 0.0, queuing_s: float = 0.0) -> dict[str, Any]:
    if rate_bps <= 0 or speed_mps <= 0 or length_bits <= 0 or distance_m < 0:
        raise SolverError("Length, rate and speed must be positive")
    tx = length_bits / rate_bps
    prop = distance_m / speed_mps
    total = tx + prop + processing_s + queuing_s
    return {"result": {"transmission_s": tx, "propagation_s": prop, "processing_s": processing_s,
                       "queuing_s": queuing_s, "total_s": total, "bandwidth_delay_product_bits": rate_bps * prop * 2,
                       "total_ms": total * 1000},
            "steps": [f"d_trans = L/R = {length_bits:g} / {rate_bps:g} = {tx:.6g} s",
                      f"d_prop = d/s = {distance_m:g} / {speed_mps:g} = {prop:.6g} s",
                      f"d_total = d_proc + d_queue + d_trans + d_prop = {total:.6g} s ({total * 1000:.6g} ms)"]}


def window_throughput(frame_bits: float, rate_bps: float, rtt_s: float, window: int) -> dict[str, Any]:
    if min(frame_bits, rate_bps, rtt_s) <= 0 or window < 1:
        raise SolverError("All parameters must be positive and window >= 1")
    tx = frame_bits / rate_bps
    cycle = tx + rtt_s
    util = min(1.0, window * tx / cycle)
    needed = math.ceil(cycle / tx)
    return {"result": {"transmission_s": tx, "cycle_s": cycle, "utilization": util,
                       "throughput_bps": util * rate_bps, "window_for_full_utilization": needed},
            "steps": [f"T_t = L/R = {tx:.6g} s",
                      f"One cycle = T_t + RTT = {cycle:.6g} s",
                      f"Utilization = min(1, N*T_t / (T_t+RTT)) = min(1, {window}*{tx:.6g}/{cycle:.6g}) = {util:.4f}",
                      f"Throughput = utilization * R = {util * rate_bps:.6g} bps",
                      f"Window needed to keep the pipe full = ceil((T_t+RTT)/T_t) = {needed}"]}


# ---------------------------------------------------------------- sliding window simulation
def sliding_window(protocol: str, total_frames: int, window: int, lost_frames: list[int] | None = None) -> dict[str, Any]:
    """Discrete round-based simulation. protocol: 'gbn' or 'sr'. A lost frame is lost the first time only."""
    protocol = protocol.lower()
    if protocol not in ("gbn", "sr"):
        raise SolverError("protocol must be 'gbn' or 'sr'")
    if not 1 <= total_frames <= 40 or not 1 <= window <= 16:
        raise SolverError("Use 1-40 frames and window 1-16")
    lost = set(lost_frames or [])
    pending_loss = set(lost)
    base, rounds, delivered, sent_total = 0, [], set(), 0
    acked = set()
    while base < total_frames and len(rounds) < 60:
        win = list(range(base, min(base + window, total_frames)))
        to_send = win if protocol == "gbn" else [f for f in win if f not in acked]
        events, received = [], []
        for f in to_send:
            sent_total += 1
            if f in pending_loss:
                pending_loss.discard(f)
                events.append({"frame": f, "event": "sent-lost"})
            else:
                events.append({"frame": f, "event": "sent-ok"})
                received.append(f)
        if protocol == "gbn":
            exp = base
            for f in sorted(received):
                if f == exp:
                    exp += 1
            newly = list(range(base, exp))
            discarded = [f for f in received if f >= exp]
            for f in discarded:
                events.append({"frame": f, "event": "discarded-out-of-order"})
            acked.update(newly)
            base_next = exp
        else:
            acked.update(received)
            base_next = base
            while base_next in acked:
                base_next += 1
        rounds.append({"round": len(rounds) + 1, "window": win, "base_before": base, "base_after": base_next,
                       "events": events, "timeout": any(e["event"] == "sent-lost" for e in events)})
        base = base_next
    eff = total_frames / sent_total if sent_total else 1
    return {"result": {"protocol": protocol, "rounds": rounds, "total_transmissions": sent_total,
                       "efficiency": eff, "completed": base >= total_frames},
            "steps": [f"{'Go-Back-N: after a loss the receiver discards later frames, sender resends the whole window.' if protocol == 'gbn' else 'Selective Repeat: receiver buffers out-of-order frames, sender resends only the lost frame.'}",
                      f"{total_frames} frames delivered with {sent_total} transmissions (efficiency {eff:.2f})."]}


# ---------------------------------------------------------------- TCP congestion control
def congestion(variant: str, rounds: int, ssthresh: int = 16, loss_events: dict[int, str] | None = None) -> dict[str, Any]:
    """Per-RTT simulation. loss_events maps round -> 'timeout' | 'dupack'."""
    variant = variant.lower()
    if variant not in ("tahoe", "reno"):
        raise SolverError("variant must be tahoe or reno")
    if not 1 <= rounds <= 60 or ssthresh < 2:
        raise SolverError("rounds 1-60, ssthresh >= 2")
    loss_events = {int(k): v for k, v in (loss_events or {}).items()}
    cwnd, thr, phase = 1.0, float(ssthresh), "slow-start"
    series = []
    for r in range(1, rounds + 1):
        ev = loss_events.get(r)
        series.append({"round": r, "cwnd": round(cwnd, 2), "ssthresh": round(thr, 2), "phase": phase, "event": ev})
        if ev == "timeout" or (ev == "dupack" and variant == "tahoe"):
            thr = max(cwnd / 2, 2.0)
            cwnd, phase = 1.0, "slow-start"
        elif ev == "dupack":
            thr = max(cwnd / 2, 2.0)
            cwnd, phase = thr, "congestion-avoidance"
        elif phase == "slow-start":
            cwnd = min(cwnd * 2, thr)
            if cwnd >= thr:
                phase = "congestion-avoidance"
        else:
            cwnd += 1
    return {"result": {"variant": variant, "series": series},
            "steps": ["Slow start doubles cwnd each RTT until it reaches ssthresh, then congestion avoidance adds 1 MSS per RTT.",
                      "Timeout: ssthresh = cwnd/2, cwnd = 1 MSS, back to slow start (Tahoe and Reno).",
                      "Triple duplicate ACK: Tahoe does the same as a timeout; Reno uses fast recovery (cwnd = ssthresh = cwnd/2)."]}


# ---------------------------------------------------------------- routing
def dijkstra(graph: dict[str, dict[str, float]], source: str) -> dict[str, Any]:
    if source not in graph:
        raise SolverError("Source node not in graph")
    dist = {n: math.inf for n in graph}
    prev: dict[str, str | None] = {n: None for n in graph}
    dist[source] = 0
    heap = [(0.0, source)]
    done, steps, order = set(), [], []
    while heap:
        d, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)
        order.append(u)
        changes = []
        for v, w in graph[u].items():
            if w < 0:
                raise SolverError("Dijkstra requires non-negative weights")
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                prev[v] = u
                changes.append(f"{v}={dist[v]:g} via {u}")
                heapq.heappush(heap, (dist[v], v))
        steps.append({"visit": u, "dist": {k: (None if x == math.inf else x) for k, x in dist.items()},
                      "relaxed": changes})
    paths = {}
    for n in graph:
        if dist[n] == math.inf:
            continue
        p, c = [], n
        while c is not None:
            p.append(c)
            c = prev[c]
        paths[n] = list(reversed(p))
    return {"result": {"distances": {k: (None if v == math.inf else v) for k, v in dist.items()},
                       "paths": paths, "order": order, "rounds": steps},
            "steps": [f"Visit {s['visit']}: relaxed {', '.join(s['relaxed']) or 'nothing'}" for s in steps]}


def bellman_ford(graph: dict[str, dict[str, float]], source: str) -> dict[str, Any]:
    if source not in graph:
        raise SolverError("Source node not in graph")
    nodes = list(graph)
    dist = {n: math.inf for n in nodes}
    dist[source] = 0
    rounds, steps = [], []
    for i in range(1, len(nodes)):
        changed = []
        for u in nodes:
            for v, w in graph[u].items():
                if dist[u] + w < dist.get(v, math.inf):
                    dist[v] = dist[u] + w
                    changed.append(f"{v}={dist[v]:g} via {u}")
        rounds.append({"iteration": i, "dist": {k: (None if x == math.inf else x) for k, x in dist.items()},
                       "changed": changed})
        steps.append(f"Iteration {i}: {', '.join(changed) or 'no change (converged)'}")
        if not changed:
            break
    return {"result": {"distances": {k: (None if v == math.inf else v) for k, v in dist.items()}, "rounds": rounds},
            "steps": steps}


# ---------------------------------------------------------------- misc
def tcp_handshake(client_isn: int = 1000, server_isn: int = 5000) -> dict[str, Any]:
    seq = [
        {"from": "client", "to": "server", "flags": "SYN", "seq": client_isn, "ack": None,
         "note": "Client picks an initial sequence number and asks to open."},
        {"from": "server", "to": "client", "flags": "SYN+ACK", "seq": server_isn, "ack": client_isn + 1,
         "note": "SYN consumes one sequence number, so ack = client_isn + 1."},
        {"from": "client", "to": "server", "flags": "ACK", "seq": client_isn + 1, "ack": server_isn + 1,
         "note": "Connection established on both sides."},
    ]
    return {"result": {"segments": seq}, "steps": [s["note"] for s in seq]}


def solve(kind: str, params: dict[str, Any]) -> dict[str, Any]:
    """Unified entry used by the API and tutor. Raises SolverError on bad input."""
    k = kind.lower()
    try:
        if k == "subnet":
            return subnet_info(str(params["cidr"]))
        if k == "subnet_split":
            return subnet_split(str(params["cidr"]), int(params["parts"]))
        if k == "vlsm":
            return vlsm(str(params["cidr"]), [int(x) for x in params["hosts"]])
        if k == "same_subnet":
            return same_subnet(str(params["a"]), str(params["b"]), int(params["prefix"]))
        if k == "crc":
            return crc_divide(str(params["data"]), str(params["generator"]))
        if k == "crc_check":
            return crc_check(str(params["codeword"]), str(params["generator"]))
        if k == "checksum":
            return internet_checksum([str(x) for x in params["words"]])
        if k == "parity":
            return parity_bit(str(params["bits"]), bool(params.get("even", True)))
        if k == "delay":
            return delays(float(params["length_bits"]), float(params["rate_bps"]), float(params["distance_m"]),
                          float(params.get("speed_mps", 2e8)), float(params.get("processing_s", 0)),
                          float(params.get("queuing_s", 0)))
        if k == "window":
            return window_throughput(float(params["frame_bits"]), float(params["rate_bps"]),
                                     float(params["rtt_s"]), int(params["window"]))
        if k == "sliding_window":
            return sliding_window(str(params.get("protocol", "gbn")), int(params.get("frames", 10)),
                                  int(params.get("window", 4)), [int(x) for x in params.get("lost", [])])
        if k == "congestion":
            return congestion(str(params.get("variant", "reno")), int(params.get("rounds", 20)),
                              int(params.get("ssthresh", 16)), params.get("loss_events") or {})
        if k == "dijkstra":
            return dijkstra(params["graph"], str(params["source"]))
        if k == "bellman_ford":
            return bellman_ford(params["graph"], str(params["source"]))
        if k == "handshake":
            return tcp_handshake(int(params.get("client_isn", 1000)), int(params.get("server_isn", 5000)))
    except KeyError as e:
        raise SolverError(f"Missing parameter: {e.args[0]}") from e
    except (TypeError, ValueError) as e:
        if isinstance(e, SolverError):
            raise
        raise SolverError(f"Invalid parameter: {e}") from e
    raise SolverError(f"Unknown solver '{kind}'")


# Default sample graph used by the routing diagram
SAMPLE_GRAPH = {
    "A": {"B": 4, "C": 2}, "B": {"A": 4, "C": 1, "D": 5},
    "C": {"A": 2, "B": 1, "D": 8, "E": 10}, "D": {"B": 5, "C": 8, "E": 2, "F": 6},
    "E": {"C": 10, "D": 2, "F": 3}, "F": {"D": 6, "E": 3},
}


def detect_numeric_query(text: str) -> tuple[str, dict[str, Any]] | None:
    """Map a free-text question to a solver call when it contains parsable numbers."""
    t = text.strip()
    m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})\s*/\s*(\d{1,2})", t)
    if m and re.search(r"subnet|network|broadcast|host|mask|cidr|range|address", t, re.I):
        parts = re.search(r"(\d+)\s+(?:equal\s+)?subnets", t, re.I)
        if parts and int(parts.group(1)) >= 2 and re.search(r"divide|split|into", t, re.I):
            return "subnet_split", {"cidr": f"{m.group(1)}/{m.group(2)}", "parts": int(parts.group(1))}
        return "subnet", {"cidr": f"{m.group(1)}/{m.group(2)}"}
    if re.search(r"crc|cyclic", t, re.I):
        bits = re.findall(r"\b[01]{4,}\b", t)
        if len(bits) >= 2:
            return "crc", {"data": bits[0], "generator": bits[1]}
    return None
