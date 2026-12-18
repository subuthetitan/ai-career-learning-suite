---
title: "Dynamic Programming"
area: dsa
order: 9
skills: [algo-dp, algo-recursion-backtracking, algo-greedy]
summary: "Solve overlapping subproblems once; recognise the state, transition and base case."
related:
  - {kind: coding, ref: algo-dp, label: Dynamic programming problems}
self_check:
  - q: "What two properties must a problem have for dynamic programming to apply?"
    a: "Optimal substructure (an optimal solution is built from optimal solutions of subproblems) and overlapping subproblems (the same subproblems recur, so caching helps)."
  - q: "How is memoisation different from tabulation?"
    a: "Memoisation is top-down: recurse and cache results on demand. Tabulation is bottom-up: fill a table in dependency order, usually iteratively."
---
## Overview
Dynamic programming (DP) turns an exponential recursion into polynomial time by remembering answers to subproblems. The skill is *defining the state* so that the answer to a bigger problem is a simple combination of smaller states.

## Explanation
A reliable recipe:
1. **State**: what minimal information describes a subproblem? (`dp[i]` = best answer using the first `i` items.)
2. **Transition**: how does a state depend on smaller states?
3. **Base cases** and **order** of computation.
4. **Answer**: which state(s) hold the final result?
5. **Optimise space** if each row depends only on the previous one.

Classic families: 1D (climbing stairs, house robber), 2D grids and sequences (unique paths, edit distance, longest common subsequence), knapsack (choose items under a capacity), and interval/partition problems.
**Greedy** is different: it commits to a locally best choice without revisiting, which is only correct when a proof (exchange argument) exists. DP is the safe fallback when greedy fails (coin change with arbitrary denominations).

## Example
```python
def min_coins(coins, amount):
    INF = amount + 1
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                dp[a] = min(dp[a], dp[a - c] + 1)
    return dp[amount] if dp[amount] < INF else -1   # O(amount * len(coins))
```

## Common interview question
"Longest common subsequence of two strings." State `dp[i][j]` = LCS of first `i` and first `j` characters; if characters match take `dp[i-1][j-1] + 1`, else the max of dropping one character. O(nm) time and space (O(min(n,m)) space with two rows).

## Common mistake
Writing the recursion without identifying the state, then memoising on too many variables (huge tables) or too few (wrong answers). Say aloud what each index means before coding.
