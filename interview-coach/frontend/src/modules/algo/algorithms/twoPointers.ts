import { Step, snap } from './types'
export interface TwoPtrState { arr: number[]; left: number; right: number; target: number; sum: number | null; status: 'searching' | 'found' | 'absent' }
export const twoPointersCode = [
  'left, right = 0, n - 1   # array is sorted',
  'while left < right:',
  '    s = a[left] + a[right]',
  '    if s == target: return (left, right)',
  '    if s < target: left += 1      # need a bigger sum',
  '    else: right -= 1              # need a smaller sum',
  'return none',
]
export function twoPointersSteps(input: number[], target: number): Step<TwoPtrState>[] {
  for (let i = 1; i < input.length; i++) if (input[i - 1] > input[i]) throw new Error('Two-pointer pair search needs a sorted array')
  const a = input.slice()
  const out: Step<TwoPtrState>[] = []
  let l = 0, r = a.length - 1
  const st = (o: Partial<TwoPtrState>): TwoPtrState => ({ arr: a, left: l, right: r, target, sum: null, status: 'searching', ...o })
  out.push({ op: 'init', line: 0, note: `Find two values summing to ${target}. Start with pointers at both ends.`, state: snap(st({})) })
  while (l < r) {
    const s = a[l] + a[r]
    if (s === target) { out.push({ op: 'found', line: 3, note: `${a[l]} + ${a[r]} = ${s} = target. Found the pair at indices ${l} and ${r}.`, state: snap(st({ sum: s, status: 'found' })) }); return out }
    if (s < target) {
      out.push({ op: 'move-left', line: 4, note: `${a[l]} + ${a[r]} = ${s} < ${target}. The sum is too small; the right value is already the largest we can pair, so move left forward.`, state: snap(st({ sum: s })) })
      l++
    } else {
      out.push({ op: 'move-right', line: 5, note: `${a[l]} + ${a[r]} = ${s} > ${target}. The sum is too big; the left value is the smallest possible, so move right backward.`, state: snap(st({ sum: s })) })
      r--
    }
  }
  out.push({ op: 'absent', line: 6, note: 'The pointers met without finding a pair: no two values sum to the target.', state: snap(st({ status: 'absent' })) })
  return out
}
