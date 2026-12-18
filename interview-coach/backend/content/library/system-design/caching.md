---
title: "Caching"
area: system-design
order: 2
skills: [system-design]
summary: "Keep hot data close to the consumer; the hard parts are invalidation and consistency."
related:
  - {kind: design, ref: url-shortener, label: URL shortener scenario}
  - {kind: design, ref: food-ordering, label: Food ordering scenario}
self_check:
  - q: "Describe cache-aside and write-through."
    a: "Cache-aside: the application reads the cache, on a miss reads the database and fills the cache. Write-through: every write goes to the cache and the database together, keeping the cache current at the cost of write latency."
  - q: "What is a cache stampede and how can you mitigate it?"
    a: "When a hot key expires and many requests simultaneously miss and hit the database. Mitigate with request coalescing (one loader per key), randomised TTLs, early refresh, or serving slightly stale data while refreshing."
---
## Overview
A cache stores copies of expensive-to-fetch data in faster storage (memory, edge servers) so repeated requests are cheap. Caches exist at many layers: browser, CDN, application memory, a shared cache such as Redis, and database buffers.

## Explanation
- **Patterns**: *cache-aside* (lazy loading; most common), *read-through*, *write-through*, *write-back* (fast but risks data loss), *write-around*.
- **Eviction**: LRU (least recently used), LFU, FIFO, TTL expiry. Size the cache for the hot working set, not all data.
- **Invalidation**: delete or update on write, or accept staleness bounded by a TTL. "There are only two hard things..." is a joke because stale data is a real source of bugs.
- **Hit ratio** drives benefit: average latency = hit x cache time + miss x (cache + origin time).
- **Problems**: stampede, *penetration* (queries for keys that never exist; cache negative results or use a Bloom filter), *hot keys* (replicate or shard them).
- **Do not cache** data that must be exactly current (stock at checkout, account balance for a debit decision) unless you can invalidate precisely.

## Example
Hit ratio 95 percent, cache 1 ms, database 20 ms: average = 0.95 x 1 + 0.05 x 21 = 2.0 ms versus 20 ms uncached, a tenfold improvement and a 20x drop in database load.

## Common interview question
"How do you keep the cache consistent with the database?" Write to the database first, then delete the cache entry (cache-aside); accept a small stale window; for strict needs read from the source of truth.

## Common mistake
Adding a cache without defining the invalidation story, so stale data surprises users, or caching per-user data under a shared key.
