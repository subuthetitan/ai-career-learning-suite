import { Step, snap } from './types'
export interface WindowState { arr: number[]; k: number; left: number; right: number; sum: number; best: number | null; bestStart: number; phase: 'build' | 'slide' | 'done' }
export const slidingWindowCode = [
  'sum = a[0] + ... + a[k-1]; best = sum',
  'for r in k .. n-1:',
  '    sum += a[r] - a[r-k]      # one in, one out',
  '    if sum > best: best = sum; bestStart = r-k+1',
  'return best',
]
/** Maximum sum of any k consecutive values. */
export function slidingWindowSteps(input: number[], k: number): Step<WindowState>[] {
  const a = input.slice()
  if (!Number.isInteger(k) || k < 1 || k > a.length) throw new Error(`k must be between 1 and ${a.length}`)
  const out: Step<WindowState>[] = []
  let sum = 0
  const st = (o: Partial<WindowState>): WindowState => ({ arr: a, k, left: 0, right: -1, sum, best: null, bestStart: 0, phase: 'build', ...o })
  for (let r = 0; r < k; r++) {
    sum += a[r]
    out.push({ op: 'expand', line: 0, note: `Build the first window: add a[${r}] = ${a[r]}. Running sum = ${sum}.`, state: snap(st({ right: r, best: r === k - 1 ? sum : null })) })
  }
  let best = sum, bestStart = 0
  out.push({ op: 'first-window', line: 0, note: `First window [0..${k - 1}] has sum ${sum}. This is the best so far.`, state: snap(st({ left: 0, right: k - 1, best, bestStart, phase: 'slide' })) })
  for (let r = k; r < a.length; r++) {
    const out_ = a[r - k]
    sum += a[r] - out_
    const improved = sum > best
    if (improved) { best = sum; bestStart = r - k + 1 }
    out.push({ op: improved ? 'new-best' : 'slide', line: improved ? 3 : 2, note: `Slide right: add a[${r}] = ${a[r]}, remove a[${r - k}] = ${out_}. Sum = ${sum}${improved ? ` - a new best!` : ` (best stays ${best})`}.`, state: snap(st({ left: r - k + 1, right: r, best, bestStart, phase: 'slide' })) })
  }
  out.push({ op: 'done', line: 4, note: `Best window starts at index ${bestStart} with sum ${best}. Only ${a.length - k} slides were needed instead of re-adding ${k} values each time.`, state: snap(st({ left: bestStart, right: bestStart + k - 1, best, bestStart, phase: 'done' })) })
  return out
}
