---
title: "Graphs"
area: dsa
order: 5
skills: [ds-graphs, ds-stacks-queues]
summary: "Nodes and edges, how to store them, and BFS, DFS and shortest paths."
related:
  - {kind: coding, ref: ds-graphs, label: Graph problems}
  - {kind: algorithm, ref: bfs, label: BFS visualiser}
self_check:
  - q: "When do you prefer an adjacency list over an adjacency matrix?"
    a: "For sparse graphs (edges much fewer than V^2). A list uses O(V+E) memory and iterates only real neighbours; a matrix uses O(V^2) memory."
  - q: "Why does BFS find shortest paths in an unweighted graph?"
    a: "It explores nodes in order of distance (all nodes at distance d before d+1) using a queue, so the first time it reaches a node is along a path with the fewest edges."
---
## Overview
A graph is a set of vertices connected by edges, which may be directed or undirected and weighted or not. Maps, dependencies, social networks and state spaces are all graphs.

## Explanation
- **Representation**: adjacency list (`dict[node] -> list[neighbours]`) for most problems; matrix for dense graphs or constant-time edge checks.
- **BFS** (queue): level by level; shortest path in unweighted graphs, O(V+E).
- **DFS** (recursion or stack): go deep then backtrack; connected components, cycle detection, topological sort, O(V+E).
- Always keep a **visited** set, otherwise cycles cause infinite loops.
- **Topological sort** orders a directed acyclic graph so every edge goes forward (task scheduling); fails if a cycle exists.
- **Dijkstra** finds shortest paths with non-negative weights using a priority queue, O((V+E) log V). Negative weights need Bellman-Ford.
- **Union-Find** answers "are these connected?" quickly under edge additions.

## Example
```python
from collections import deque
def shortest_steps(graph, src, dst):
    dist, q = {src: 0}, deque([src])
    while q:
        u = q.popleft()
        if u == dst:
            return dist[u]
        for v in graph[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return -1
```

## Common interview question
"Number of islands in a grid." Treat each land cell as a node with up to four neighbours, run DFS/BFS from each unvisited land cell and count how many searches you start.

## Common mistake
Marking nodes visited when they are *popped* rather than when they are *enqueued* in BFS, which lets the same node enter the queue many times, and forgetting disconnected components when starting the search from a single node.
