import { Step, snap } from './types'
export interface MergeState {
  arr: number[]; lo: number; mid: number; hi: number   // active segment [lo, hi], split after mid ( -1 when not splitting)
  left: number[]; right: number[]; li: number; ri: number; write: number | null  // the two sorted halves being merged and their cursors
  depth: number; sortedRanges: [number, number][]; comparisons: number; writes: number; done: boolean
}
export const mergeSortCode = [
  'sort(lo, hi):',
  '    if hi - lo < 1: return',
  '    mid = (lo + hi) // 2',
  '    sort(lo, mid); sort(mid+1, hi)',
  '    merge: while both halves have items:',
  '        take the smaller front item (left wins ties = stable)',
  '    copy the leftover half',
]
export function mergeSortSteps(input: number[]): Step<MergeState>[] {
  const a = input.slice()
  const out: Step<MergeState>[] = []
  let comparisons = 0, writes = 0
  const sortedRanges: [number, number][] = []
  const base = (o: Partial<MergeState>): MergeState => ({ arr: a, lo: 0, mid: -1, hi: a.length - 1, left: [], right: [], li: 0, ri: 0, write: null, depth: 0, sortedRanges, comparisons, writes, done: false, ...o })
  out.push({ op: 'init', line: 0, note: `Merge sort ${a.length} values: split in halves until single items, then merge sorted halves back.`, state: snap(base({})) })
  const rec = (lo: number, hi: number, depth: number) => {
    if (hi - lo < 1) return
    const mid = Math.floor((lo + hi) / 2)
    out.push({ op: 'split', line: 2, note: `Split [${lo}..${hi}] into [${lo}..${mid}] and [${mid + 1}..${hi}].`, state: snap(base({ lo, mid, hi, depth })) })
    rec(lo, mid, depth + 1)
    rec(mid + 1, hi, depth + 1)
    const left = a.slice(lo, mid + 1), right = a.slice(mid + 1, hi + 1)
    let li = 0, ri = 0, k = lo
    out.push({ op: 'merge-start', line: 4, note: `Merge sorted halves [${left.join(', ')}] and [${right.join(', ')}].`, state: snap(base({ lo, mid, hi, left, right, li, ri, depth })) })
    while (li < left.length && ri < right.length) {
      comparisons++
      const takeLeft = left[li] <= right[ri]
      const v = takeLeft ? left[li] : right[ri]
      a[k] = v; writes++
      out.push({ op: 'take', line: 5, note: `Compare ${left[li]} (left) with ${right[ri]} (right): take ${v} from the ${takeLeft ? 'left' : 'right'}${takeLeft && left[li] === right[ri] ? ' (tie goes left, which keeps the sort stable)' : ''}. Write it at position ${k}.`, state: snap(base({ lo, mid, hi, left, right, li: takeLeft ? li + 1 : li, ri: takeLeft ? ri : ri + 1, write: k, depth })) })
      if (takeLeft) li++; else ri++
      k++
    }
    while (li < left.length) { a[k] = left[li]; writes++; out.push({ op: 'copy', line: 6, note: `Right half is empty: copy leftover ${left[li]} to position ${k}.`, state: snap(base({ lo, mid, hi, left, right, li: li + 1, ri, write: k, depth })) }); li++; k++ }
    while (ri < right.length) { a[k] = right[ri]; writes++; out.push({ op: 'copy', line: 6, note: `Left half is empty: copy leftover ${right[ri]} to position ${k}.`, state: snap(base({ lo, mid, hi, left, right, li, ri: ri + 1, write: k, depth })) }); ri++; k++ }
    sortedRanges.push([lo, hi])
    out.push({ op: 'merged', line: 4, note: `[${lo}..${hi}] is now sorted: ${a.slice(lo, hi + 1).join(', ')}.`, state: snap(base({ lo, hi, mid: -1, depth })) })
  }
  rec(0, a.length - 1, 0)
  out.push({ op: 'done', line: 0, note: `Sorted using ${comparisons} comparisons and ${writes} writes (always O(n log n)).`, state: snap(base({ mid: -1, done: true })) })
  return out
}
