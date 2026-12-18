---
title: "Sorting Algorithms"
area: dsa
order: 8
skills: [algo-sorting]
summary: "Compare the classic sorts by time, space, and stability, and know when each is used."
related:
  - {kind: coding, ref: algo-sorting, label: Sorting problems}
  - {kind: algorithm, ref: merge-sort, label: Merge sort visualiser}
self_check:
  - q: "What does it mean for a sort to be stable and why does it matter?"
    a: "Equal keys keep their original relative order. It matters when sorting by multiple keys in passes, for example sort by name, then stable-sort by department."
  - q: "Why is the lower bound for comparison-based sorting O(n log n)?"
    a: "There are n! possible orderings and each comparison gives one bit of information, so at least log2(n!) which is about n log n comparisons are needed in the worst case."
---
## Overview
Sorting arranges data in order, enabling binary search, deduplication, merging and many greedy algorithms. Which algorithm you choose depends on size, memory, stability and input shape.

## Explanation
| Algorithm | Best | Average | Worst | Space | Stable |
|---|---|---|---|---|---|
| Bubble / insertion | O(n) | O(n^2) | O(n^2) | O(1) | yes |
| Selection | O(n^2) | O(n^2) | O(n^2) | O(1) | no |
| Merge sort | O(n log n) | O(n log n) | O(n log n) | O(n) | yes |
| Quick sort | O(n log n) | O(n log n) | O(n^2) | O(log n) | no |
| Heap sort | O(n log n) | O(n log n) | O(n log n) | O(1) | no |
| Counting sort | O(n + k) | O(n + k) | O(n + k) | O(k) | yes |

- **Merge sort** divides, sorts halves, merges; predictable and great for linked lists and external data.
- **Quick sort** partitions around a pivot; fast in practice, worst case on bad pivots (randomise or use median-of-three).
- **Insertion sort** is excellent for tiny or nearly sorted arrays, which is why library sorts use it for small chunks (Python's Timsort mixes merge and insertion).
- **Counting/radix sort** avoid comparisons when keys are small integers.

## Example
```python
def merge(a, b):
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:          # <= keeps the sort stable
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    return out + a[i:] + b[j:]
```

## Common interview question
"Which sort would you use for a million records that are almost sorted?" Insertion-sort-like adaptive behaviour (Timsort) is ideal; explain why quick sort with a naive pivot may degrade.

## Common mistake
Quoting only average cases. State best/average/worst, space, and stability, and say which input makes the worst case happen.
