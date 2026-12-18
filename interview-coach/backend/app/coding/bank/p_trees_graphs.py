"""Trees and graphs."""

def _ser(root):
    if root is None:
        return []
    out, q, qi = [], [root], 0
    while qi < len(q):
        n = q[qi]; qi += 1
        if n is None:
            out.append(None)
        else:
            out.append(n[0]); q.append(n[1]); q.append(n[2])
    while out and out[-1] is None:
        out.pop()
    return out

def _rand_tree(r, n, lo=-20, hi=60):
    """Random-shaped binary tree with n nodes (not necessarily a BST)."""
    if n == 0:
        return []
    nodes = [[r.randint(lo, hi), None, None]]
    for _ in range(n - 1):
        new = [r.randint(lo, hi), None, None]
        while True:
            p = r.choice(nodes)
            side = r.choice((1, 2))
            if p[side] is None:
                p[side] = new
                break
        nodes.append(new)
    return _ser(nodes[0])

def _rand_bst(r, n):
    vals = r.sample(range(-40, 80), n)
    root = None
    def ins(node, v):
        if node is None:
            return [v, None, None]
        if v < node[0]:
            node[1] = ins(node[1], v)
        else:
            node[2] = ins(node[2], v)
        return node
    for v in vals:
        root = ins(root, v)
    return _ser(root)

def _bst_case(r):
    n = r.randint(0, 9)
    a = _rand_bst(r, n)
    if a and r.random() < 0.5:
        a[r.randrange(len(a))] = r.choice([x for x in range(-45, 85)])
    return [a]

def _grid(r, h, w, p):
    return [[1 if r.random() < p else 0 for _ in range(w)] for _ in range(h)]

def _maze(r, h, w, p):
    g = _grid(r, h, w, p)
    g[0][0] = 0; g[-1][-1] = 0
    return [g]

def _dag_or_not(r):
    n = r.randint(0, 6)
    edges = []
    perm = list(range(n)); r.shuffle(perm)
    for i in range(n):
        for j in range(i + 1, n):
            if r.random() < 0.3:
                edges.append([perm[i], perm[j]])
    if n >= 2 and r.random() < 0.25:
        a, b = r.sample(range(n), 2)
        edges.append([a, b]); edges.append([b, a])
    return [n, edges]

def _wgraph(r, n, m, hi=20):
    edges = [[r.randint(1, n), r.randint(1, n), r.randint(1, hi)] for _ in range(m)]
    return [n, [e for e in edges if e[0] != e[1]], r.randint(1, n)]

def _big_graph(r):
    n = 20000
    edges = [[i, i + 1, r.randint(1, 9)] for i in range(1, n)] + [[r.randint(1, n), r.randint(1, n), r.randint(1, 50)] for _ in range(60000)]
    return [n, [e for e in edges if e[0] != e[1]], 1]

