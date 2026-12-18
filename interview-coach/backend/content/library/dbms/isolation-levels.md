---
title: "Isolation Levels"
area: dbms
order: 6
skills: [dbms]
summary: "Which concurrency anomalies each SQL isolation level permits."
related:
  - {kind: library, ref: dbms/transactions, label: Transactions}
self_check:
  - q: "What is a non-repeatable read?"
    a: "A transaction reads the same row twice and gets different values because another transaction committed an update in between."
  - q: "What is a phantom read?"
    a: "Re-running the same range query in one transaction returns a different set of rows because another transaction inserted or deleted rows that match."
---
## Overview
Isolation levels trade correctness for concurrency. Lower levels allow more anomalies but block less.

## Explanation
Anomalies:
- **Dirty read**: reading another transaction's uncommitted change.
- **Non-repeatable read**: a row read twice changes.
- **Phantom read**: a repeated range query returns new or missing rows.
- **Lost update / write skew**: two transactions read then write based on stale reads (write skew occurs under snapshot isolation).

| Level | Dirty read | Non-repeatable read | Phantom |
|---|---|---|---|
| Read uncommitted | possible | possible | possible |
| Read committed | prevented | possible | possible |
| Repeatable read | prevented | prevented | possible (by the SQL standard) |
| Serializable | prevented | prevented | prevented |

Implementation differs by engine: PostgreSQL and Oracle default to read committed using MVCC; MySQL InnoDB defaults to repeatable read; **snapshot isolation** is stronger than the standard's repeatable read in some engines but still allows write skew. Serializable may use strict locking or serialisable snapshot isolation and can abort transactions that must be retried.

## Example
Two doctors on call each check "at least two doctors are on call?" (true), then each removes themselves. Under snapshot isolation both succeed and nobody is on call (write skew). Serializable isolation, or locking the rows read, prevents it.

## Common interview question
"Which isolation level would you use for a bank transfer and why?" At least repeatable read with row locks or serializable for balance checks; explain the cost (aborts, lower throughput).

## Common mistake
Memorising the table without being able to give a concrete example of each anomaly.
