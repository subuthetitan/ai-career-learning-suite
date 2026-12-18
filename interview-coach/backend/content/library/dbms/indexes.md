---
title: "Indexes"
area: dbms
order: 3
skills: [dbms]
summary: "Auxiliary structures that speed up reads at the cost of writes and space."
related:
  - {kind: library, ref: dbms/sql, label: SQL fundamentals}
self_check:
  - q: "Why do most databases use B+ trees for indexes?"
    a: "They stay balanced, have high fan-out so few disk reads per lookup, store sorted keys in linked leaves for range scans, and match page-based storage."
  - q: "What is the leftmost prefix rule for a composite index on (a, b, c)?"
    a: "The index can serve filters on a, on (a, b), and on (a, b, c), but not efficiently on b or c alone."
---
## Overview
An index is a separate sorted structure that maps column values to row locations so the database can find rows without scanning the whole table. A lookup becomes O(log n) page reads instead of O(n).

## Explanation
- **B+ tree** (default): supports equality, range (`BETWEEN`, `<`), prefix and `ORDER BY`. **Hash index**: equality only.
- **Clustered index**: determines the physical order of rows (one per table; often the primary key). **Secondary (non-clustered)** indexes store key plus a pointer or primary key.
- **Composite index**: order of columns matters (leftmost prefix). Put equality columns before range columns.
- **Covering index**: contains every column a query needs, so the table need not be read.
- **Costs**: each index uses space and must be updated on every INSERT/UPDATE/DELETE, slowing writes.
- **When an index is ignored**: a function on the column (`WHERE LOWER(name) = ...`), a leading wildcard (`LIKE '%x'`), low selectivity (a boolean column), or small tables where scanning is cheaper.
- Use `EXPLAIN` to see whether a query uses an index scan or a full scan.

## Example
```sql
CREATE INDEX idx_orders_cust_date ON orders (customer_id, created_at);
-- served well:  WHERE customer_id = 7 AND created_at >= '2026-01-01'
-- not served:   WHERE created_at >= '2026-01-01'   (skips the leftmost column)
```

## Common interview question
"A query on a 50-million-row table is slow. What do you do?" Run EXPLAIN, check selectivity and existing indexes, add or reorder a composite index to match filter and sort, avoid functions on indexed columns, and measure again.

## Common mistake
Indexing every column. Over-indexing slows writes and wastes memory; index for real query patterns.
