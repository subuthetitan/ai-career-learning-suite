---
title: "Joins"
area: dbms
order: 7
skills: [dbms]
summary: "Combining rows from tables: inner, outer, cross and self joins, and how they execute."
related:
  - {kind: library, ref: dbms/indexes, label: Indexes}
self_check:
  - q: "What is the difference between INNER JOIN and LEFT JOIN?"
    a: "INNER JOIN returns only rows with a match on both sides. LEFT JOIN returns every row from the left table, with NULLs for right-side columns when there is no match."
  - q: "Why might a join be slow and how do you speed it up?"
    a: "Without an index on the join columns the engine may compare many rows (nested loops) or build large hash tables. Index the join keys, filter early, and select only needed columns."
---
## Overview
A join combines rows from two tables based on a condition, usually a foreign key matching a primary key.

## Explanation
- **INNER JOIN**: matches only.
- **LEFT / RIGHT OUTER JOIN**: keep all rows of one side; unmatched columns are NULL. **FULL OUTER JOIN** keeps both.
- **CROSS JOIN**: every pairing (Cartesian product), n x m rows.
- **Self join**: a table joined to itself, such as employee and manager.
- **Filtering placement**: a condition on the right table in `WHERE` after a LEFT JOIN turns it into an inner join (NULL rows are filtered); put it in the `ON` clause to keep unmatched rows.
- **Join algorithms**: *nested loop* (good with an index on the inner table), *hash join* (builds a hash table on the smaller input; good for large unsorted equality joins), *merge join* (both inputs sorted on the key).

## Example
```sql
SELECT c.name, COUNT(o.id) AS orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'PAID'
GROUP BY c.id, c.name;   -- customers with 0 paid orders still appear with count 0
```

## Common interview question
"Find employees earning more than their manager." Self join `employees e JOIN employees m ON e.manager_id = m.id WHERE e.salary > m.salary`.

## Common mistake
Joining on non-unique columns and accidentally multiplying rows, which silently inflates `SUM` and `COUNT`. Check the cardinality of each side.
