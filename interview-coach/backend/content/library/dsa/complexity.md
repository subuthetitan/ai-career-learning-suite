---
title: "Time and Space Complexity"
area: dsa
order: 1
skills: [complexity]
summary: "Describe how cost grows with input size, and reason about it without running code."
related:
  - {kind: coding, ref: complexity, label: Practice problems tagged complexity}
  - {kind: interview, ref: dsa, label: DSA mock interview}
self_check:
  - q: "What is the time complexity of looping over an array of n items and, for each item, scanning the whole array again?"
    a: "O(n^2). The outer loop runs n times and the inner loop runs n times for each, so about n*n basic steps."
  - q: "Why do we drop constants and lower-order terms in Big-O?"
    a: "Big-O describes growth as n becomes large. 3n^2 + 10n + 7 is dominated by n^2, and constants depend on hardware, so O(n^2) is the useful summary."
---
## Overview
Complexity analysis answers: *if the input gets ten times bigger, how much slower or hungrier does my code get?* It is expressed with Big-O notation, an upper bound on growth. Interviewers use it to compare solutions before any code is written.

## Explanation
Count the dominant repeated work as a function of input size `n`.

| Class | Typical source | n = 1,000,000 (rough steps) |
|---|---|---|
| O(1) | array index, hash lookup (average) | 1 |
| O(log n) | binary search, balanced tree lookup | ~20 |
| O(n) | single scan | 10^6 |
| O(n log n) | efficient sorting | ~2 x 10^7 |
| O(n^2) | nested loops over the same input | 10^12 (too slow) |
| O(2^n) | trying every subset | impossible |

Rules of thumb: sequential blocks add (`O(n) + O(n)` is `O(n)`), nested loops multiply, halving the problem each step gives `log n`, and recursion cost is (number of calls) x (work per call). **Space complexity** counts extra memory your algorithm allocates, including the recursion stack, but not the input itself. **Amortised** cost averages over a sequence of operations: appending to a dynamic array is O(1) amortised even though an occasional resize copies everything.

## Example
```python
def has_duplicate(nums):          # O(n) time, O(n) space
    seen = set()
    for x in nums:
        if x in seen:
            return True
        seen.add(x)
    return False
```
The nested-loop alternative compares every pair: O(n^2) time but O(1) space. This is a classic **time-space trade-off**.

## Common interview question
"Your solution is O(n^2). Can you do better, and what would it cost?" A strong answer names the repeated work (re-scanning), proposes a data structure that removes it (hash set, sorting, two pointers), and states the new time *and* space.

## Common mistake
Saying a loop is O(1) because it has a fixed-looking body when the body calls something linear (for example `list.index`, string concatenation in a loop, or `x in list`). Always account for the cost of every operation you call.