PROBLEMS = [
 dict(
  id="layer-sweep", title="Layer by Layer", difficulty=2, tags=["trees", "bfs", "queues"], skills=["ds-trees", "ds-stacks-queues"],
  fn="layer_sweep", params=[("root", "TreeNode")], ret="int[][]",
  statement="An org-chart tool shows employees level by level. Given the root of a binary tree, return a list of lists where the `d`-th list contains the values of the nodes at "
            "depth `d`, ordered **left to right**. (Tests write trees in level order with `null` for a missing child, e.g. `[3,9,20,null,null,15,7]`; your function receives real `TreeNode` objects.)",
  constraints=["0 <= number of nodes <= 20000", "-1000 <= val <= 1000"],
  examples=[([[3, 9, 20, None, None, 15, 7]], [[3], [9, 20], [15, 7]], ""), ([[]], [], "Empty tree.")],
  hints=["Nodes at the same depth are discovered 'at the same time' if you explore breadth-first.",
         "Use a queue. Before processing a level, note how many nodes are currently in the queue: that count is the size of the level.",
         "Loop while the queue is non-empty: pop exactly `size` nodes, collect their values into a list, push their non-null children, append the list to the answer."],
  explanation="BFS with level-size snapshots is O(n) time and O(width) space. Recording `len(queue)` at the start of each round separates levels without storing depths.",
  time="O(n)", space="O(w)",
  ref="""
def layer_sweep(root):
    if not root:
        return []
    out = []
    level = [root]
    while level:
        out.append([n.val for n in level])
        level = [c for n in level for c in (n.left, n.right) if c]
    return out
""",
  brute="""
def layer_sweep(root):
    out = []
    def go(n, d):
        if not n:
            return
        if len(out) == d:
            out.append([])
        out[d].append(n.val)
        go(n.left, d + 1)
        go(n.right, d + 1)
    go(root, 0)
    return out
""",
  public=[([[3, 9, 20, None, None, 15, 7]], [[3], [9, 20], [15, 7]]), ([[]], []), ([[1]], [[1]])],
  edge=[("left chain", [[1, 2, None, 3]]), ("right chain", [[1, None, 2, None, 3]]), ("perfect tree", [[1, 2, 3, 4, 5, 6, 7]])],
  gen=lambda r: [_rand_tree(r, r.randint(0, 12))], big=lambda r: [_rand_tree(r, 5000)]),

 dict(
  id="bst-check", title="Is It a Search Tree?", difficulty=2, tags=["trees", "dfs", "recursion"], skills=["ds-trees", "algo-recursion-backtracking"],
  fn="is_search_tree", params=[("root", "TreeNode")], ret="bool",
  statement="A directory index must be a **binary search tree**: for every node, *all* values in its left subtree are strictly smaller than the node's value and *all* values in its right "
            "subtree are strictly larger (so duplicates make a tree invalid). Return `true` if the tree is valid. The empty tree is valid.",
  constraints=["0 <= number of nodes <= 20000", "-10^9 <= val <= 10^9"],
  examples=[([[5, 3, 8, 1, 4]], True, ""), ([[5, 3, 8, None, None, 2, 9]], False, "2 sits in the right subtree of 5 but is smaller than 5.")],
  hints=["Checking only 'left child < node < right child' is not enough. Why?",
         "Every node lives inside an allowed open interval (low, high) inherited from its ancestors.",
         "Recurse with bounds: left child gets `(low, node.val)`, right child `(node.val, high)`. A node outside its interval makes the tree invalid. Start with (-inf, +inf)."],
  explanation="The bounds carry ancestor constraints down, so each node is visited once: O(n) time, O(h) stack. An in-order traversal being strictly increasing is an equivalent test.",
  time="O(n)", space="O(h)",
  ref="""
def is_search_tree(root):
    INF = float("inf")
    stack = [(root, -INF, INF)]
    while stack:
        n, lo, hi = stack.pop()
        if n is None:
            continue
        if not (lo < n.val < hi):
            return False
        stack.append((n.left, lo, n.val))
        stack.append((n.right, n.val, hi))
    return True
""",
  brute="""
def is_search_tree(root):
    out = []
    def walk(n):
        if n:
            walk(n.left); out.append(n.val); walk(n.right)
    walk(root)
    return all(a < b for a, b in zip(out, out[1:]))
""",
  public=[([[5, 3, 8, 1, 4]], True), ([[5, 3, 8, None, None, 2, 9]], False), ([[]], True)],
  edge=[("single node", [[7]]), ("duplicate value", [[2, 2, 2]]), ("deep violation", [[10, 5, 15, None, None, 6, 20]]), ("negative values", [[0, -3, 3]])],
  gen=lambda r: _bst_case(r), big=lambda r: [list(_ser_chain(5000))]),

 dict(
  id="tree-diameter", title="Longest Tree Path", difficulty=2, tags=["trees", "dfs", "recursion"], skills=["ds-trees", "algo-recursion-backtracking"],
  fn="tree_diameter", params=[("root", "TreeNode")], ret="int",
  statement="A network of rooms forms a binary tree. The **diameter** is the number of **edges** on the longest path between any two nodes; the path need not pass through the root. "
            "Return the diameter (0 for an empty tree or a single node).",
  constraints=["0 <= number of nodes <= 20000"],
  examples=[([[1, 2, 3, 4, 5]], 3, "Path 4-2-1-3 (or 5-2-1-3)."), ([[1]], 0, "")],
  hints=["The longest path 'bends' at exactly one node (its highest point). What does the path length at that node depend on?",
         "At each node the best bend equals (height of left subtree) + (height of right subtree), measured in edges.",
         "Do one post-order DFS returning height; update a global best with `left_h + right_h`. Use height -1 for None (or count nodes and subtract)."],
  explanation="Computing heights bottom-up gives each node's best bent path in O(1), so the whole answer is O(n). The common bug is returning the diameter instead of the height from the recursive helper.",
  time="O(n)", space="O(h)",
  ref="""
def tree_diameter(root):
    best = 0
    # iterative post-order to avoid deep recursion
    heights = {}
    stack = [(root, False)]
    while stack:
        n, seen = stack.pop()
        if n is None:
            continue
        if seen:
            lh = heights.get(id(n.left), -1) if n.left else -1
            rh = heights.get(id(n.right), -1) if n.right else -1
            heights[id(n)] = 1 + max(lh, rh)
            best = max(best, lh + rh + 2)
        else:
            stack.append((n, True))
            stack.append((n.left, False))
            stack.append((n.right, False))
    return best if root else 0
""",
  brute="""
def tree_diameter(root):
    if not root:
        return 0
    adj = {}
    def build(n, parent):
        adj.setdefault(id(n), [])
        for c in (n.left, n.right):
            if c:
                adj.setdefault(id(c), [])
                adj[id(n)].append(id(c)); adj[id(c)].append(id(n))
                build(c, n)
    build(root, None)
    def far(s):
        dist = {s: 0}
        q = [s]
        for x in q:
            for y in adj[x]:
                if y not in dist:
                    dist[y] = dist[x] + 1
                    q.append(y)
        return max(dist.items(), key=lambda kv: kv[1])
    a, _ = far(id(root))
    return far(a)[1]
""",
  public=[([[1, 2, 3, 4, 5]], 3), ([[1]], 0), ([[]], 0)],
  edge=[("chain", [[1, 2, None, 3, None, 4]]), ("bend below root", [[1, 2, None, 3, 4, 5, None, None, 6]]), ("two nodes", [[1, None, 2]])],
  gen=lambda r: [_rand_tree(r, r.randint(0, 14))], big=lambda r: [_rand_tree(r, 5000)]),

 dict(
  id="island-count", title="Count the Islands", difficulty=2, tags=["graphs", "grids", "dfs", "bfs"], skills=["ds-graphs", "algo-recursion-backtracking"],
  fn="island_count", params=[("grid", "int[][]")], ret="int",
  statement="A satellite image is a grid of `1` (land) and `0` (water). An **island** is a maximal group of land cells connected **horizontally or vertically** (not diagonally). "
            "Return the number of islands. The grid may be empty.",
  constraints=["0 <= rows, cols <= 300", "grid[r][c] is 0 or 1"],
  examples=[([[[1, 1, 0, 0], [0, 1, 0, 1], [1, 0, 0, 1]]], 3, "{(0,0),(0,1),(1,1)}, {(1,3),(2,3)}, {(2,0)}"), ([[[0, 0], [0, 0]]], 0, "")],
  hints=["Each island is a connected component of land cells. How can you mark a whole component once you touch it?",
         "When you find an unvisited land cell, flood-fill (DFS/BFS) all land reachable from it, then count one island.",
         "Prefer an explicit stack/queue over recursion so a 300x300 land mass cannot overflow the call stack. Mark visited by setting cells to 0 (or a visited set)."],
  explanation="Every cell is visited a constant number of times: O(R*C) time and O(R*C) worst-case space for the frontier. Union-Find gives an equivalent solution.",
  time="O(R*C)", space="O(R*C)",
  ref="""
def island_count(grid):
    if not grid:
        return 0
    R, C = len(grid), len(grid[0])
    seen = [[False] * C for _ in range(R)]
    count = 0
    for r in range(R):
        for c in range(C):
            if grid[r][c] == 1 and not seen[r][c]:
                count += 1
                seen[r][c] = True
                st = [(r, c)]
                while st:
                    y, x = st.pop()
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= ny < R and 0 <= nx < C and grid[ny][nx] == 1 and not seen[ny][nx]:
                            seen[ny][nx] = True
                            st.append((ny, nx))
    return count
""",
  brute="""
def island_count(grid):
    if not grid:
        return 0
    R, C = len(grid), len(grid[0])
    parent = {}
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for r in range(R):
        for c in range(C):
            if grid[r][c]:
                parent[(r, c)] = (r, c)
    for (r, c) in list(parent):
        for nb in ((r + 1, c), (r, c + 1)):
            if nb in parent:
                parent[find((r, c))] = find(nb)
    return len({find(k) for k in parent})
""",
  public=[([[[1, 1, 0, 0], [0, 1, 0, 1], [1, 0, 0, 1]]], 3), ([[[0, 0], [0, 0]]], 0), ([[[1]]], 1)],
  edge=[("empty grid", [[]]), ("diagonal does not connect", [[[1, 0], [0, 1]]]), ("all land", [[[1, 1], [1, 1]]]), ("single row", [[[1, 0, 1, 1, 0, 1]]]), ("spiral", [[[1, 1, 1], [0, 0, 1], [1, 1, 1]]])],
  gen=lambda r: [_grid(r, r.randint(1, 7), r.randint(1, 7), 0.45)[:]], big=lambda r: [_grid(r, 300, 300, 0.45)]),

 dict(
  id="shortest-corridor", title="Shortest Corridor", difficulty=2, tags=["graphs", "grids", "bfs"], skills=["ds-graphs", "ds-stacks-queues"],
  fn="shortest_corridor", params=[("maze", "int[][]")], ret="int",
  statement="A robot starts at the top-left cell of a maze and must reach the bottom-right cell. `0` is open floor and `1` is a wall. "
            "It moves one step at a time **up, down, left or right** onto open cells. Return the **minimum number of steps**, or `-1` if the goal cannot be reached "
            "(also `-1` if the start or goal is a wall). An empty maze returns `-1`; a 1x1 open maze returns `0`.",
  constraints=["0 <= rows, cols <= 300", "maze[r][c] is 0 or 1"],
  examples=[([[[0, 0, 0], [1, 1, 0], [0, 0, 0]]], 4, "Right, right, down, down."), ([[[0, 1], [1, 0]]], -1, "Walls block both routes.")],
  hints=["All moves cost the same. Which graph algorithm finds the fewest steps in an unweighted graph?",
         "Breadth-first search explores cells in increasing distance order; the first time you reach the goal is optimal.",
         "Use a queue holding `(row, col, dist)` (or keep a distance grid). Mark cells visited when you *enqueue* them to avoid duplicates."],
  explanation="BFS visits each cell once: O(R*C). Marking at enqueue time keeps the queue size bounded. DFS would not give the shortest path.",
  time="O(R*C)", space="O(R*C)",
  ref="""
def shortest_corridor(maze):
    if not maze or not maze[0]:
        return -1
    R, C = len(maze), len(maze[0])
    if maze[0][0] == 1 or maze[R - 1][C - 1] == 1:
        return -1
    dist = [[-1] * C for _ in range(R)]
    dist[0][0] = 0
    q = [(0, 0)]
    for y, x in q:
        if (y, x) == (R - 1, C - 1):
            return dist[y][x]
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < R and 0 <= nx < C and maze[ny][nx] == 0 and dist[ny][nx] < 0:
                dist[ny][nx] = dist[y][x] + 1
                q.append((ny, nx))
    return -1
""",
  brute="""
def shortest_corridor(maze):
    if not maze or not maze[0]:
        return -1
    R, C = len(maze), len(maze[0])
    if maze[0][0] == 1 or maze[R - 1][C - 1] == 1:
        return -1
    INF = 10**9
    d = [[INF] * C for _ in range(R)]
    d[0][0] = 0
    for _ in range(R * C):
        changed = False
        for y in range(R):
            for x in range(C):
                if maze[y][x] == 0:
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= ny < R and 0 <= nx < C and maze[ny][nx] == 0 and d[ny][nx] + 1 < d[y][x]:
                            d[y][x] = d[ny][nx] + 1
                            changed = True
        if not changed:
            break
    return -1 if d[R - 1][C - 1] >= INF else d[R - 1][C - 1]
""",
  public=[([[[0, 0, 0], [1, 1, 0], [0, 0, 0]]], 4), ([[[0, 1], [1, 0]]], -1), ([[[0]]], 0)],
  edge=[("empty", [[]]), ("start is wall", [[[1, 0], [0, 0]]]), ("goal is wall", [[[0, 0], [0, 1]]]), ("detour needed", [[[0, 0, 0, 0], [1, 1, 1, 0], [0, 0, 0, 0], [0, 1, 1, 1], [0, 0, 0, 0]]]), ("open room", [[[0] * 6] * 6])],
  gen=lambda r: _maze(r, r.randint(1, 7), r.randint(1, 7), 0.3), big=lambda r: _maze(r, 300, 300, 0.2)),

 dict(
  id="build-order", title="Build Order", difficulty=2, tags=["graphs", "topological-sort", "heaps"], skills=["ds-graphs", "algo-greedy"],
  fn="build_order", params=[("n", "int"), ("deps", "int[][]")], ret="int[]",
  statement="A build system compiles `n` modules numbered `0..n-1`. Each dependency `[a, b]` means module `a` **must be built before** module `b`. "
            "Return a valid build order that uses every module exactly once. When several orders are valid, return the **lexicographically smallest** one "
            "(compare as sequences of numbers). If the dependencies contain a cycle, return an empty list.",
  constraints=["0 <= n <= 5000", "0 <= len(deps) <= 20000", "0 <= a, b < n, a != b (duplicate pairs may occur)"],
  examples=[([4, [[2, 1], [3, 1], [1, 0]]], [2, 3, 1, 0], "2 and 3 are free; 2 first, then 3, then 1, then 0"), ([2, [[0, 1], [1, 0]]], [], "Cycle.")],
  hints=["A module can be built when everything it depends on is already built. How can you track that count per module?",
         "Kahn's algorithm: keep an in-degree per module; modules with in-degree 0 are ready.",
         "Keep the ready modules in a min-heap so the smallest id is always chosen next. After building `u`, decrement the in-degree of its dependents and push newly ready ones. If fewer than n modules were built there is a cycle."],
  explanation="Kahn's topological sort with a min-heap yields the lexicographically smallest valid order in O((n+m) log n). Taking the smallest ready node is optimal because any smaller ready node chosen later would only make an earlier position larger.",
  time="O((n+m) log n)", space="O(n+m)",
  ref="""
def build_order(n, deps):
    import heapq
    adj = [[] for _ in range(n)]
    indeg = [0] * n
    for a, b in deps:
        adj[a].append(b)
        indeg[b] += 1
    heap = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    out = []
    while heap:
        u = heapq.heappop(heap)
        out.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)
    return out if len(out) == n else []
""",
  brute="""
def build_order(n, deps):
    from itertools import permutations
    for p in permutations(range(n)):
        pos = {v: i for i, v in enumerate(p)}
        if all(pos[a] < pos[b] for a, b in deps):
            return list(p)
    return []
""",
  public=[([4, [[2, 1], [3, 1], [1, 0]]], [2, 3, 1, 0]), ([2, [[0, 1], [1, 0]]], []), ([3, []], [0, 1, 2])],
  edge=[("no modules", [0, []]), ("duplicate dependency pairs", [3, [[0, 1], [0, 1], [1, 2]]]), ("reverse chain", [4, [[3, 2], [2, 1], [1, 0]]]), ("cycle hidden in the tail", [4, [[0, 1], [2, 3], [3, 2]]])],
  gen=lambda r: _dag_or_not(r), big=lambda r: [5000, [[min(a, b), max(a, b)] for a, b in ((r.randint(0, 4999), r.randint(0, 4999)) for _ in range(20000)) if a != b]]),

 dict(
  id="signal-delay", title="Signal Delay", difficulty=3, tags=["graphs", "shortest-path", "dijkstra", "heaps"], skills=["ds-graphs", "algo-greedy"],
  fn="signal_delay", params=[("n", "int"), ("links", "int[][]"), ("source", "int")], ret="int",
  statement="A sensor network has `n` stations numbered `1..n`. Each link `[u, v, w]` is **one-way**: a signal sent from `u` reaches `v` after `w` milliseconds. "
            "A signal is sent from station `source`. Return the time it takes until **every** station has received it, i.e. the largest shortest-path delay, or `-1` if some station can never be reached.",
  constraints=["1 <= n <= 20000", "0 <= len(links) <= 80000", "1 <= w <= 100"],
  examples=[([4, [[2, 1, 1], [2, 3, 1], [3, 4, 1]], 2], 2, "Station 4 hears it at t=2."), ([2, [[1, 2, 5]], 2], -1, "Station 1 is unreachable from 2.")],
  hints=["You need the shortest delay from the source to each station. Why is plain BFS not enough here?",
         "Edge weights differ, but they are non-negative: Dijkstra's algorithm applies.",
         "Use a min-heap of `(distance, node)`. Skip stale heap entries when `d > best[node]`. After the run, if any node is still infinite return -1, otherwise the maximum distance."],
  explanation="Dijkstra with a binary heap runs in O((n+m) log n). The answer is the maximum finite shortest distance because the whole network is informed when the slowest station is. Negative weights would break it (not allowed here).",
  time="O((n+m) log n)", space="O(n+m)",
  ref="""
def signal_delay(n, links, source):
    import heapq
    adj = [[] for _ in range(n + 1)]
    for u, v, w in links:
        adj[u].append((v, w))
    INF = float("inf")
    best = [INF] * (n + 1)
    best[source] = 0
    h = [(0, source)]
    while h:
        d, u = heapq.heappop(h)
        if d > best[u]:
            continue
        for v, w in adj[u]:
            if d + w < best[v]:
                best[v] = d + w
                heapq.heappush(h, (best[v], v))
    m = max(best[1:])
    return -1 if m == INF else m
""",
  brute="""
def signal_delay(n, links, source):
    INF = float("inf")
    d = [INF] * (n + 1)
    d[source] = 0
    for _ in range(n):
        for u, v, w in links:
            if d[u] + w < d[v]:
                d[v] = d[u] + w
    m = max(d[1:])
    return -1 if m == INF else m
""",
  public=[([4, [[2, 1, 1], [2, 3, 1], [3, 4, 1]], 2], 2), ([2, [[1, 2, 5]], 2], -1), ([1, [], 1], 0)],
  edge=[("single station", [1, [], 1]), ("parallel links, cheaper wins", [3, [[1, 2, 9], [1, 2, 2], [2, 3, 3]], 1]), ("cycle with shortcut", [4, [[1, 2, 1], [2, 3, 1], [3, 1, 1], [1, 4, 10], [3, 4, 2]], 1]), ("unreachable tail", [3, [[1, 2, 1]], 1])],
  gen=lambda r: (lambda n: _wgraph(r, n, r.randint(0, 3 * n)))(r.randint(1, 8)), big=lambda r: _big_graph(r)),
]

def _ser_chain(n):
    # right-leaning valid BST of n nodes: 1,2,3 ... encoded in level order [1,null,2,null,3,...]
    out = []
    for i in range(1, n + 1):
        out.append(i)
        if i < n:
            out.append(None)
    return out
