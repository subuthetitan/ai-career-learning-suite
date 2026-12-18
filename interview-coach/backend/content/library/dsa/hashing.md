---
title: "Hashing and Hash Tables"
area: dsa
order: 6
skills: [ds-hashing]
summary: "Near-constant-time lookup by turning keys into array positions, and what happens on collisions."
related:
  - {kind: coding, ref: ds-hashing, label: Hash map problems}
self_check:
  - q: "What is a hash collision and how can it be handled?"
    a: "Two different keys map to the same bucket. Chaining stores a small list per bucket; open addressing probes for another free slot."
  - q: "Why must keys of a hash table be effectively immutable?"
    a: "If a key's contents change after insertion its hash changes, so lookups go to a different bucket and the entry becomes unreachable."
---
## Overview
A hash table maps keys to values by computing `hash(key) mod capacity` to pick a bucket. With a good hash function and a bounded load factor, insert, lookup and delete are O(1) on average.

## Explanation
- **Collisions** are unavoidable (more keys than buckets). *Chaining* keeps a list per bucket; *open addressing* probes linearly, quadratically, or by double hashing.
- **Load factor** = entries / buckets. When it passes a threshold (around 0.7) the table **resizes** and rehashes everything, which is why insertion is O(1) *amortised*.
- Worst case is O(n) if many keys collide, which is why attackers can target weak hash functions.
- **Sets** are hash tables without values: constant-time membership.
- Common patterns: frequency counting, complement lookup (`target - x`), grouping by a canonical key (sorted letters for anagrams), and remembering first-seen positions.

## Example
```python
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
```
O(n) time, O(n) space, one pass.

## Common interview question
"How would you design a hash map from scratch?" Cover the hash function, bucket array, collision strategy, load-factor driven resizing, and the amortised cost of resizing.

## Common mistake
Claiming hash tables are always O(1). The honest statement is "average O(1), worst case O(n)", and iteration order is not sorted order.
