"""Original system-design scenarios for the System Design Studio.

Each scenario carries requirements, scale assumptions, a `needs` dict of
capability flags (consumed by the deterministic evaluator), discussion prompts
and an example reference architecture (nodes/edges the canvas can overlay).

All text is original to this project. Numbers are deliberately round
assumptions for practice, not measurements of any real product.
"""
from __future__ import annotations

from typing import Any

COMPONENT_TYPES: dict[str, dict[str, str]] = {
    "client": {"label": "Web client", "group": "edge"},
    "mobile": {"label": "Mobile app", "group": "edge"},
    "cdn": {"label": "CDN", "group": "edge"},
    "load_balancer": {"label": "Load balancer", "group": "traffic"},
    "api_gateway": {"label": "API gateway", "group": "traffic"},
    "web_server": {"label": "Web server", "group": "compute"},
    "app_server": {"label": "App server", "group": "compute"},
    "worker": {"label": "Background worker", "group": "compute"},
    "auth": {"label": "Auth service", "group": "compute"},
    "sql_db": {"label": "Relational DB", "group": "data"},
    "nosql_db": {"label": "NoSQL DB", "group": "data"},
    "cache": {"label": "Cache", "group": "data"},
    "object_storage": {"label": "Object storage", "group": "data"},
    "search": {"label": "Search engine", "group": "data"},
    "queue": {"label": "Message queue", "group": "async"},
    "monitoring": {"label": "Monitoring", "group": "ops"},
}

# Tier controls how strict the evaluator is: a campus tool is not expected to
# have sharding or multi-region failover.
#  small  : < ~50 peak QPS     medium : ~50-2000 peak QPS     large : > ~2000


def _n(id_: str, type_: str, label: str, x: int, y: int, **config: Any) -> dict[str, Any]:
    return {"id": id_, "type": type_, "label": label, "x": x, "y": y, "config": config}


def _e(a: str, b: str, label: str = "") -> dict[str, str]:
    return {"source": a, "target": b, "label": label}


SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "url-shortener",
        "title": "URL shortener",
        "difficulty": 1,
        "tier": "medium",
        "summary": "Turn long links into short codes and redirect quickly; track click counts.",
        "functional": [
            "Create a short code for a long URL (optionally custom alias)",
            "Redirect a short code to the long URL",
            "Links expire after a configurable time",
            "Owners can see click counts",
        ],
        "non_functional": [
            "Redirects must be very fast (read path dominates)",
            "Short codes must never collide or be reissued while active",
            "Service stays available if one machine fails",
        ],
        "scale": {"dau": 2_000_000, "actions_per_user_per_day": 5, "read_write_ratio": 50,
                  "peak_factor": 3, "avg_object_kb": 0.5, "retention_years": 5},
        "latency_target_ms": 100,
        "constraints": ["Team of three engineers", "Single cloud region is acceptable"],
        "prompts": [
            "How do you generate unique codes without a coordination bottleneck?",
            "Why is a cache especially effective here, and what is the eviction risk?",
            "Should click counting sit on the redirect path? What if it is slow?",
            "301 vs 302 redirects: what does each cost you?",
        ],
        "needs": {"read_heavy": True, "async": True, "persistence": True, "relational_ok": True,
                  "needs_auth": False, "rate_limit": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Browser", 0, 120), _n("lb", "load_balancer", "Load balancer", 220, 120),
                _n("app", "app_server", "Shortener API", 440, 120, replicas=3),
                _n("cache", "cache", "Code->URL cache", 660, 20), _n("db", "sql_db", "Links DB", 660, 220, replicas=2, entities="links(code PK,long_url,owner,expires_at)"),
                _n("q", "queue", "Click events", 440, 300, retry=True, dlq=True), _n("w", "worker", "Click aggregator", 660, 380),
                _n("mon", "monitoring", "Monitoring", 880, 120),
            ],
            "edges": [_e("c", "lb"), _e("lb", "app"), _e("app", "cache", "lookup"), _e("app", "db", "miss/write"),
                      _e("app", "q", "click event"), _e("q", "w"), _e("w", "db", "counts")],
            "notes": "Read path: LB -> app -> cache, falling back to the DB. Click counting is asynchronous so a slow counter cannot slow a redirect. Codes come from a counter range handed to each app instance, encoded in base 62.",
        },
    },
    {
        "id": "campus-event-registration",
        "title": "Campus event registration",
        "difficulty": 1,
        "tier": "small",
        "summary": "Students browse events and register; organisers see headcount; seats are limited.",
        "functional": [
            "List and search upcoming events",
            "Register for an event while seats remain; cancel registration",
            "Email a confirmation",
            "Organisers export the attendee list",
        ],
        "non_functional": [
            "No overbooking: never confirm more registrations than seats",
            "Handles a spike when a popular event opens",
            "Student login with the college account",
        ],
        "scale": {"dau": 4_000, "actions_per_user_per_day": 6, "read_write_ratio": 10,
                  "peak_factor": 20, "avg_object_kb": 2, "retention_years": 3},
        "latency_target_ms": 500,
        "constraints": ["One part-time developer", "Budget: a single small VM is fine", "Do not over-engineer"],
        "prompts": [
            "How do you guarantee no overbooking when two students click at the same moment?",
            "Which parts need a queue and which are fine as direct calls at this scale?",
            "What would make you add a cache, and what is the first sign you need it?",
            "How would you handle the registration-open spike without scaling everything?",
        ],
        "needs": {"read_heavy": False, "async": True, "persistence": True, "relational_ok": True,
                  "strong_consistency": True, "needs_auth": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Student browser", 0, 120), _n("app", "app_server", "Events app", 240, 120),
                _n("auth", "auth", "College SSO", 240, 0), _n("db", "sql_db", "Events DB", 480, 120, entities="events, registrations(unique event+student), seats"),
                _n("q", "queue", "Email jobs", 480, 260, retry=True), _n("w", "worker", "Email sender", 700, 260),
            ],
            "edges": [_e("c", "app"), _e("app", "auth", "verify"), _e("app", "db", "txn: seat check + insert"), _e("app", "q"), _e("q", "w")],
            "notes": "One relational database and a transaction (or conditional update) protects the seat count. Email is sent from a queue so a mail outage never blocks registration. A single app instance is acceptable at this scale; the design says what you would add first (cache for event list) rather than starting with it.",
        },
    },
    {
        "id": "food-ordering",
        "title": "Online food ordering",
        "difficulty": 2,
        "tier": "medium",
        "summary": "Customers order from restaurants; restaurants accept; payment and delivery status update live.",
        "functional": [
            "Browse restaurants and menus; search by cuisine",
            "Place an order and pay",
            "Restaurant accepts or rejects; customer sees live status",
            "Notify customer on each status change",
        ],
        "non_functional": [
            "Orders and payments must be correct and never lost",
            "Menu browsing stays fast during dinner peak",
            "A failing notification provider must not fail an order",
        ],
        "scale": {"dau": 500_000, "actions_per_user_per_day": 12, "read_write_ratio": 20,
                  "peak_factor": 5, "avg_object_kb": 40, "retention_years": 3},
        "latency_target_ms": 300,
        "constraints": ["Third-party payment provider", "Menu images from restaurants"],
        "prompts": [
            "Which operations need strong consistency and which can be eventually consistent?",
            "What happens if the payment succeeds but the order write fails?",
            "How do status updates reach the customer without polling every second?",
            "How would you keep menu reads fast without serving stale prices at checkout?",
        ],
        "needs": {"read_heavy": True, "async": True, "persistence": True, "media": True, "search": True,
                  "strong_consistency": True, "relational_ok": True, "needs_auth": True, "realtime": True},
        "reference": {
            "nodes": [
                _n("c", "mobile", "Customer app", 0, 160), _n("cdn", "cdn", "Image CDN", 0, 0), _n("gw", "api_gateway", "API gateway", 200, 160, rate_limit=True),
                _n("auth", "auth", "Auth", 200, 20), _n("lb", "load_balancer", "Load balancer", 400, 160),
                _n("app", "app_server", "Order service", 600, 160, replicas=3, protocol="websocket"),
                _n("cache", "cache", "Menu cache", 800, 40), _n("db", "sql_db", "Orders DB", 800, 200, replicas=2, entities="orders, order_items, payments, restaurants, menu_items"),
                _n("s", "search", "Restaurant search", 800, 340), _n("os", "object_storage", "Menu images", 400, 0),
                _n("q", "queue", "Order events", 600, 340, retry=True, dlq=True), _n("w", "worker", "Notifier", 400, 340), _n("mon", "monitoring", "Monitoring", 1000, 160),
            ],
            "edges": [_e("c", "gw"), _e("c", "cdn"), _e("cdn", "os"), _e("gw", "auth"), _e("gw", "lb"), _e("lb", "app"), _e("app", "cache"),
                      _e("app", "db", "orders (ACID)"), _e("app", "s"), _e("app", "q"), _e("q", "w")],
            "notes": "Order and payment writes go to a relational DB in one transaction using an idempotency key so retries cannot double-charge. Menus are cached with short TTL; checkout re-reads the price from the DB. Status changes are published to a queue; a worker fans out push notifications, and a websocket connection pushes live status.",
        },
    },
    {
        "id": "file-sharing",
        "title": "File sharing service",
        "difficulty": 2,
        "tier": "medium",
        "summary": "Users upload files and share links with permissions; large files must resume after failures.",
        "functional": [
            "Upload and download files up to a few GB",
            "Share by link with view/edit permission and expiry",
            "List and search own files",
            "Virus scan on upload",
        ],
        "non_functional": [
            "Files are durable (never lost)",
            "Uploads resume after a network drop",
            "Only authorised users can read a file",
        ],
        "scale": {"dau": 800_000, "actions_per_user_per_day": 4, "read_write_ratio": 5,
                  "peak_factor": 4, "avg_object_kb": 5_000, "retention_years": 5},
        "latency_target_ms": 400,
        "constraints": ["Cost matters: avoid keeping big files on database disks"],
        "prompts": [
            "Why keep file bytes out of the relational database?",
            "How does a resumable chunked upload work and where is its state kept?",
            "How do you enforce permissions on a download served from a CDN?",
            "Where does the virus scan run, and what does the user see while it runs?",
        ],
        "needs": {"read_heavy": True, "async": True, "persistence": True, "media": True, "files": True,
                  "search": True, "relational_ok": True, "needs_auth": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Browser", 0, 160), _n("cdn", "cdn", "CDN (signed URLs)", 220, 20), _n("gw", "api_gateway", "API gateway", 220, 160),
                _n("auth", "auth", "Auth", 220, 300), _n("lb", "load_balancer", "Load balancer", 440, 160),
                _n("app", "app_server", "Metadata API", 660, 160, replicas=3), _n("db", "sql_db", "Metadata DB", 880, 160, replicas=2, entities="files(id,owner,size,sha256,status), shares(file_id,grantee,perm,expires)"),
                _n("os", "object_storage", "File blobs", 660, 20), _n("q", "queue", "Scan jobs", 660, 320, retry=True, dlq=True), _n("w", "worker", "Scanner", 880, 320),
                _n("s", "search", "Filename search", 880, 20), _n("mon", "monitoring", "Monitoring", 1080, 160),
            ],
            "edges": [_e("c", "cdn"), _e("c", "gw"), _e("cdn", "os"), _e("gw", "auth"), _e("gw", "lb"), _e("lb", "app"), _e("app", "db"),
                      _e("app", "os", "presigned upload"), _e("app", "q"), _e("q", "w"), _e("w", "os"), _e("app", "s")],
            "notes": "Clients upload chunks directly to object storage using presigned URLs; the metadata DB tracks status (uploading, scanning, ready). Downloads use short-lived signed CDN URLs, so permissions are checked once when the URL is issued.",
        },
    },
    {
        "id": "realtime-chat",
        "title": "Real-time chat",
        "difficulty": 3,
        "tier": "large",
        "summary": "One-to-one and group messaging with delivery state, history, and presence.",
        "functional": [
            "Send and receive messages in near real time",
            "Group chats up to 500 members",
            "Message history with pagination; delivered/read receipts",
            "Online/offline presence; push notification when offline",
        ],
        "non_functional": [
            "Messages in a conversation keep their order",
            "No message is lost once acknowledged",
            "Millions of concurrent connections",
        ],
        "scale": {"dau": 10_000_000, "actions_per_user_per_day": 40, "read_write_ratio": 2,
                  "peak_factor": 3, "avg_object_kb": 1, "retention_years": 3},
        "latency_target_ms": 200,
        "constraints": ["Persistent connections are expensive: each server holds a bounded number"],
        "prompts": [
            "How does a message reach a recipient connected to a different server?",
            "How do you preserve per-conversation ordering across servers?",
            "Why is a wide-column/NoSQL store a natural fit for message history?",
            "What do you do for a recipient who is offline?",
        ],
        "needs": {"read_heavy": False, "async": True, "persistence": True, "realtime": True, "needs_auth": True,
                  "high_write": True, "shard": True, "search": False, "media": False},
        "reference": {
            "nodes": [
                _n("c", "mobile", "Chat client", 0, 160), _n("lb", "load_balancer", "L4 load balancer", 200, 160),
                _n("gw", "app_server", "Connection servers", 420, 160, replicas=20, protocol="websocket"),
                _n("auth", "auth", "Auth", 420, 20), _n("cache", "cache", "Presence + routing", 640, 20),
                _n("q", "queue", "Message bus (by conversation)", 640, 160, retry=True, dlq=True), _n("w", "worker", "Delivery + push worker", 860, 160),
                _n("nosql", "nosql_db", "Message store", 860, 320, replicas=3, shards=16, entities="messages(conversation_id, seq, sender, body, ts) partitioned by conversation"),
                _n("mon", "monitoring", "Monitoring", 1060, 160),
            ],
            "edges": [_e("c", "lb"), _e("lb", "gw"), _e("gw", "auth"), _e("gw", "cache", "which server holds user X"), _e("gw", "q", "publish"),
                      _e("q", "w"), _e("w", "gw", "deliver to connection"), _e("w", "nosql"), _e("gw", "nosql", "history reads")],
            "notes": "Presence/routing in a cache tells servers where a recipient is connected. Messages are keyed by conversation so one partition keeps order with a sequence number. Offline users receive a push from the worker and fetch history on reconnect.",
        },
    },
    {
        "id": "video-streaming",
        "title": "Video streaming",
        "difficulty": 3,
        "tier": "large",
        "summary": "Creators upload videos; viewers stream smoothly on varying networks.",
        "functional": [
            "Upload a video; transcode into several resolutions",
            "Stream with adaptive bitrate",
            "Search videos; view counts; resume position",
        ],
        "non_functional": [
            "Playback starts quickly worldwide",
            "Transcoding must not block uploads",
            "Storage cost is the dominant long-term cost",
        ],
        "scale": {"dau": 5_000_000, "actions_per_user_per_day": 20, "read_write_ratio": 500,
                  "peak_factor": 3, "avg_object_kb": 200_000, "retention_years": 5},
        "latency_target_ms": 2000,
        "constraints": ["Bandwidth dominates cost", "Transcoding is CPU-heavy and slow"],
        "prompts": [
            "Why is the CDN the most important component here?",
            "How do you split a video for adaptive bitrate, and what does the player do?",
            "How do view counts scale without a write per view hitting the main DB?",
            "What do you do if transcoding a video fails halfway?",
        ],
        "needs": {"read_heavy": True, "async": True, "persistence": True, "media": True, "files": True,
                  "search": True, "needs_auth": True, "shard": True, "relational_ok": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Player", 0, 160), _n("cdn", "cdn", "CDN", 220, 20), _n("gw", "api_gateway", "API gateway", 220, 160),
                _n("lb", "load_balancer", "Load balancer", 440, 160), _n("app", "app_server", "Video API", 660, 160, replicas=4),
                _n("db", "sql_db", "Catalog DB", 880, 160, replicas=2, shards=4, entities="videos(id,owner,title,status), renditions(video_id,res,url)"),
                _n("os", "object_storage", "Raw + segments", 660, 20), _n("q", "queue", "Transcode jobs", 660, 320, retry=True, dlq=True),
                _n("w", "worker", "Transcoders", 880, 320, replicas=8), _n("s", "search", "Video search", 880, 20), _n("cache", "cache", "Hot metadata", 880, 80),
                _n("auth", "auth", "Auth", 220, 300), _n("mon", "monitoring", "Monitoring", 1080, 160),
            ],
            "edges": [_e("c", "cdn"), _e("cdn", "os", "origin"), _e("c", "gw"), _e("gw", "auth"), _e("gw", "lb"), _e("lb", "app"), _e("app", "db"),
                      _e("app", "cache"), _e("app", "os", "upload"), _e("app", "q"), _e("q", "w"), _e("w", "os"), _e("w", "db"), _e("app", "s")],
            "notes": "Segments (a few seconds each) in several resolutions are served from CDN edges; the player picks a rendition per segment from measured bandwidth. Transcoding runs as parallel per-segment jobs from a queue with retries, so one failure retries only a segment.",
        },
    },
    {
        "id": "ecommerce-checkout",
        "title": "E-commerce checkout",
        "difficulty": 3,
        "tier": "medium",
        "summary": "Cart, inventory reservation, payment and order creation, including flash-sale load.",
        "functional": [
            "Cart persists across devices",
            "Reserve inventory at checkout; release if payment fails or times out",
            "Pay via an external provider; create the order exactly once",
            "Send order confirmation and update stock",
        ],
        "non_functional": [
            "Never oversell stock",
            "Payment retried by the network must not double-charge",
            "Product pages are fast under sale traffic",
        ],
        "scale": {"dau": 1_000_000, "actions_per_user_per_day": 15, "read_write_ratio": 30,
                  "peak_factor": 10, "avg_object_kb": 30, "retention_years": 7},
        "latency_target_ms": 300,
        "constraints": ["External payment provider can be slow or fail", "Compliance: do not store raw card data"],
        "prompts": [
            "How do you make 'create order' idempotent?",
            "Where do you hold the inventory reservation and how does it expire?",
            "Which data may be cached and which must always be read from the source of truth?",
            "Walk through what happens if the payment webhook arrives twice.",
        ],
        "needs": {"read_heavy": True, "async": True, "persistence": True, "strong_consistency": True,
                  "relational_ok": True, "needs_auth": True, "media": True, "search": True, "rate_limit": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Shopper", 0, 160), _n("cdn", "cdn", "Static + images CDN", 0, 0), _n("gw", "api_gateway", "API gateway", 220, 160, rate_limit=True),
                _n("auth", "auth", "Auth", 220, 20), _n("lb", "load_balancer", "Load balancer", 440, 160),
                _n("app", "app_server", "Checkout service", 660, 160, replicas=4), _n("cache", "cache", "Catalog cache", 880, 20),
                _n("db", "sql_db", "Orders + inventory DB", 880, 200, replicas=2, entities="inventory(sku,available,reserved), reservations(expires_at), orders(idempotency_key unique), payments"),
                _n("q", "queue", "Order events", 660, 340, retry=True, dlq=True), _n("w", "worker", "Fulfilment/notify", 880, 340),
                _n("s", "search", "Catalog search", 440, 340), _n("os", "object_storage", "Product images", 220, 340), _n("mon", "monitoring", "Monitoring", 1080, 160),
            ],
            "edges": [_e("c", "cdn"), _e("cdn", "os"), _e("c", "gw"), _e("gw", "auth"), _e("gw", "lb"), _e("lb", "app"), _e("app", "cache"),
                      _e("app", "db", "txn: reserve+order"), _e("app", "q"), _e("q", "w"), _e("app", "s")],
            "notes": "Inventory and order rows live in one relational store so reservation and order creation are atomic. Catalog reads are cached; stock at checkout is never read from the cache. An idempotency key on order creation makes retries and duplicate webhooks harmless.",
        },
    },
    {
        "id": "notification-platform",
        "title": "Notification platform",
        "difficulty": 2,
        "tier": "large",
        "summary": "Other services send email, SMS and push notifications through one platform with user preferences.",
        "functional": [
            "Accept notification requests from internal services",
            "Respect per-user channel preferences and quiet hours",
            "Deliver via email, SMS and push providers with retries",
            "Report delivery status to the caller",
        ],
        "non_functional": [
            "Burst of millions of messages must not overload providers",
            "Provider outages must not lose notifications",
            "Do not send the same notification twice",
        ],
        "scale": {"dau": 20_000_000, "actions_per_user_per_day": 5, "read_write_ratio": 1,
                  "peak_factor": 8, "avg_object_kb": 2, "retention_years": 1},
        "latency_target_ms": 5000,
        "constraints": ["Third-party provider rate limits", "Marketing blasts and OTP codes share the platform"],
        "prompts": [
            "Why must OTP messages not queue behind a marketing blast?",
            "How do you deduplicate when a caller retries?",
            "How do you apply provider rate limits without losing messages?",
            "What is your dead-letter policy and who sees it?",
        ],
        "needs": {"read_heavy": False, "async": True, "persistence": True, "high_write": True, "needs_auth": True,
                  "rate_limit": True, "relational_ok": True, "shard": True},
        "reference": {
            "nodes": [
                _n("c", "client", "Internal services", 0, 160), _n("gw", "api_gateway", "API gateway", 200, 160, rate_limit=True), _n("auth", "auth", "Service auth", 200, 20),
                _n("app", "app_server", "Intake API", 420, 160, replicas=4), _n("db", "nosql_db", "Status + prefs store", 640, 20, replicas=3, shards=8, entities="notifications(id, idempotency_key, status), preferences(user, channel, quiet_hours)"),
                _n("q", "queue", "Priority queues (otp / bulk)", 640, 160, retry=True, dlq=True), _n("w", "worker", "Channel workers", 860, 160, replicas=10),
                _n("cache", "cache", "Preference cache", 420, 320), _n("mon", "monitoring", "Monitoring", 1060, 160),
            ],
            "edges": [_e("c", "gw"), _e("gw", "auth"), _e("gw", "app"), _e("app", "q"), _e("app", "cache"), _e("app", "db"), _e("q", "w"), _e("w", "db", "status")],
            "notes": "Intake validates, deduplicates by idempotency key and enqueues; nothing is sent inline. Separate priority queues keep OTP fast. Workers apply per-provider rate limits, retry with backoff, and park failures in a dead-letter queue.",
        },
    },
]


