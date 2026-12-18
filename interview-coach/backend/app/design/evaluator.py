"""Deterministic system-design evaluator.

Pure functions: (scenario, design graph, rationale text) -> structured result.
No LLM, no I/O. Every finding comes from a named check (`check_id`) so the
result is reproducible and explainable. Strictness scales with the scenario
tier: a campus tool is not penalised for lacking sharding.

Design graph shape:
  nodes: [{id, type, label, config: {replicas, shards, retry, dlq, entities, protocol, rate_limit, ...}}]
  edges: [{source, target, label}]
"""
from __future__ import annotations

import re
from collections import defaultdict, deque
from typing import Any

DIMENSIONS = [
    ("requirements", "Requirement coverage", 0.16),
    ("bottlenecks", "Bottlenecks", 0.10),
    ("scalability", "Scalability", 0.12),
    ("availability", "Availability", 0.12),
    ("consistency", "Consistency", 0.08),
    ("data_model", "Data model", 0.10),
    ("security", "Security", 0.08),
    ("redundancy", "Redundancy", 0.06),
    ("failure_handling", "Failure handling", 0.08),
    ("tradeoffs", "Trade-off reasoning", 0.10),
]
SEVERITY_WEIGHT = {"critical": 4, "major": 3, "minor": 1}
BACKENDS = {"app_server", "web_server"}
DBS = {"sql_db", "nosql_db"}
STORES = DBS | {"object_storage"}
TIER_RANK = {"small": 0, "medium": 1, "large": 2}


class Graph:
    def __init__(self, design: dict[str, Any]):
        self.nodes: dict[str, dict[str, Any]] = {}
        for n in design.get("nodes", []):
            n = dict(n)
            n["config"] = dict(n.get("config") or {})
            self.nodes[n["id"]] = n
        self.edges = [e for e in design.get("edges", []) if e.get("source") in self.nodes and e.get("target") in self.nodes]
        self.adj: dict[str, set[str]] = defaultdict(set)
        for e in self.edges:
            self.adj[e["source"]].add(e["target"])
            self.adj[e["target"]].add(e["source"])

    def of(self, *types: str) -> list[dict[str, Any]]:
        return [n for n in self.nodes.values() if n["type"] in types]

    def has(self, *types: str) -> bool:
        return bool(self.of(*types))

    def reachable(self, start: str) -> set[str]:
        seen, dq = {start}, deque([start])
        while dq:
            cur = dq.popleft()
            for nb in self.adj[cur]:
                if nb not in seen:
                    seen.add(nb)
                    dq.append(nb)
        return seen

    def replicas(self, node: dict[str, Any]) -> int:
        try:
            return max(1, int(node["config"].get("replicas", 1) or 1))
        except (TypeError, ValueError):
            return 1

    def shards(self, node: dict[str, Any]) -> int:
        try:
            return max(1, int(node["config"].get("shards", 1) or 1))
        except (TypeError, ValueError):
            return 1

    def connected(self, a_types: set[str], b_types: set[str]) -> bool:
        for e in self.edges:
            ta, tb = self.nodes[e["source"]]["type"], self.nodes[e["target"]]["type"]
            if (ta in a_types and tb in b_types) or (tb in a_types and ta in b_types):
                return True
        return False

    def neighbours(self, node_id: str) -> list[dict[str, Any]]:
        return [self.nodes[i] for i in self.adj[node_id]]


def _flag(cfg: dict[str, Any], key: str) -> bool:
    v = cfg.get(key)
    return v is True or (isinstance(v, str) and v.strip().lower() in {"true", "yes", "1", "on"}) or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)


def _chk(cid: str, dim: str, sev: str, passed: bool, ok: str, bad: str, fix: str, followup: str | None = None) -> dict[str, Any]:
    return {"check_id": cid, "dimension": dim, "severity": sev, "passed": passed,
            "message": ok if passed else bad, "fix": None if passed else fix, "followup": None if passed else followup}


