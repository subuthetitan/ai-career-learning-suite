---
title: "Microservices"
area: system-design
order: 6
skills: [system-design]
summary: "Independently deployable services around business capabilities, and the costs they bring."
related:
  - {kind: design, ref: ecommerce-checkout, label: E-commerce checkout scenario}
self_check:
  - q: "Name two disadvantages of microservices compared with a monolith."
    a: "Network calls add latency and failure modes, and distributed transactions, debugging and operations (deployment, monitoring, versioning) become much harder."
  - q: "What is a saga?"
    a: "A sequence of local transactions across services where each step has a compensating action; if one step fails, previous steps are undone by running their compensations, replacing a distributed transaction."
---
## Overview
In a microservice architecture an application is split into small services, each owning a business capability and its data, communicating over the network. A **monolith** is a single deployable unit.

## Explanation
- **Benefits**: independent deploys and scaling, team autonomy, technology choice, fault isolation.
- **Costs**: network unreliability (timeouts, retries, partial failure), distributed data consistency, observability (tracing, central logs), versioned APIs, and operational overhead.
- **Data ownership**: each service owns its database; others use its API or events, never its tables. This avoids hidden coupling but removes cross-service joins and ACID transactions.
- **Communication**: synchronous (REST, gRPC) is simple but couples availability; asynchronous events decouple at the price of eventual consistency.
- **Resilience patterns**: timeouts, retries with backoff and jitter, circuit breakers, bulkheads, idempotent operations.
- **Supporting pieces**: API gateway, service discovery, config management, centralised auth.
- **Start with a modular monolith** unless team and scale demand otherwise; split along clear boundaries when a real need appears.

## Example
Checkout calls `Inventory` and `Payment`. If payment fails after inventory was reserved, a saga runs the compensation `ReleaseInventory`. A circuit breaker on `Payment` fails fast when it is unhealthy instead of tying up threads.

## Common interview question
"Would you build this campus app as microservices?" Usually no: one small team and low traffic favour a well-structured monolith; explain what signals would trigger splitting.

## Common mistake
Splitting by technical layer (a "database service") or sharing one database across services, which yields a distributed monolith with the downsides of both.
