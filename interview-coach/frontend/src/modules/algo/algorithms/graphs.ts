import { Step, snap, Graph, adjacency } from './types'

export interface TraversalState {
  current: number | null; frontier: number[]; visited: boolean[]; order: number[]; dist: (number | null)[]; parent: (number | null)[]
  considering: [number, number] | null; frontierKind: 'queue' | 'stack'; done: boolean
}
export const bfsCode = [
  'queue = [start]; visited[start] = true',
  'while queue:',
  '    u = queue.pop_front()',
  '    for v in neighbours(u):',
  '        if not visited[v]:',
  '            visited[v] = true; dist[v] = dist[u] + 1; queue.push_back(v)',
]
export const dfsCode = [
  'stack = [start]',
  'while stack:',
  '    u = stack.pop()',
  '    if u already visited: continue',
  '    visit u',
  '    push unvisited neighbours (reverse order so the smallest label is explored first)',
]

export function bfsSteps(g: Graph, start: number): Step<TraversalState>[] {
  const adj = adjacency(g), n = g.labels.length, L = g.labels
  const visited = Array(n).fill(false), dist: (number | null)[] = Array(n).fill(null), parent: (number | null)[] = Array(n).fill(null)
  const order: number[] = [], queue: number[] = [start]
  visited[start] = true; dist[start] = 0
  const out: Step<TraversalState>[] = []
  const st = (o: Partial<TraversalState>): TraversalState => ({ current: null, frontier: queue, visited, order, dist, parent, considering: null, frontierKind: 'queue', done: false, ...o })
  out.push({ op: 'init', line: 0, note: `Start BFS at ${L[start]}: put it in the queue and mark it visited (distance 0).`, state: snap(st({})) })
  while (queue.length) {
    const u = queue.shift() as number
    order.push(u)
    out.push({ op: 'dequeue', line: 2, note: `Take ${L[u]} from the front of the queue (distance ${dist[u]}).`, state: snap(st({ current: u })) })
    for (const { to: v } of adj[u]) {
      if (!visited[v]) {
        visited[v] = true; dist[v] = (dist[u] as number) + 1; parent[v] = u; queue.push(v)
        out.push({ op: 'discover', line: 5, note: `${L[v]} is new: mark it visited, distance ${dist[v]}, add it to the back of the queue.`, state: snap(st({ current: u, considering: [u, v] })) })
      } else {
        out.push({ op: 'skip', line: 4, note: `${L[v]} was already visited, so skip it.`, state: snap(st({ current: u, considering: [u, v] })) })
      }
    }
  }
  out.push({ op: 'done', line: 1, note: `Queue empty. Visited ${order.length} of ${n} nodes in order ${order.map((i) => L[i]).join(' -> ')}. Distances are the fewest edges from ${L[start]}.`, state: snap(st({ done: true })) })
  return out
}

export function dfsSteps(g: Graph, start: number): Step<TraversalState>[] {
  const adj = adjacency(g), n = g.labels.length, L = g.labels
  const visited = Array(n).fill(false), dist: (number | null)[] = Array(n).fill(null), parent: (number | null)[] = Array(n).fill(null)
  const order: number[] = []
  const stack: number[] = [start]
  const from: (number | null)[] = Array(n).fill(null)  // who pushed it last
  const out: Step<TraversalState>[] = []
  const st = (o: Partial<TraversalState>): TraversalState => ({ current: null, frontier: stack, visited, order, dist, parent, considering: null, frontierKind: 'stack', done: false, ...o })
  out.push({ op: 'init', line: 0, note: `Start DFS at ${L[start]}: push it on the stack.`, state: snap(st({})) })
  while (stack.length) {
    const u = stack.pop() as number
    if (visited[u]) { out.push({ op: 'skip', line: 3, note: `${L[u]} was already visited when popped, so ignore it.`, state: snap(st({ current: u })) }); continue }
    visited[u] = true; order.push(u); parent[u] = from[u]
    dist[u] = from[u] === null ? 0 : (dist[from[u] as number] as number) + 1
    out.push({ op: 'visit', line: 4, note: `Pop and visit ${L[u]} (it is the most recently discovered, so we go deep first).`, state: snap(st({ current: u })) })
    const nb = adj[u].map((e) => e.to).filter((v) => !visited[v])
    for (const v of nb.slice().reverse()) { stack.push(v); from[v] = u }
    if (nb.length) out.push({ op: 'push', line: 5, note: `Push unvisited neighbours ${nb.map((v) => L[v]).join(', ')}; ${L[nb[0]]} will be explored next.`, state: snap(st({ current: u })) })
    else out.push({ op: 'backtrack', line: 5, note: `${L[u]} has no unvisited neighbours: backtrack to the previous stack entry.`, state: snap(st({ current: u })) })
  }
  out.push({ op: 'done', line: 1, note: `Stack empty. DFS order: ${order.map((i) => L[i]).join(' -> ')}.`, state: snap(st({ done: true })) })
  return out
}

