---
title: "Searching and Binary Search"
area: dsa
order: 7
skills: [algo-binary-search]
summary: "Halve the search space each step, on arrays and on answers."
related:
  - {kind: coding, ref: algo-binary-search, label: Binary search problems}
  - {kind: algorithm, ref: binary-search, label: Binary search visualiser}
self_check:
  - q: "Why does binary search need sorted input?"
    a: "It discards half the range by comparing with the middle; that is only valid if everything on one side is guaranteed to be smaller (or larger)."
  - q: "How do you avoid integer overflow when computing the midpoint in fixed-width languages?"
    a: "Use mid = lo + (hi - lo) / 2 instead of (lo + hi) / 2."
---
## Overview
Linear search checks items one by one: O(n). Binary search works on **sorted** data and compares with the middle element to discard half the remaining range each step: O(log n).

## Explanation
Maintain a range `[lo, hi]` and an invariant about where the answer lies. The loop ends when the range is empty.
- **Exact match**: return index when `a[mid] == x`.
- **Lower bound** (first position with value >= x): when `a[mid] >= x` keep the left half including `mid`.
- **Search on the answer**: if "is value v feasible?" is monotone (false...false true...true) you can binary search v itself, for example the minimum shipping capacity or smallest speed to finish on time.
Choose the loop form (`lo < hi` versus `lo <= hi`) and the update rules together, and keep them consistent.

## Example
```python
def lower_bound(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo          # first index with a[i] >= x (len(a) if none)
```

## Common interview question
"Search in a rotated sorted array." One half around `mid` is always sorted; check whether the target lies in that sorted half and recurse into the half that can contain it. State O(log n).

## Common mistake
Infinite loops from `lo = mid` when `mid` rounds down to `lo`, and off-by-one errors at the boundaries. Test arrays of size 0, 1 and 2 by hand.
