---
title: "Replication"
area: system-design
order: 3
skills: [system-design]
summary: "Keep multiple copies of data for availability and read scaling, and understand the lag it brings."
related:
  - {kind: design, ref: file-sharing, label: File sharing scenario}
self_check:
  - q: "What is replication lag and what anomaly can it cause?"
    a: "The delay before a write on the primary appears on a replica. A user can write then read from a lagging replica and not see their own write (violating read-your-writes)."
  - q: "Compare synchronous and asynchronous replication."
    a: "Synchronous waits for replicas to confirm before acknowledging a write: no data loss on failover but higher latency and lower availability. Asynchronous acknowledges immediately: faster, but recent writes can be lost if the primary fails."
---
## Overview
Replication keeps copies of the same data on several machines to survive failures, serve reads in parallel and place data near users.

## Explanation
- **Leader-follower (primary-replica)**: all writes go to the leader and are streamed to followers; reads can go to followers. Simple, but the leader is a write bottleneck and failover must be handled.
- **Multi-leader**: several nodes accept writes (useful across regions) but conflicts must be resolved (last-write-wins, merging, CRDTs).
- **Leaderless (quorum)**: writes go to W of N nodes and reads query R nodes; if R + W > N, reads overlap the latest write (Dynamo-style systems).
- **Failover**: detect leader failure (heartbeats), elect a new leader, redirect clients. Risks: split brain (two leaders) and lost writes under async replication.
- **Lag mitigation**: read-your-writes by reading from the leader for a short time after a write; monotonic reads by pinning a user to one replica.
- **Replication is not backup**: an accidental DELETE replicates instantly; keep point-in-time backups too.

## Example
A primary and two replicas with asynchronous replication handle 90 percent reads. Profile pages read from replicas; right after a user edits their profile the app reads from the primary for 5 seconds to avoid showing stale data.

## Common interview question
"What happens when the primary database dies?" Describe detection, promotion of the most up-to-date replica, reconfiguring clients, possible loss of un-replicated writes, and how you would test it.

## Common mistake
Assuming replicas are always current, or counting replicas as a backup strategy.
