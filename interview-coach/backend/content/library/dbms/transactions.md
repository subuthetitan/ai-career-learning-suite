---
title: "Transactions"
area: dbms
order: 4
skills: [dbms]
summary: "Grouping operations into one all-or-nothing unit, with commit, rollback and logging."
related:
  - {kind: library, ref: dbms/acid, label: ACID}
  - {kind: design, ref: ecommerce-checkout, label: E-commerce checkout design}
self_check:
  - q: "What is the purpose of a write-ahead log?"
    a: "Changes are recorded in a sequential log on disk before data pages are modified, so after a crash the database can redo committed work and undo uncommitted work."
  - q: "What happens to a transaction that fails halfway?"
    a: "It is rolled back: all its changes are undone so the database returns to the state before the transaction began."
---
## Overview
A transaction is a sequence of reads and writes treated as a single logical unit of work: either all of it takes effect (**commit**) or none of it does (**rollback**). Transferring money requires debiting one account and crediting another as one unit.

## Explanation
- **Lifecycle**: begin, execute, then commit or abort. A **savepoint** lets you roll back part of a transaction.
- **Recovery**: the database writes changes to a **write-ahead log** (WAL) before applying them. After a crash, *redo* repeats committed changes missing from data pages and *undo* reverses uncommitted ones. Periodic **checkpoints** bound recovery time.
- **Concurrency control**: *locking* (shared/exclusive, two-phase locking) or *MVCC* (each transaction sees a snapshot; readers do not block writers) keeps concurrent transactions from corrupting each other.
- **Idempotency** matters at the application layer: if a client retries a timed-out request, the transaction must not apply twice (use a unique request id).
- Keep transactions short to reduce lock contention, and never hold one open while waiting for user input.

## Example
```sql
BEGIN;
UPDATE accounts SET balance = balance - 500 WHERE id = 1 AND balance >= 500;
UPDATE accounts SET balance = balance + 500 WHERE id = 2;
COMMIT;   -- if the first UPDATE affected 0 rows, ROLLBACK instead
```

## Common interview question
"How do you prevent two buyers purchasing the last item?" Do the check and decrement in one atomic statement (`UPDATE ... SET stock = stock - 1 WHERE stock > 0`) or lock the row, and verify the affected-row count.

## Common mistake
Doing a read in one statement and a dependent write in another outside a transaction (check-then-act race).
