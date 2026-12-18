---
title: "ACID Properties"
area: dbms
order: 5
skills: [dbms]
summary: "Atomicity, Consistency, Isolation, Durability, and who enforces each."
related:
  - {kind: library, ref: dbms/isolation-levels, label: Isolation levels}
self_check:
  - q: "Which component of a database mainly provides durability, and how?"
    a: "The recovery manager, using a write-ahead log flushed to stable storage before commit is acknowledged, so committed data survives crashes."
  - q: "Is ACID consistency the same as CAP consistency?"
    a: "No. ACID consistency means a transaction takes the database from one valid state (satisfying constraints) to another. CAP consistency is about all replicas returning the latest write (linearizability)."
---
## Overview
ACID is the contract that transactional databases offer so applications can reason about correctness even with crashes and concurrency.

## Explanation
- **Atomicity**: all or nothing. Implemented with logging and undo/rollback.
- **Consistency**: a committed transaction leaves the database satisfying all declared constraints (keys, foreign keys, checks). The database enforces declared rules; the application must still define the right rules and transactions.
- **Isolation**: concurrent transactions behave as if run one after another, to the degree allowed by the chosen isolation level. Implemented with locks or MVCC.
- **Durability**: once commit returns, the data survives power loss. Implemented by flushing the WAL to disk (fsync) and replication.
- **BASE** (basically available, soft state, eventual consistency) describes the looser model of many distributed NoSQL stores, trading some guarantees for availability and scale.

## Example
Booking a seat: *atomicity* means the seat row and payment row change together; *consistency* means the unique (flight, seat) constraint holds; *isolation* stops two bookings seeing the seat free at once; *durability* means a crash right after "confirmed" does not lose the booking.

## Common interview question
"Which ACID property does this scenario break?" Practise mapping symptoms: partial update after crash (atomicity), lost update under concurrency (isolation), data missing after restart (durability), violated constraint (consistency).

## Common mistake
Treating the letters as independent switches. Isolation, for example, is a spectrum; stronger isolation costs throughput.
