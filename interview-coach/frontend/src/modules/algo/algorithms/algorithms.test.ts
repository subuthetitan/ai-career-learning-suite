import { describe, it, expect } from 'vitest'
import { binarySearchSteps, bubbleSortSteps, mergeSortSteps, slidingWindowSteps, twoPointersSteps, stackSteps, parseStackOps, bfsSteps, dfsSteps, dijkstraSteps, parseGraph, Graph } from './index'

// deterministic PRNG so failures reproduce
function rng(seed: number) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 2 ** 32 } }
const ri = (r: () => number, lo: number, hi: number) => lo + Math.floor(r() * (hi - lo + 1))
const randArr = (r: () => number, n: number, lo = -20, hi = 40) => Array.from({ length: n }, () => ri(r, lo, hi))
const last = <T,>(a: T[]) => a[a.length - 1]

function randGraph(r: () => number, directed: boolean): Graph {
  const n = ri(r, 2, 8)
  const labels = Array.from({ length: n }, (_, i) => String.fromCharCode(65 + i))
  const edges: [number, number, number][] = []
  for (let i = 0; i < n + ri(r, 0, 8); i++) { const u = ri(r, 0, n - 1), v = ri(r, 0, n - 1); if (u !== v) edges.push([u, v, ri(r, 1, 9)]) }
  return { labels, edges, directed }
}
function bellmanFord(g: Graph, s: number): (number | null)[] {
  const n = g.labels.length, d = Array(n).fill(Infinity); d[s] = 0
  const es = g.edges.flatMap(([u, v, w]) => (g.directed ? [[u, v, w]] : [[u, v, w], [v, u, w]]))
  for (let i = 0; i < n; i++) for (const [u, v, w] of es) if (d[u] + w < d[v]) d[v] = d[u] + w
  return d.map((x) => (x === Infinity ? null : x))
}
function bfsDist(g: Graph, s: number) { // unweighted brute: relax with weight 1
  const ug = { ...g, edges: g.edges.map(([u, v]) => [u, v, 1] as [number, number, number]) }
  return bellmanFord(ug, s)
}

describe('binary search', () => {
  it('matches indexOf-existence on random sorted arrays, within log2 probes', () => {
    const r = rng(1)
    for (let t = 0; t < 300; t++) {
      const a = randArr(r, ri(r, 0, 25)).sort((x, y) => x - y)
      const target = r() < 0.5 && a.length ? a[ri(r, 0, a.length - 1)] : ri(r, -25, 45)
      const steps = binarySearchSteps(a, target); const f = last(steps).state
      expect(f.status === 'found').toBe(a.includes(target))
      if (f.status === 'found') expect(a[f.index]).toBe(target)
      expect(f.probes).toBeLessThanOrEqual(Math.floor(Math.log2(a.length + 1)) + 1)
      for (const s of steps) expect(s.state.lo >= 0 && s.state.hi < a.length || a.length === 0 || s.state.lo > s.state.hi).toBeTruthy()
    }
  })
  it('rejects unsorted input and snapshots are independent', () => {
    expect(() => binarySearchSteps([3, 1, 2], 1)).toThrow()
    const st = binarySearchSteps([1, 2, 3, 4], 4); st[0].state.arr[0] = 99
    expect(st[1].state.arr[0]).toBe(1)
  })
})

describe('bubble sort', () => {
  it('sorts, swaps == inversions, every swap is adjacent', () => {
    const r = rng(2)
    for (let t = 0; t < 200; t++) {
      const a = randArr(r, ri(r, 0, 14))
      const steps = bubbleSortSteps(a); const f = last(steps).state
      expect(f.arr).toEqual(a.slice().sort((x, y) => x - y))
      let inv = 0; for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) if (a[i] > a[j]) inv++
      expect(f.swaps).toBe(inv)
      for (let i = 1; i < steps.length; i++) if (steps[i].op === 'swap') {
        const [x, y] = steps[i].state.compare as [number, number]
        expect(y).toBe(x + 1)
        expect(steps[i].state.arr[x]).toBe(steps[i - 1].state.arr[y]); expect(steps[i].state.arr[y]).toBe(steps[i - 1].state.arr[x])
      }
    }
  })
  it('exits early on sorted input after one pass', () => {
    const steps = bubbleSortSteps([1, 2, 3, 4, 5]); expect(last(steps).state.comparisons).toBe(4)
  })
})

describe('merge sort', () => {
  it('sorts random arrays and uses at most n*ceil(log2 n) comparisons', () => {
    const r = rng(3)
    for (let t = 0; t < 200; t++) {
      const a = randArr(r, ri(r, 0, 20)); const f = last(mergeSortSteps(a)).state
      expect(f.arr).toEqual(a.slice().sort((x, y) => x - y))
      if (a.length > 1) expect(f.comparisons).toBeLessThanOrEqual(a.length * Math.ceil(Math.log2(a.length)))
    }
  })
  it('merged ranges are really sorted at the moment they are announced', () => {
    const steps = mergeSortSteps([5, 2, 9, 1, 7, 3])
    for (const s of steps) if (s.op === 'merged') { const seg = s.state.arr.slice(s.state.lo, s.state.hi + 1); expect(seg).toEqual(seg.slice().sort((x, y) => x - y)) }
  })
})

