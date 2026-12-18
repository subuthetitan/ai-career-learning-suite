import { Step, snap } from './types'
export interface StackState { stack: number[]; opIndex: number; op: string; popped: number | null; peeked: number | null; error: string | null }
export const stackCode = [
  'push(x): stack.append(x)',
  'pop():   if empty -> underflow error else return stack.pop()',
  'peek():  if empty -> error else return stack[-1]',
  'LIFO: the last item pushed is the first popped',
]
/** ops like "push 5, push 2, pop, peek, push 9". Underflow is reported as a step, never thrown. */
export function parseStackOps(text: string): string[] {
  const ops = text.split(/[,;\n]+/).map((s) => s.trim()).filter(Boolean)
  if (ops.length === 0) throw new Error('Enter at least one operation, e.g. push 4, push 7, pop')
  if (ops.length > 30) throw new Error('At most 30 operations')
  for (const o of ops) if (!/^(push\s+-?\d+|pop|peek)$/i.test(o)) throw new Error(`Unknown operation "${o}". Use push <number>, pop or peek`)
  return ops
}
export function stackSteps(ops: string[]): Step<StackState>[] {
  const stack: number[] = []
  const out: Step<StackState>[] = []
  out.push({ op: 'init', line: 3, note: 'Start with an empty stack. Only the top can be touched.', state: snap({ stack, opIndex: -1, op: '', popped: null, peeked: null, error: null }) })
  ops.forEach((raw, i) => {
    const [cmd, arg] = raw.trim().toLowerCase().split(/\s+/)
    if (cmd === 'push') {
      stack.push(parseInt(arg, 10))
      out.push({ op: 'push', line: 0, note: `push ${arg}: place it on top. The stack now has ${stack.length} item(s).`, state: snap({ stack, opIndex: i, op: raw, popped: null, peeked: null, error: null }) })
    } else if (cmd === 'pop') {
      if (stack.length === 0) out.push({ op: 'underflow', line: 1, note: 'pop on an empty stack: underflow. A real program must check for this before popping.', state: snap({ stack, opIndex: i, op: raw, popped: null, peeked: null, error: 'underflow' }) })
      else { const v = stack.pop() as number; out.push({ op: 'pop', line: 1, note: `pop: remove the top item ${v} (the most recently pushed).`, state: snap({ stack, opIndex: i, op: raw, popped: v, peeked: null, error: null }) }) }
    } else {
      if (stack.length === 0) out.push({ op: 'empty-peek', line: 2, note: 'peek on an empty stack: nothing to look at.', state: snap({ stack, opIndex: i, op: raw, popped: null, peeked: null, error: 'empty' }) })
      else out.push({ op: 'peek', line: 2, note: `peek: the top is ${stack[stack.length - 1]}; the stack is unchanged.`, state: snap({ stack, opIndex: i, op: raw, popped: null, peeked: stack[stack.length - 1], error: null }) })
    }
  })
  return out
}
