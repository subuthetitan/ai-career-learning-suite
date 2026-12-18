---
title: "Arrays and Strings"
area: dsa
order: 2
skills: [ds-arrays, ds-strings, algo-two-pointers, algo-sliding-window]
summary: "Contiguous storage, constant-time indexing, and the patterns built on top of it."
related:
  - {kind: coding, ref: ds-arrays, label: Array problems}
  - {kind: coding, ref: algo-sliding-window, label: Sliding window problems}
  - {kind: coding, ref: algo-two-pointers, label: Two pointer problems}
self_check:
  - q: "Why is inserting at the front of an array O(n) but reading by index O(1)?"
    a: "Indexing computes an address from the base address plus index times element size. Inserting at the front must shift every later element one slot to make room."
  - q: "When does a sliding window beat checking all subarrays?"
    a: "When the quantity you track can be updated incrementally as the window moves (add one element, remove one), turning an O(n*k) or O(n^2) scan into O(n)."
---
## Overview
An array stores elements in adjacent memory, so the address of element `i` is computed directly. That gives O(1) reads and writes by index and excellent cache behaviour, at the price of costly insertion and deletion in the middle.

## Explanation
- **Dynamic arrays** (Python `list`, Java `ArrayList`) grow by allocating a bigger block and copying; append is O(1) amortised.
- **Strings** are arrays of characters; in many languages they are immutable, so building a long string with repeated `+=` creates many copies (use a list and `join`, or a builder).
- **Prefix sums** precompute running totals so any range sum is `prefix[r+1] - prefix[l]` in O(1).
- **Two pointers** walk from both ends (or at different speeds) of a sorted or structured array to find pairs, partition, or compress in place.
- **Sliding window** keeps a contiguous range and updates a running value as the window expands and shrinks; ideal for "longest/shortest subarray with property".

## Example
Longest substring without repeating characters, with a window and a map of last positions:
```python
def longest_unique(s):
    last, start, best = {}, 0, 0
    for i, ch in enumerate(s):
        if ch in last and last[ch] >= start:
            start = last[ch] + 1          # shrink the window past the duplicate
        last[ch] = i
        best = max(best, i - start + 1)
    return best
```
Each index is visited once: O(n) time, O(alphabet) space.

## Common interview question
"Given a sorted array, find two numbers that sum to a target." Expect two pointers (O(n), O(1) space) and a discussion of why the hash-map version needs O(n) space and why sortedness is what makes the pointers valid.

## Common mistake
Off-by-one errors on window boundaries, and forgetting empty-input and single-element cases. State your invariant ("window `[start, i]` has no repeats") and check it after every update.