describe('sliding window', () => {
  it('best equals brute-force max window sum', () => {
    const r = rng(4)
    for (let t = 0; t < 200; t++) {
      const a = randArr(r, ri(r, 1, 18), -9, 9), k = ri(r, 1, a.length)
      let best = -Infinity; for (let i = 0; i + k <= a.length; i++) best = Math.max(best, a.slice(i, i + k).reduce((x, y) => x + y, 0))
      const f = last(slidingWindowSteps(a, k)).state
      expect(f.best).toBe(best)
      expect(a.slice(f.bestStart, f.bestStart + k).reduce((x, y) => x + y, 0)).toBe(best)
    }
  })
  it('validates k', () => { expect(() => slidingWindowSteps([1, 2], 3)).toThrow(); expect(() => slidingWindowSteps([1, 2], 0)).toThrow() })
})

describe('two pointers', () => {
  it('finds a pair iff one exists', () => {
    const r = rng(5)
    for (let t = 0; t < 300; t++) {
      const a = randArr(r, ri(r, 0, 14)).sort((x, y) => x - y), target = ri(r, -30, 70)
      let exists = false; for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) if (a[i] + a[j] === target) exists = true
      const f = last(twoPointersSteps(a, target)).state
      expect(f.status === 'found').toBe(exists)
      if (f.status === 'found') expect(a[f.left] + a[f.right]).toBe(target)
    }
  })
})

describe('stack', () => {
  it('matches a reference simulation and reports underflow without throwing', () => {
    const r = rng(6)
    for (let t = 0; t < 200; t++) {
      const ops = Array.from({ length: ri(r, 1, 15) }, () => { const x = r(); return x < 0.5 ? `push ${ri(r, -5, 9)}` : x < 0.85 ? 'pop' : 'peek' })
      const ref: number[] = []
      for (const o of ops) { if (o.startsWith('push')) ref.push(parseInt(o.split(' ')[1])); else if (o === 'pop') ref.pop() }
      const steps = stackSteps(parseStackOps(ops.join(', ')))
      expect(last(steps).state.stack).toEqual(ref)
      steps.forEach((s, i) => { if (s.op === 'underflow') expect(steps[i - 1].state.stack.length).toBe(0) })
    }
  })
  it('rejects bad ops', () => { expect(() => parseStackOps('push x')).toThrow(); expect(() => parseStackOps('')).toThrow() })
})

describe('graph traversals', () => {
  it('BFS distances equal brute-force shortest hops; order is non-decreasing in distance', () => {
    const r = rng(7)
    for (let t = 0; t < 200; t++) {
      const g = randGraph(r, r() < 0.4), s = ri(r, 0, g.labels.length - 1)
      const f = last(bfsSteps(g, s)).state
      expect(f.dist).toEqual(bfsDist(g, s))
      const ds = f.order.map((i) => f.dist[i] as number)
      expect(ds).toEqual(ds.slice().sort((a, b) => a - b))
    }
  })
  it('DFS visits exactly the reachable set, each node once, via real edges', () => {
    const r = rng(8)
    for (let t = 0; t < 200; t++) {
      const g = randGraph(r, r() < 0.4), s = ri(r, 0, g.labels.length - 1)
      const f = last(dfsSteps(g, s)).state
      const reach = bellmanFord(g, s).map((d) => d !== null)
      expect(f.visited).toEqual(reach)
      expect(new Set(f.order).size).toBe(f.order.length)
      f.order.forEach((v) => { const p = f.parent[v]; if (p !== null) expect(g.edges.some(([a, b]) => (a === p && b === v) || (!g.directed && a === v && b === p))).toBe(true) })
    }
  })
  it('Dijkstra equals Bellman-Ford on random weighted graphs', () => {
    const r = rng(9)
    for (let t = 0; t < 300; t++) {
      const g = randGraph(r, r() < 0.5), s = ri(r, 0, g.labels.length - 1)
      expect(last(dijkstraSteps(g, s)).state.dist).toEqual(bellmanFord(g, s))
    }
  })
  it('Dijkstra settles nodes in non-decreasing distance order', () => {
    const g = parseGraph('A-B:4, A-C:1, C-B:2, B-D:5, C-D:8')
    const steps = dijkstraSteps(g, 0)
    const settledD = steps.filter((s) => s.op === 'settle').map((s) => s.state.dist[s.state.current as number] as number)
    expect(settledD).toEqual(settledD.slice().sort((a, b) => a - b))
    expect(last(steps).state.dist).toEqual([0, 3, 1, 8])
  })
  it('parseGraph validates', () => {
    expect(() => parseGraph('A B')).toThrow(); expect(() => parseGraph('')).toThrow()
    expect(parseGraph('A-B:3, B-C').edges).toEqual([[0, 1, 3], [1, 2, 1]])
  })
})
