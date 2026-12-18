---
title: "CAP Theorem Basics"
area: system-design
order: 8
skills: [system-design]
summary: "During a network partition a system must choose between consistency and availability."
related:
  - {kind: library, ref: system-design/consistency, label: Consistency models}
self_check:
  - q: "State the CAP theorem precisely."
    a: "When a network partition occurs, a distributed data store cannot provide both linearizable consistency and availability (every non-failing node answering every request); it must sacrifice one."
  - q: "Why is 'pick two of three' misleading?"
    a: "Partitions are not optional in a distributed system, so the real choice is between consistency and availability only while a partition is happening. Without a partition you can have both; PACELC adds that even then you trade latency against consistency."
---
## Overview
CAP names three properties of a distributed data store: **Consistency** (every read sees the latest write, linearizability), **Availability** (every request to a working node gets a non-error response), and **Partition tolerance** (the system continues despite dropped or delayed messages between nodes).

## Explanation
- Networks fail, so partitions will happen; the practical decision is what to do *during* one.
- **CP behaviour**: refuse or delay some requests to avoid returning stale or conflicting data (for example a minority side of a consensus cluster stops accepting writes). Suits ledgers, coordination services, inventory.
- **AP behaviour**: keep answering from local data and reconcile later, accepting stale reads and conflicts. Suits shopping carts, feeds, caches, DNS.
- **PACELC** extends it: if Partition, choose Availability or Consistency; Else (normal operation), choose Latency or Consistency. Synchronous cross-region replication costs latency even with no partition.
- Classification of real products is approximate and configurable (quorum settings change a database's behaviour).
- CAP is about linearizability; ACID's "C" is a different idea.

## Example
Two data centres lose connectivity. A CP store makes one side read-only or unavailable until it can talk to a quorum. An AP store lets both sides accept writes, then merges or picks a winner when the link heals, possibly losing one update unless conflicts are handled.

## Common interview question
"Is your design CP or AP?" Say it depends per feature: payments and seat allocation CP; activity feed and view counters AP; and explain how the user experience copes.

## Common mistake
Labelling a database "CA". A distributed system cannot opt out of partitions; a single-node system trivially has C and A but is not distributed.
