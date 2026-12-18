/** Every algorithm is a PURE function input -> Step[]. Each step carries a full immutable snapshot of the algorithm's real state,
 *  so the visualiser only renders; it never recomputes or fakes anything. Unit-tested in algorithms.test.ts. */
export interface Step<S> {
  op: string          // machine-readable operation (compare, swap, probe, visit, relax ...)
  note: string        // human explanation of THIS step
  line: number        // index into the algorithm's pseudocode (highlighted)
  state: S            // snapshot after the operation
}
export const snap = <T,>(x: T): T => structuredClone(x)

export interface Graph {
  labels: string[]
  edges: [number, number, number][]   // u, v, weight (weight 1 for unweighted)
  directed: boolean
}

/** "A-B, A-C:4, B-D" -> Graph. Labels are single tokens; weights default to 1. */
export function parseGraph(text: string, directed = false): Graph {
  const labels: string[] = []
  const idx = (l: string) => { let i = labels.indexOf(l); if (i < 0) { labels.push(l); i = labels.length - 1 } return i }
  const edges: [number, number, number][] = []
  for (const raw of text.split(/[,;\n]+/)) {
    const t = raw.trim()
    if (!t) continue
    const m = /^([\w]+)\s*(?:-|>|->)\s*([\w]+)\s*(?::\s*(\d+))?$/.exec(t)
    if (!m) throw new Error(`Cannot read edge "${t}". Use the form A-B or A-B:5`)
    const w = m[3] ? parseInt(m[3], 10) : 1
    if (w < 0) throw new Error('Negative weights are not allowed')
    edges.push([idx(m[1]), idx(m[2]), w])
  }
  if (labels.length === 0) throw new Error('Add at least one edge, e.g. A-B, B-C')
  if (labels.length > 12) throw new Error('At most 12 nodes are supported')
  return { labels, edges, directed }
}

export function adjacency(g: Graph): { to: number; w: number }[][] {
  const adj: { to: number; w: number }[][] = g.labels.map(() => [])
  for (const [u, v, w] of g.edges) { adj[u].push({ to: v, w }); if (!g.directed) adj[v].push({ to: u, w }) }
  // deterministic order: by label index
  adj.forEach((a) => a.sort((x, y) => x.to - y.to))
  return adj
}
