---
title: "SQL Fundamentals"
area: dbms
order: 1
skills: [dbms]
summary: "Query structure, execution order, filtering, grouping and subqueries."
related:
  - {kind: interview, ref: technical, label: Technical mock interview}
self_check:
  - q: "What is the logical order in which a SELECT statement is evaluated?"
    a: "FROM (and JOINs), WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, then LIMIT. This is why a column alias from SELECT cannot be used in WHERE."
  - q: "What is the difference between WHERE and HAVING?"
    a: "WHERE filters rows before grouping; HAVING filters groups after aggregation, so it can use aggregate functions."
---
## Overview
SQL is a declarative language: you describe *what* rows you want and the database optimiser decides *how* to fetch them. It covers querying (DQL), changing data (DML: INSERT, UPDATE, DELETE), defining structure (DDL: CREATE, ALTER, DROP) and permissions (DCL).

## Explanation
- **Filtering**: `WHERE` with comparison, `IN`, `BETWEEN`, `LIKE`. Comparisons with `NULL` are never true; use `IS NULL`.
- **Aggregation**: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX` with `GROUP BY`. `COUNT(*)` counts rows; `COUNT(col)` skips NULLs.
- **Subqueries**: a query inside another; *correlated* subqueries reference the outer row. `EXISTS` is often clearer and faster than `IN` for membership tests.
- **Set operations**: `UNION` (distinct), `UNION ALL` (keeps duplicates, cheaper), `INTERSECT`, `EXCEPT`.
- **Window functions**: `ROW_NUMBER()`, `RANK()`, `SUM() OVER (PARTITION BY ... ORDER BY ...)` compute per-row values over related rows without collapsing them.
- **Constraints**: `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, `CHECK`.

## Example
Second-highest salary per department:
```sql
SELECT dept_id, name, salary FROM (
  SELECT dept_id, name, salary,
         DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
  FROM employees
) t WHERE rnk = 2;
```

## Common interview question
"Find customers who have never placed an order." Use `LEFT JOIN orders ... WHERE orders.id IS NULL` or `NOT EXISTS`; explain why `NOT IN` is risky when the subquery can contain NULL.

## Common mistake
Building SQL by string concatenation with user input (SQL injection). Always use parameterised queries.
