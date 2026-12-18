---
title: "Consistency Models"
area: system-design
order: 7
skills: [system-design]
summary: "What readers are guaranteed to see: strong, eventual, and the options in between."
related:
  - {kind: design, ref: campus-event-registration, label: Campus event registration scenario}
self_check:
  - q: "Give an example where eventual consistency is acceptable and one where it is not."
    a: "Acceptable: like counts or follower counts, which may lag briefly. Not acceptable: bank balance checks, seat or stock allocation, where stale reads could oversell or overdraw."
  - q: "What is read-your-writes consistency?"
    a: "After a client writes a value, its own later reads see that write (or a newer value), even if other clients may still see older data."
---
## Overview
In a distributed or replicated system, consistency describes which values a read may return after writes. Stronger guarantees are easier to reason about but cost latency and availability.

## Explanation
- **Strong consistency / linearizability**: every read sees the latest committed write, as if there were one copy. Needed for uniqueness, balances, inventory.
- **Eventual consistency**: if no new writes occur, all replicas converge. Reads may be stale in the meantime. Cheap and highly available.
- **Session guarantees** in between: *read-your-writes*, *monotonic reads* (never go back in time), *causal consistency* (a reply is never seen before the message it replies to).
- **Techniques**: quorum reads/writes (R + W > N), consensus protocols (Raft, Paxos) for a single agreed order, version vectors, conflict-free replicated data types, last-write-wins (simple but can lose updates).
- **Design guidance**: identify which data needs strong consistency (keep it in a transactional store) and let the rest be eventual. Make operations idempotent and design the user experience for lag ("your changes may take a minute").
- **Transactions across services** usually use sagas and compensation rather than two-phase commit.

## Example
Flash-sale stock: the "remaining items" shown on the product page can be eventually consistent (cached), but the final decrement at checkout uses a conditional update on the primary database, so two buyers cannot both get the last item.

## Common interview question
"Where would you accept eventual consistency in this design?" Name specific data (counters, feeds, search index) and what the user sees during the inconsistency window.

## Common mistake
Saying a system is "consistent" without specifying which guarantee, or applying the strongest model everywhere.