def get_scenario(scenario_id: str) -> dict[str, Any] | None:
    return next((s for s in SCENARIOS if s["id"] == scenario_id), None)


def derive_estimates(scale: dict[str, Any]) -> dict[str, Any]:
    """Back-of-envelope numbers with the working shown so students can check them."""
    dau = scale["dau"]
    per_user = scale["actions_per_user_per_day"]
    rw = max(1, scale["read_write_ratio"])
    peak = scale["peak_factor"]
    total_requests = dau * per_user
    avg_qps = total_requests / 86_400
    peak_qps = avg_qps * peak
    write_share = 1 / (rw + 1)
    write_qps = peak_qps * write_share
    read_qps = peak_qps - write_qps
    writes_per_day = total_requests * write_share
    daily_kb = writes_per_day * scale["avg_object_kb"]
    total_gb = daily_kb * 365 * scale["retention_years"] / 1_000_000
    steps = [
        f"requests/day = DAU {dau:,} x {per_user} actions = {total_requests:,.0f}",
        f"average QPS = {total_requests:,.0f} / 86,400 s = {avg_qps:,.1f}",
        f"peak QPS = {avg_qps:,.1f} x peak factor {peak} = {peak_qps:,.1f}",
        f"read:write = {rw}:1 -> reads {read_qps:,.1f} QPS, writes {write_qps:,.1f} QPS (peak)",
        f"storage = {writes_per_day:,.0f} writes/day x {scale['avg_object_kb']} KB x 365 x {scale['retention_years']} y = {total_gb:,.1f} GB",
    ]
    return {"avg_qps": round(avg_qps, 2), "peak_qps": round(peak_qps, 2), "read_qps": round(read_qps, 2),
            "write_qps": round(write_qps, 2), "storage_gb": round(total_gb, 2), "steps": steps}


def scenario_public(s: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in s.items() if k != "reference"}
    out["estimates"] = derive_estimates(s["scale"])
    return out
