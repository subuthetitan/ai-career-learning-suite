import { Step, parseGraph, Graph, binarySearchSteps, binarySearchCode, bubbleSortSteps, bubbleSortCode, mergeSortSteps, mergeSortCode,
  slidingWindowSteps, slidingWindowCode, twoPointersSteps, twoPointersCode, stackSteps, stackCode, parseStackOps,
  bfsSteps, bfsCode, dfsSteps, dfsCode, dijkstraSteps, dijkstraCode } from './algorithms'

export type FieldKind = 'numbers' | 'int' | 'text' | 'node'
export interface Field { key: string; label: string; kind: FieldKind; hint?: string }
export interface AlgoDef {
  id: string; name: string; blurb: string; kind: 'array' | 'sort' | 'merge' | 'window' | 'twoptr' | 'stack' | 'graph' | 'dijkstra'
  fields: Field[]; defaults: Record<string, string>; code: string[]; complexity: { time: string; space: string }
  build: (v: Record<string, string>) => { steps: Step<any>[]; graph?: Graph }
}

export function parseNumbers(s: string, max = 24): number[] {
  const parts = s.split(/[\s,;]+/).filter(Boolean)
  if (parts.length > max) throw new Error(`Use at most ${max} numbers`)
  const nums = parts.map((p) => { const n = Number(p); if (!Number.isInteger(n) || Math.abs(n) > 999) throw new Error(`"${p}" is not an integer between -999 and 999`); return n })
  return nums
}
function oneInt(s: string, name: string): number { const n = Number(s); if (s.trim() === '' || !Number.isInteger(n)) throw new Error(`${name} must be an integer`); return n }
function node(g: Graph, s: string): number { const i = g.labels.indexOf(s.trim()); if (i < 0) throw new Error(`Start node "${s}" is not in the graph (nodes: ${g.labels.join(', ')})`); return i }

const GRAPH_UNW = 'A-B, A-C, B-D, C-D, C-E, D-F, E-F'
const GRAPH_W = 'A-B:4, A-C:2, B-C:1, B-D:5, C-D:8, C-E:10, D-E:2, D-F:6, E-F:3'