def run_checks(scenario: dict[str, Any], g: Graph, rationale: str) -> list[dict[str, Any]]:
    needs = scenario.get("needs", {})
    tier = TIER_RANK.get(scenario.get("tier", "medium"), 1)
    peak_qps = scenario.get("_peak_qps", 0)
    out: list[dict[str, Any]] = []
    add = out.append

    clients = g.of("client", "mobile")
    backends = g.of(*BACKENDS)
    dbs = g.of(*DBS)

    # ---- requirement coverage -------------------------------------------------
    add(_chk("has_client", "requirements", "critical", bool(clients),
             "A client (users' entry point) is present.",
             "No client or mobile app node: nobody can reach the system.",
             "Add a Web client or Mobile app node where requests originate."))
    if clients and backends:
        reach = set()
        for c in clients:
            reach |= g.reachable(c["id"])
        ok = any(b["id"] in reach for b in backends)
        add(_chk("client_reaches_backend", "requirements", "critical", ok,
                 "A client is connected (directly or via intermediaries) to an application server.",
                 "No client is connected to an app/web server, so requests cannot be served.",
                 "Draw edges client -> (gateway / load balancer) -> app server."))
    else:
        add(_chk("client_reaches_backend", "requirements", "critical", False, "", "There is no application/web server to serve requests." if clients else "Cannot connect a client to a backend that does not exist yet.",
                 "Add an App server and connect your client to it."))
    persists = bool(needs.get("persistence", True))
    if persists:
        ok = g.connected(BACKENDS | {"worker"}, STORES)
        add(_chk("persistent_storage", "requirements", "critical", ok,
                 "Application tier is connected to persistent storage.",
                 "Nothing connects the application tier to a database or object storage; data would be lost on restart.",
                 "Add a Relational or NoSQL DB (or Object storage) and connect the app server to it.",
                 "Where does each important piece of data in this system live and why?"))
    orphans = [n for n in g.nodes.values() if not g.adj[n["id"]] and len(g.nodes) > 1]
    add(_chk("no_orphans", "requirements", "minor", not orphans,
             "Every component is connected to the design.",
             "Unconnected components: " + ", ".join(f"{o['label'] or o['type']}" for o in orphans) + ".",
             "Connect or delete unused components; they add cost and confusion."))
    if needs.get("async"):
        has_q = g.has("queue")
        add(_chk("async_needed", "requirements", "major", has_q,
                 "A message queue decouples slow or retryable work from the request path.",
                 "This scenario has slow, retryable or bursty work (notifications, counting, jobs) but no message queue.",
                 "Add a Message queue and a Background worker; publish from the app server instead of doing the work inline.",
                 "Which operations in this system should not block the user's request, and why?"))
        if has_q:
            consumer = g.connected({"queue"}, {"worker"})
            add(_chk("queue_has_consumer", "requirements", "major", consumer,
                     "The queue is consumed by a background worker.",
                     "The queue has no consumer: messages would pile up unprocessed.",
                     "Connect the Message queue to a Background worker (queue -> worker)."))
    if needs.get("search"):
        add(_chk("search_needed", "requirements", "minor" if tier == 0 else "major", g.has("search"),
                 "A search engine serves text/filter queries.",
                 "Search is a requirement; relational LIKE scans will not scale or rank well.",
                 "Add a Search engine fed from the primary store (via queue or change events).",
                 "How does the search index stay in sync with the primary data?"))
    if needs.get("media") or needs.get("files"):
        add(_chk("object_storage_for_blobs", "requirements", "major", g.has("object_storage"),
                 "Large binary content is stored in object storage.",
                 "Images/files/video need object storage; storing blobs in a database bloats it and is costly.",
                 "Add Object storage and keep only metadata in the database."))
    if needs.get("realtime"):
        rt = any(str(n["config"].get("protocol", "")).lower() in {"websocket", "sse", "ws"} or re.search(r"websocket|realtime|real-time|socket|push", (n["label"] or "").lower())
                 for n in g.of(*BACKENDS))
        add(_chk("realtime_channel", "requirements", "major", rt,
                 "A persistent connection (websocket/SSE) path is modelled for live updates.",
                 "Live updates are required, but no component is configured for websocket/SSE (polling every second does not scale).",
                 "Set protocol = websocket on the server holding client connections (or name it e.g. 'Websocket servers').",
                 "How does a server hold thousands of open connections and find the one a message must go to?"))
    if needs.get("needs_auth"):
        pass  # evaluated under security

    # ---- bottlenecks ----------------------------------------------------------
    app_nodes = g.of(*BACKENDS)
    if needs.get("read_heavy"):
        has_cache = g.has("cache")
        sev = "minor" if tier == 0 else "major"
        add(_chk("cache_for_reads", "bottlenecks", sev, has_cache,
                 "A cache absorbs repeated reads in front of the database.",
                 "The workload is read-heavy but there is no cache; every read hits the database.",
                 "Add a Cache between the app server and the database (cache-aside) with a TTL.",
                 "What is your cache key, eviction policy and invalidation strategy?"))
        if has_cache:
            ok = g.connected(BACKENDS, {"cache"})
            add(_chk("cache_in_path", "bottlenecks", "major", ok,
                     "The cache sits next to the app tier where reads are served.",
                     "A cache exists but is not connected to an app server, so it is not used.",
                     "Connect the app server to the cache."))
    if needs.get("media") and tier >= 1:
        add(_chk("cdn_for_media", "bottlenecks", "major", g.has("cdn"),
                 "A CDN offloads static/media delivery from origin servers.",
                 "Media/static content is served at scale but there is no CDN; origin bandwidth becomes the bottleneck.",
                 "Add a CDN in front of Object storage and connect client -> CDN.",
                 "What is cached at the CDN and how do you control freshness and access?"))
    if tier >= 1:
        multi_app = any(g.replicas(n) > 1 for n in app_nodes)
        single_db_hot = [d for d in dbs if g.replicas(d) == 1 and g.shards(d) == 1]
        if dbs and tier == 2 and (needs.get("high_write") or needs.get("shard")):
            ok = any(g.shards(d) > 1 for d in dbs)
            add(_chk("db_partitioned", "bottlenecks", "major", ok,
                     "The data tier is partitioned (shards > 1) for write volume / size.",
                     "At this scale a single database partition becomes the write and storage bottleneck.",
                     "Set shards > 1 on the primary database and state the partition key.",
                     "What is your shard key and how do you avoid hot partitions?"))
        if multi_app and dbs and single_db_hot and tier >= 1:
            add(_chk("db_not_sole_bottleneck", "bottlenecks", "minor", False, "",
                     "Several app replicas funnel into a single, unreplicated database instance.",
                     "Add read replicas (replicas > 1) or a cache so the database is not the choke point."))
    if app_nodes and tier >= 1 and not any(g.replicas(n) > 1 for n in app_nodes) and peak_qps > 300:
        add(_chk("app_scaled_out", "bottlenecks", "major", False, "",
                 f"Peak load is about {peak_qps:,.0f} QPS but the app tier runs a single instance.",
                 "Set replicas > 1 on the app server (stateless) and put a load balancer in front."))

    # ---- scalability ----------------------------------------------------------
    multi_app = any(g.replicas(n) > 1 for n in app_nodes)
    if multi_app:
        add(_chk("lb_for_replicas", "scalability", "major", g.has("load_balancer", "api_gateway"),
                 "Replicated app servers sit behind a load balancer/gateway.",
                 "App servers have replicas > 1 but no load balancer distributes traffic to them.",
                 "Add a Load balancer between the client side and the app servers.",
                 "How does the load balancer detect an unhealthy instance and which algorithm does it use?"))
    elif tier == 0:
        add(_chk("right_sized", "scalability", "minor", len(g.nodes) <= 10,
                 "The design is proportionate to the small scale.",
                 "This is a small-scale system; a design this large adds operational burden without need.",
                 "Remove components you cannot justify at this load; explain what you would add later and what would trigger it."))
    if tier >= 1:
        add(_chk("stateless_scale", "scalability", "major", multi_app,
                 "The app tier is scaled horizontally (replicas > 1).",
                 "At this scale the app tier should run multiple stateless instances.",
                 "Set replicas to 2+ on the app server and describe how sessions/state are kept out of the instance."))
    if g.has("load_balancer") and not multi_app and tier >= 1:
        add(_chk("lb_has_targets", "scalability", "minor", False, "",
                 "A load balancer is present but the app server has only one replica, so there is nothing to balance.",
                 "Increase replicas on the app server or explain why the LB is there (e.g. TLS termination, health checks)."))
    if tier == 2:
        add(_chk("async_scale_large", "scalability", "minor", g.has("queue"),
                 "Queues smooth traffic bursts at large scale.",
                 "Large-scale systems usually need a buffer (queue) to absorb bursts.",
                 "Add a Message queue between ingestion and heavy processing."))

    # ---- availability ---------------------------------------------------------
    if tier >= 1:
        spof_nodes = []
        for n in g.of("load_balancer", "api_gateway", "app_server", "web_server"):
            if g.replicas(n) == 1:
                spof_nodes.append(n)
        add(_chk("spof_front", "availability", "major", not spof_nodes,
                 "The request-path components are replicated (no front-tier single point of failure).",
                 "Single points of failure on the request path: " + ", ".join(n["label"] or n["type"] for n in spof_nodes) + ".",
                 "Run at least 2 replicas of each request-path component (LB/gateway/app).",
                 "If this component's machine dies right now, what does the user see and how long until recovery?"))
        sdb = [d for d in dbs if g.replicas(d) == 1]
        add(_chk("spof_data", "availability", "major", not sdb,
                 "Databases have replicas for failover.",
                 "Database(s) without a replica: " + ", ".join(d["label"] or d["type"] for d in sdb) + " -- a single failure loses availability.",
                 "Set replicas >= 2 on the database (primary + standby/read replica).",
                 "How is failover triggered and what is the recovery point/time objective?"))
    else:
        if dbs:
            add(_chk("backup_note", "availability", "minor", any(_flag(d["config"], "backup") or g.replicas(d) > 1 for d in dbs) or "backup" in rationale.lower(),
                     "Backups/replication are addressed.",
                     "A small system can run on one database, but there should be a backup plan.",
                     "Set backup=true on the database or mention backups in the rationale."))
    if tier >= 1:
        add(_chk("monitoring_present", "availability", "minor", g.has("monitoring"),
                 "Monitoring/alerting is part of the design.",
                 "No monitoring component: you would not know about failures or saturation.",
                 "Add Monitoring and connect it to the services it observes (metrics, logs, alerts)."))

    # ---- consistency ----------------------------------------------------------
    if needs.get("strong_consistency"):
        sql = g.has("sql_db")
        add(_chk("strong_store", "consistency", "critical" if tier >= 1 else "major", sql,
                 "A relational (transactional) database holds the consistency-critical data.",
                 "Seats/payments/stock need transactions, but no relational database is present.",
                 "Use a Relational DB for the consistency-critical records and say which operation is the transaction.",
                 "Which exact operation must be atomic, and what happens if two requests race?"))
        cache_on_write_path = False
        if g.has("cache"):
            cache_on_write_path = bool(re.search(r"consisten|stale|invalidat|read.?from.?(db|database|source)|ttl", rationale.lower()))
            add(_chk("cache_consistency_story", "consistency", "minor", cache_on_write_path,
                     "The rationale explains how cache staleness is handled for critical data.",
                     "A cache is used alongside strongly consistent data but staleness handling is not explained.",
                     "In the rationale, state that critical reads (stock/price/seat) bypass the cache or use short TTL + invalidation."))
    else:
        if g.has("cache") and dbs:
            add(_chk("staleness_ack", "consistency", "minor", bool(re.search(r"stale|eventual|ttl|invalidat|consisten", rationale.lower())),
                     "Cache staleness / eventual consistency is acknowledged.",
                     "A cache introduces possible stale reads, which the design does not acknowledge.",
                     "Mention TTL/invalidation and that reads may be briefly stale."))
    if needs.get("high_write") and g.has("sql_db") and not g.has("nosql_db") and tier == 2:
        add(_chk("write_store_fit", "consistency", "minor", False, "",
                 "A very write-heavy, partition-friendly workload on a single relational DB will struggle to scale.",
                 "Consider a partitioned NoSQL/wide-column store for the high-volume writes, keeping relational data only where transactions are needed."))

    # ---- data model -----------------------------------------------------------
    if dbs:
        described = [d for d in dbs if str(d["config"].get("entities", "")).strip()]
        add(_chk("entities_described", "data_model", "major", len(described) == len(dbs),
                 "Every database lists its main entities/keys.",
                 "Database(s) without entities/keys described: " + ", ".join(d["label"] or d["type"] for d in dbs if d not in described) + ".",
                 "Open the database node and fill 'entities' with tables/collections and primary/partition keys.",
                 "Walk me through your main tables/collections, their keys and the access patterns they serve."))
        if needs.get("relational_ok") is False and g.has("sql_db") and not g.has("nosql_db"):
            add(_chk("model_fit", "data_model", "minor", False, "", "The access pattern suggests a non-relational store may fit better.", "Justify SQL vs NoSQL for this access pattern."))
        if needs.get("strong_consistency") is None and needs.get("high_write") and not g.has("nosql_db") and tier == 2:
            add(_chk("sql_vs_nosql_reason", "data_model", "minor", "nosql" in rationale.lower() or "sql" in rationale.lower(),
                     "SQL vs NoSQL choice is reasoned.", "The SQL vs NoSQL choice is not explained.", "Say why this store fits the access pattern."))
    else:
        add(_chk("any_data_model", "data_model", "major", False, "", "No database is modelled so there is no data model to evaluate.", "Add a database and describe its entities and keys."))

    # ---- security -------------------------------------------------------------
    if needs.get("needs_auth"):
        has_auth = g.has("auth", "api_gateway") or bool(re.search(r"\b(auth|oauth|jwt|sso|login|token)\b", rationale.lower()))
        add(_chk("authentication", "security", "major", has_auth,
                 "Authentication is addressed (auth service, gateway or explained in rationale).",
                 "Users must be authenticated, but no auth service/gateway is shown and the rationale does not mention it.",
                 "Add an Auth service (or API gateway) and connect it to the entry point.",
                 "Where is identity verified and how do downstream services trust it?"))
    if tier >= 1 and clients and backends:
        guarded = g.has("api_gateway", "load_balancer", "cdn")
        add(_chk("edge_protection", "security", "minor", guarded,
                 "Traffic passes through an edge component (gateway/LB/CDN) before reaching servers.",
                 "Clients talk to app servers directly; there is no edge layer for TLS termination, filtering or rate limiting.",
                 "Add an API gateway or load balancer in front of the app servers."))
    if needs.get("rate_limit"):
        rl = any(_flag(n["config"], "rate_limit") for n in g.nodes.values()) or bool(re.search(r"rate.?limit|throttl", rationale.lower()))
        add(_chk("rate_limiting", "security", "minor", rl,
                 "Rate limiting/abuse protection is addressed.",
                 "Public write endpoints can be abused; rate limiting is not addressed.",
                 "Enable rate_limit on the API gateway or describe throttling in the rationale."))
    if not needs.get("needs_auth") and not needs.get("rate_limit") and tier == 0:
        add(_chk("basic_security_note", "security", "minor", bool(re.search(r"https|tls|ssl|auth|password|hash|secure", rationale.lower())) or g.has("auth", "api_gateway"),
                 "Basic transport/identity security is mentioned.",
                 "No mention of transport security or identity handling.",
                 "State HTTPS/TLS and how users are identified, even for a small system."))

    # ---- redundancy -----------------------------------------------------------
    if tier >= 1:
        stores = g.of(*STORES)
        weak = [s for s in stores if s["type"] != "object_storage" and g.replicas(s) == 1]
        add(_chk("data_redundancy", "redundancy", "major", bool(stores) and not weak,
                 "Data stores are replicated.",
                 "Unreplicated data store(s): " + (", ".join(s["label"] or s["type"] for s in weak) or "no data store present") + ".",
                 "Use replicas >= 2 so one disk or node failure does not lose data."))
        add(_chk("worker_redundancy", "redundancy", "minor", all(g.replicas(w) > 1 for w in g.of("worker")) if g.has("worker") else True,
                 "Workers are replicated or not required.",
                 "A single worker instance is a processing single point of failure and throughput limit.",
                 "Run 2+ worker replicas consuming the same queue."))
    else:
        add(_chk("small_redundancy", "redundancy", "minor", not dbs or any(_flag(d["config"], "backup") or g.replicas(d) > 1 for d in dbs) or "backup" in rationale.lower(),
                 "A recovery approach for data exists.",
                 "A single copy of the data with no backup is a risk even for a small system.",
                 "Add backups (backup=true on the DB, or note scheduled backups)."))

    # ---- failure handling -----------------------------------------------------
    queues = g.of("queue")
    if queues:
        retry_ok = all(_flag(q["config"], "retry") for q in queues)
        add(_chk("queue_retry", "failure_handling", "major", retry_ok,
                 "Queues retry failed messages.",
                 "Queue(s) without retry policy: failures would silently drop work.",
                 "Set retry=true on the queue and describe backoff.",
                 "What happens to a message that fails repeatedly?"))
        if tier >= 1:
            add(_chk("queue_dlq", "failure_handling", "minor", all(_flag(q["config"], "dlq") for q in queues),
                     "A dead-letter queue captures poison messages.",
                     "No dead-letter queue configured; poison messages could block or vanish.",
                     "Set dlq=true on the queue and say who monitors it."))
    if needs.get("async") and not queues:
        add(_chk("failure_isolation", "failure_handling", "major", False, "",
                 "Slow or failing side-effects (email, push, counting) run inline, so their failures can fail the user request.",
                 "Move side-effects behind a queue so the main request succeeds independently."))
    timeout_text = bool(re.search(r"timeout|retry|retries|fallback|circuit|degrad|idempot", rationale.lower()))
    add(_chk("failure_story", "failure_handling", "major" if tier >= 1 else "minor", timeout_text or bool(queues and tier == 0),
             "The rationale or design describes timeouts/retries/fallbacks.",
             "No failure story: what happens when a dependency is slow or down is not described.",
             "In the rationale explain timeouts, retries, idempotency or graceful degradation for the main dependencies.",
             "Pick one dependency. What does the user experience when it is down for five minutes?"))

    # ---- trade-offs (from the rationale text; keyword/structure based) --------
    words = len(re.findall(r"\w+", rationale))
    markers = len(set(re.findall(r"\b(because|trade-?off|instead|alternative|however|rather than|downside|cost|latency|consistency|availability|bottleneck|scale|failure|versus|vs\.?|assum)\w*", rationale.lower())))
    add(_chk("rationale_present", "tradeoffs", "major", words >= 40,
             "A written rationale is provided.",
             f"The rationale is {'missing' if words == 0 else 'very short'} ({words} words); interviewers evaluate reasoning, not just boxes.",
             "Write 4-8 sentences: key choices, alternatives you rejected and why, and what would make you change the design.",
             "Which decision in your design are you least sure about, and what would change your mind?"))
    add(_chk("rationale_reasoning", "tradeoffs", "major", markers >= 4,
             "The rationale uses explicit reasoning (alternatives, costs, failure, scale).",
             "The rationale lacks explicit trade-off language (alternatives, costs, failure modes).",
             "For each major component say what it buys you, what it costs, and the alternative you rejected."))
    add(_chk("rationale_numbers", "tradeoffs", "minor", bool(re.search(r"\d", rationale)),
             "The rationale references numbers (QPS, size, latency).",
             "No numbers in the rationale; tie decisions to the QPS/storage estimate.",
             "Quote the peak QPS or storage estimate when justifying a component."))
    return out


