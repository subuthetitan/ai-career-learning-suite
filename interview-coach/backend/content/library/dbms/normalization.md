---
title: "Normalization"
area: dbms
order: 2
skills: [dbms]
summary: "Structuring tables to avoid redundancy and update anomalies, and when to denormalise."
related:
  - {kind: library, ref: dbms/joins, label: Joins}
self_check:
  - q: "What is a functional dependency?"
    a: "X -> Y means that for any two rows with the same value of X, the value of Y is the same; X determines Y."
  - q: "State the difference between 3NF and BCNF."
    a: "3NF allows a dependency X -> A if X is a superkey or A is part of a candidate key. BCNF requires X to be a superkey for every non-trivial dependency, so it is stricter."
---
## Overview
Normalization organises data so each fact is stored once, preventing **update, insertion and deletion anomalies**. It uses functional dependencies to decide how to split tables.

## Explanation
- **1NF**: every cell holds one atomic value; no repeating groups.
- **2NF**: 1NF and no non-key attribute depends on *part* of a composite key.
- **3NF**: 2NF and no non-key attribute depends on another non-key attribute (no transitive dependency).
- **BCNF**: for every non-trivial dependency X -> Y, X is a superkey.
- A good decomposition should be **lossless-join** (re-joining gives the original rows) and ideally **dependency-preserving**.
- **Denormalisation** deliberately duplicates data to avoid joins in read-heavy systems, trading write complexity and consistency risk for speed.

## Example
`Orders(order_id, customer_id, customer_name, product_id, product_price)` repeats `customer_name` per order line and ties `product_price` to the product, not the order. Split into `Customers`, `Products`, `Orders` and `OrderItems(order_id, product_id, qty, price_at_purchase)`. Storing `price_at_purchase` is a deliberate, justified copy because prices change over time.

## Common interview question
"Normalise this table to 3NF." List the functional dependencies first, find the candidate key, then remove partial and transitive dependencies step by step.

## Common mistake
Stating that more normalisation is always better. Highly normalised schemas need more joins; choose the level that fits the workload and justify exceptions.