export const ALGOS: AlgoDef[] = [
  { id: 'binary-search', name: 'Binary Search', kind: 'array', blurb: 'Halve a sorted range each step. Needs sorted input (your numbers are sorted for you).',
    fields: [{ key: 'arr', label: 'Numbers', kind: 'numbers' }, { key: 'target', label: 'Target', kind: 'int' }],
    defaults: { arr: '2, 5, 8, 12, 16, 23, 38, 56, 72, 91', target: '23' }, code: binarySearchCode, complexity: { time: 'O(log n)', space: 'O(1)' },
    build: (v) => ({ steps: binarySearchSteps(parseNumbers(v.arr).sort((a, b) => a - b), oneInt(v.target, 'Target')) }) },
  { id: 'bubble-sort', name: 'Bubble Sort', kind: 'sort', blurb: 'Repeatedly swap adjacent out-of-order pairs. Simple but O(n^2).',
    fields: [{ key: 'arr', label: 'Numbers', kind: 'numbers' }], defaults: { arr: '38, 27, 43, 3, 9, 82, 10' }, code: bubbleSortCode, complexity: { time: 'O(n^2), O(n) if already sorted', space: 'O(1)' },
    build: (v) => ({ steps: bubbleSortSteps(parseNumbers(v.arr, 16)) }) },
  { id: 'merge-sort', name: 'Merge Sort', kind: 'merge', blurb: 'Divide and conquer: split, sort halves, merge. Stable, always O(n log n).',
    fields: [{ key: 'arr', label: 'Numbers', kind: 'numbers' }], defaults: { arr: '38, 27, 43, 3, 9, 82, 10, 5' }, code: mergeSortCode, complexity: { time: 'O(n log n)', space: 'O(n)' },
    build: (v) => ({ steps: mergeSortSteps(parseNumbers(v.arr, 16)) }) },
  { id: 'sliding-window', name: 'Sliding Window', kind: 'window', blurb: 'Maximum sum of k consecutive values by adding one and removing one per step.',
    fields: [{ key: 'arr', label: 'Numbers', kind: 'numbers' }, { key: 'k', label: 'Window size k', kind: 'int' }],
    defaults: { arr: '4, 2, 10, 3, 1, 8, 7, 2', k: '3' }, code: slidingWindowCode, complexity: { time: 'O(n)', space: 'O(1)' },
    build: (v) => ({ steps: slidingWindowSteps(parseNumbers(v.arr), oneInt(v.k, 'k')) }) },
  { id: 'two-pointers', name: 'Two Pointers', kind: 'twoptr', blurb: 'Find a pair with a given sum in a sorted array by closing in from both ends.',
    fields: [{ key: 'arr', label: 'Numbers', kind: 'numbers' }, { key: 'target', label: 'Target sum', kind: 'int' }],
    defaults: { arr: '1, 3, 4, 6, 8, 11, 15', target: '14' }, code: twoPointersCode, complexity: { time: 'O(n)', space: 'O(1)' },
    build: (v) => ({ steps: twoPointersSteps(parseNumbers(v.arr).sort((a, b) => a - b), oneInt(v.target, 'Target')) }) },
  { id: 'stack', name: 'Stack Operations', kind: 'stack', blurb: 'Last in, first out. Includes underflow handling.',
    fields: [{ key: 'ops', label: 'Operations', kind: 'text', hint: 'push 4, push 7, pop, peek' }], defaults: { ops: 'push 4, push 7, push 2, pop, peek, push 9, pop, pop, pop, pop' },
    code: stackCode, complexity: { time: 'O(1) per operation', space: 'O(n)' }, build: (v) => ({ steps: stackSteps(parseStackOps(v.ops)) }) },
  { id: 'bfs', name: 'Breadth-First Search', kind: 'graph', blurb: 'Explore level by level with a queue. Gives fewest-edge distances.',
    fields: [{ key: 'graph', label: 'Edges (undirected)', kind: 'text', hint: 'A-B, A-C, B-D' }, { key: 'start', label: 'Start node', kind: 'node' }],
    defaults: { graph: GRAPH_UNW, start: 'A' }, code: bfsCode, complexity: { time: 'O(V + E)', space: 'O(V)' },
    build: (v) => { const g = parseGraph(v.graph); return { steps: bfsSteps(g, node(g, v.start)), graph: g } } },
  { id: 'dfs', name: 'Depth-First Search', kind: 'graph', blurb: 'Go as deep as possible before backtracking, using an explicit stack.',
    fields: [{ key: 'graph', label: 'Edges (undirected)', kind: 'text' }, { key: 'start', label: 'Start node', kind: 'node' }],
    defaults: { graph: GRAPH_UNW, start: 'A' }, code: dfsCode, complexity: { time: 'O(V + E)', space: 'O(V)' },
    build: (v) => { const g = parseGraph(v.graph); return { steps: dfsSteps(g, node(g, v.start)), graph: g } } },
  { id: 'dijkstra', name: "Dijkstra's Shortest Path", kind: 'dijkstra', blurb: 'Shortest paths with non-negative weights using a priority queue.',
    fields: [{ key: 'graph', label: 'Weighted edges (undirected)', kind: 'text', hint: 'A-B:4, A-C:2' }, { key: 'start', label: 'Start node', kind: 'node' }],
    defaults: { graph: GRAPH_W, start: 'A' }, code: dijkstraCode, complexity: { time: 'O((V + E) log V)', space: 'O(V)' },
    build: (v) => { const g = parseGraph(v.graph); return { steps: dijkstraSteps(g, node(g, v.start)), graph: g } } },
]