export interface DijkstraState {
  dist: (number | null)[]; settled: boolean[]; pq: [number, number][]; current: number | null
  relax: { from: number; to: number; w: number; improved: boolean } | null; parent: (number | null)[]; done: boolean
}
export const dijkstraCode = [
  'dist[start] = 0; pq = [(0, start)]',
  'while pq:',
  '    (d, u) = pq.pop_min()',
  '    if u already settled: continue',
  '    settle u',
  '    for each edge (u, v, w):',
  '        if d + w < dist[v]: dist[v] = d + w; pq.push((dist[v], v))',
]
export function dijkstraSteps(g: Graph, start: number): Step<DijkstraState>[] {
  const adj = adjacency(g), n = g.labels.length, L = g.labels
  const dist: (number | null)[] = Array(n).fill(null), settled = Array(n).fill(false), parent: (number | null)[] = Array(n).fill(null)
  const pq: [number, number][] = [[0, start]]
  dist[start] = 0
  const out: Step<DijkstraState>[] = []
  const st = (o: Partial<DijkstraState>): DijkstraState => ({ dist, settled, pq: pq.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), current: null, relax: null, parent, done: false, ...o })
  out.push({ op: 'init', line: 0, note: `Distance to ${L[start]} is 0; everything else is unknown (infinity). Priority queue holds (0, ${L[start]}).`, state: snap(st({})) })
  while (pq.length) {
    pq.sort((a, b) => a[0] - b[0] || a[1] - b[1])
    const [d, u] = pq.shift() as [number, number]
    if (settled[u]) { out.push({ op: 'stale', line: 3, note: `(${d}, ${L[u]}) is a stale queue entry (${L[u]} is already settled), skip.`, state: snap(st({ current: u })) }); continue }
    settled[u] = true
    out.push({ op: 'settle', line: 4, note: `Pop the smallest entry: ${L[u]} at distance ${d}. No cheaper path can exist (all weights are non-negative), so ${L[u]} is settled.`, state: snap(st({ current: u })) })
    for (const { to: v, w } of adj[u]) {
      if (settled[v]) { out.push({ op: 'relax-skip', line: 5, note: `Edge ${L[u]}-${L[v]} (${w}): ${L[v]} is already settled.`, state: snap(st({ current: u, relax: { from: u, to: v, w, improved: false } })) }); continue }
      const nd = d + w
      if (dist[v] === null || nd < (dist[v] as number)) {
        const old = dist[v]
        dist[v] = nd; parent[v] = u; pq.push([nd, v])
        out.push({ op: 'relax', line: 6, note: `Edge ${L[u]}-${L[v]} (${w}): ${d} + ${w} = ${nd} < ${old === null ? 'infinity' : old}. Update dist[${L[v]}] = ${nd}.`, state: snap(st({ current: u, relax: { from: u, to: v, w, improved: true } })) })
      } else {
        out.push({ op: 'relax-no', line: 6, note: `Edge ${L[u]}-${L[v]} (${w}): ${nd} is not better than the current ${dist[v]}. Keep it.`, state: snap(st({ current: u, relax: { from: u, to: v, w, improved: false } })) })
      }
    }
  }
  out.push({ op: 'done', line: 1, note: `Done. Shortest distances from ${L[start]}: ${L.map((l, i) => `${l}=${dist[i] === null ? 'unreachable' : dist[i]}`).join(', ')}.`, state: snap(st({ done: true })) })
  return out
}
