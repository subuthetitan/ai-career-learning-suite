---
title: "Load Balancing"
area: system-design
order: 1
skills: [system-design]
summary: "Spread requests across servers, detect failures, and avoid becoming a bottleneck yourself."
related:
  - {kind: design, ref: url-shortener, label: URL shortener scenario}
self_check:
  - q: "Why must servers behind a load balancer ideally be stateless?"
    a: "If any server can handle any request, the balancer can freely route and instances can be added or removed. State kept in a server's memory forces sticky sessions and loses data when the server dies; move state to a shared store."
  - q: "What is the difference between L4 and L7 load balancing?"
    a: "L4 balances using transport information (IP, port) and is fast and simple. L7 understands HTTP, so it can route by path or header, terminate TLS and do content-based decisions at higher cost."
---
## Overview
A load balancer distributes incoming requests across a pool of servers to increase capacity, improve availability and enable rolling deployments.

## Explanation
- **Algorithms**: round robin, weighted round robin (unequal servers), least connections (uneven request cost), IP hash or consistent hashing (same client to same server, useful for caches).
- **Health checks** remove unhealthy servers automatically (active probes and passive error observation).
- **L4 vs L7**: L7 can do path routing (`/api` to one pool, `/static` to another), TLS termination, compression and header rewriting.
- **Sticky sessions** bind a user to one server; they complicate scaling and failover, so prefer shared session storage or signed tokens.
- **Avoiding a new single point of failure**: run the balancers redundantly (active-passive with a virtual IP, or active-active behind DNS/anycast); cloud load balancers are themselves distributed.
- **Global load balancing** uses DNS or anycast to send users to the nearest healthy region.
- **Related**: reverse proxy (hides backends), API gateway (adds auth, rate limiting, routing).

## Example
Three app servers, each handling about 500 requests per second. A balancer using least connections sends a long-running upload to the least busy server instead of pushing it to a server that is already handling several heavy requests, which round robin would not notice.

## Common interview question
"How does the load balancer know a server is down, and what happens to in-flight requests?" Health checks mark it down after N failures; in-flight requests fail unless clients retry safely (idempotent requests) or connections are drained before planned removal.

## Common mistake
Adding a load balancer but leaving it as a single instance, or scaling servers while sessions are still stored in their memory.
