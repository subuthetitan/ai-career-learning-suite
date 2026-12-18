import { Step, snap } from './types'
export interface BSState { arr: number[]; lo: number; hi: number; mid: number | null; target: number; status: 'searching' | 'found' | 'absent'; index: number; probes: number }
export const binarySearchCode = [
  'lo, hi = 0, n - 1',
  'while lo <= hi:',
  '    mid = (lo + hi) // 2',
  '    if a[mid] == target: return mid',
  '    if a[mid] < target: lo = mid + 1',
  '    else: hi = mid - 1',
  'return -1',
]
export function binarySearchSteps(input: number[], target: number): Step<BSState>[] {
  for (let i = 1; i < input.length; i++) if (input[i - 1] > input[i]) throw new Error('Binary search needs a sorted array')
  const arr = input.slice()
  const out: Step<BSState>[] = []
  let lo = 0, hi = arr.length - 1, probes = 0
  const st = (o: Partial<BSState>): BSState => ({ arr, lo, hi, mid: null, target, status: 'searching', index: -1, probes, ...o })
  out.push({ op: 'init', line: 0, note: `Search for ${target} in ${arr.length} sorted values. The candidate range is the whole array [${lo}, ${hi}].`, state: snap(st({})) })
  while (lo <= hi) {
    const mid = Math.floor((lo + hi) / 2)
    probes++
    out.push({ op: 'probe', line: 2, note: `mid = floor((${lo} + ${hi}) / 2) = ${mid}. Look at a[${mid}] = ${arr[mid]}.`, state: snap(st({ mid })) })
    if (arr[mid] === target) {
      out.push({ op: 'found', line: 3, note: `a[${mid}] equals ${target}. Found at index ${mid} after ${probes} probe(s).`, state: snap(st({ mid, status: 'found', index: mid })) })
      return out
    }
    if (arr[mid] < target) {
      out.push({ op: 'go-right', line: 4, note: `${arr[mid]} < ${target}, so the target can only be to the right. lo becomes ${mid + 1}.`, state: snap(st({ mid, lo: mid + 1 })) })
      lo = mid + 1
    } else {
      out.push({ op: 'go-left', line: 5, note: `${arr[mid]} > ${target}, so the target can only be to the left. hi becomes ${mid - 1}.`, state: snap(st({ mid, hi: mid - 1 })) })
      hi = mid - 1
    }
  }
  out.push({ op: 'absent', line: 6, note: `lo (${lo}) passed hi (${hi}): the range is empty, so ${target} is not in the array.`, state: snap(st({ status: 'absent' })) })
  return out
}
