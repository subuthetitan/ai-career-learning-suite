---
title: "Sharding and Partitioning"
area: system-design
order: 4
skills: [system-design]
summary: "Split data across machines by key to scale writes and storage; choose the key carefully."
related:
  - {kind: design, ref: realtime-chat, label: Real-time chat scenario}
self_check:
  - q: "What problem does consistent hashing solve?"
    a: "With simple hash(key) mod N, changing N remaps almost every key. Consistent hashing places nodes and keys on a ring so adding or removing a node moves only about 1/N of the keys."
  - q: "What is a hot shard and how can it arise?"
    a: "A shard receiving disproportionate traffic, for example because the shard key is a timestamp (all new writes go to the latest range) or a celebrity user. Choose a higher-cardinality or hashed key, or split the hot key."
---
## Overview
Sharding (horizontal partitioning) splits a dataset across multiple nodes so each holds a subset. It scales both storage and write throughput beyond one machine, at the cost of complexity.

## Explanation
- **Strategies**: *range* (keys A-M on shard 1; good for range scans, risk of hot spots), *hash* (even distribution, poor range queries), *directory/lookup* (flexible, but the directory is another dependency), *geographic*.
- **Shard key** decisions dominate: it should have high cardinality, spread load evenly, and match the most common query so most queries touch one shard.
- **Costs**: cross-shard joins and transactions are hard or slow; secondary indexes must be partitioned or scatter-gathered; resharding moves data.
- **Rebalancing**: use many virtual shards (more than nodes) so you can move shards between nodes without rehashing everything.
- **Alternatives first**: caching, read replicas, vertical scaling and better indexes often delay the need for sharding.
- **Related**: partitioning inside a database (table partitions) versus sharding across servers.

## Example
A chat service shards messages by `conversation_id` hash. All messages of one conversation sit on one shard, giving fast ordered history reads, while load spreads across conversations. Sharding by `user_id` would split a group chat's messages across shards.

## Common interview question
"How would you shard a user table with 1 billion rows?" Pick the key by access pattern (user id), hash it into many virtual shards, discuss resharding, hot users, and how to handle queries not keyed by user id (secondary index service).

## Common mistake
Sharding too early, or choosing a shard key like creation time that concentrates all writes on one shard.