def evaluate_design(scenario: dict[str, Any], design: dict[str, Any], rationale: str = "") -> dict[str, Any]:
    from .scenarios import derive_estimates

    sc = dict(scenario)
    sc["_peak_qps"] = derive_estimates(scenario["scale"])["peak_qps"]
    g = Graph(design)
    rationale = rationale or ""
    checks = run_checks(sc, g, rationale)

    dim_scores: list[dict[str, Any]] = []
    total_w = 0.0
    acc = 0.0
    for dim_id, name, weight in DIMENSIONS:
        cs = [c for c in checks if c["dimension"] == dim_id]
        possible = sum(SEVERITY_WEIGHT[c["severity"]] for c in cs)
        earned = sum(SEVERITY_WEIGHT[c["severity"]] for c in cs if c["passed"])
        score = None if possible == 0 else round(10 * earned / possible, 1)
        dim_scores.append({"id": dim_id, "name": name, "score": score, "weight": weight,
                           "checks_passed": sum(c["passed"] for c in cs), "checks_total": len(cs)})
        if score is not None:
            acc += weight * score
            total_w += weight
    overall = round(10 * acc / total_w, 1) if total_w else 0.0  # 0..100
    if not g.nodes:
        overall = 0.0
    critical_failed = [c for c in checks if c["severity"] == "critical" and not c["passed"]]
    capped = False
    if critical_failed and overall > 40:
        overall, capped = 40.0, True

    failed = [c for c in checks if not c["passed"]]
    order = {"critical": 0, "major": 1, "minor": 2}
    failed.sort(key=lambda c: order[c["severity"]])
    strengths = [c["message"] for c in checks if c["passed"] and c["severity"] in ("critical", "major")][:6]

    followups: list[str] = []
    for c in failed:
        if c.get("followup") and c["followup"] not in followups:
            followups.append(c["followup"])
    for p in scenario.get("prompts", []):
        if len(followups) >= 6:
            break
        if p not in followups:
            followups.append(p)

    ref = scenario.get("reference", {})
    ref_types = {n["type"] for n in ref.get("nodes", [])}
    have_types = {n["type"] for n in g.nodes.values()}
    missing = sorted(ref_types - have_types)
    overlay = [n for n in ref.get("nodes", []) if n["type"] in missing]
    return {
        "overall": overall,
        "overall_capped_by_critical": capped,
        "dimensions": dim_scores,
        "findings": failed,
        "strengths": strengths,
        "bottlenecks": [c["message"] for c in failed if c["dimension"] in ("bottlenecks", "scalability")],
        "improvements": [c["fix"] for c in failed if c["fix"]][:10],
        "followup_questions": followups,
        "reference_overlay": {"missing_types": missing, "nodes": overlay, "notes": ref.get("notes", "")},
        "estimates": derive_estimates(scenario["scale"]),
        "method": "deterministic graph checks + rationale keyword analysis (offline). Scores reflect named checks, not a judgement of reasoning quality.",
        "checks_run": len(checks),
    }
