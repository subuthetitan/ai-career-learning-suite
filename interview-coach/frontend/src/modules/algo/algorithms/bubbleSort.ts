import { Step, snap } from './types'
export interface BubbleState { arr: number[]; i: number; j: number; compare: [number, number] | null; swapped: boolean; sortedFrom: number; comparisons: number; swaps: number; done: boolean }
export const bubbleSortCode = [
  'for pass in 0 .. n-2:',
  '    swapped = false',
  '    for j in 0 .. n-2-pass:',
  '        if a[j] > a[j+1]:',
  '            swap(a[j], a[j+1]); swapped = true',
  '    if not swapped: break   # already sorted',
]
export function bubbleSortSteps(input: number[]): Step<BubbleState>[] {
  const a = input.slice()
  const n = a.length
  const out: Step<BubbleState>[] = []
  let comparisons = 0, swaps = 0
  const st = (o: Partial<BubbleState>): BubbleState => ({ arr: a, i: 0, j: -1, compare: null, swapped: false, sortedFrom: n, comparisons, swaps, done: false, ...o })
  out.push({ op: 'init', line: 0, note: `Bubble sort ${n} values. Each pass pushes the largest remaining value to the end.`, state: snap(st({})) })
  for (let pass = 0; pass < n - 1; pass++) {
    let swapped = false
    for (let j = 0; j < n - 1 - pass; j++) {
      comparisons++
      out.push({ op: 'compare', line: 3, note: `Compare a[${j}] = ${a[j]} with a[${j + 1}] = ${a[j + 1]}.`, state: snap(st({ i: pass, j, compare: [j, j + 1], sortedFrom: n - pass })) })
      if (a[j] > a[j + 1]) {
        ;[a[j], a[j + 1]] = [a[j + 1], a[j]]
        swaps++; swapped = true
        out.push({ op: 'swap', line: 4, note: `${a[j + 1]} > ${a[j]}: out of order, so swap them.`, state: snap(st({ i: pass, j, compare: [j, j + 1], swapped: true, sortedFrom: n - pass })) })
      }
    }
    out.push({ op: 'pass-end', line: 5, note: `Pass ${pass + 1} done: a[${n - 1 - pass}] = ${a[n - 1 - pass]} is in its final place.${swapped ? '' : ' No swaps happened, so the array is already sorted.'}`, state: snap(st({ i: pass, sortedFrom: n - 1 - pass, swapped })) })
    if (!swapped) break
  }
  out.push({ op: 'done', line: 5, note: `Sorted with ${comparisons} comparisons and ${swaps} swaps.`, state: snap(st({ sortedFrom: 0, done: true })) })
  return out
}
