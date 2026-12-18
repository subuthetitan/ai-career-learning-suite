import { Graph } from './algorithms'
import { cx } from '@/ui'

const C = { accent: '#5B9BFF', emerald: '#34D3A0', warn: '#F2B84B', danger: '#F0707A', line: '#34404F', mute: '#7B879A', ink: '#E6EAF1', surf: '#1A2029', surf3: '#222A36' }
export type Tone = 'idle' | 'active' | 'good' | 'warn' | 'bad' | 'dim'
const toneBar: Record<Tone, string> = { idle: 'bg-surface-3 border-line-strong', active: 'bg-accent/80 border-accent', good: 'bg-emerald/70 border-emerald', warn: 'bg-warn/70 border-warn', bad: 'bg-danger/70 border-danger', dim: 'bg-surface-2 border-line opacity-40' }

export interface Tag { i: number; label: string; tone?: Tone }

/** Array drawn as bars (sorting) or boxes (search). Pure presentation: tones/tags come from the real step state. */
export function ArrayView({ values, tone, tags = [], bars = false, label }: { values: number[]; tone: (i: number) => Tone; tags?: Tag[]; bars?: boolean; label: string }) {
  const max = Math.max(1, ...values.map((v) => Math.abs(v)))
  return (
    <div role="img" aria-label={label} className="overflow-x-auto">
      <div className="flex min-w-fit items-end justify-center gap-1.5 px-2 pt-6" style={{ minHeight: bars ? 220 : 110 }}>
        {values.map((v, i) => {
          const here = tags.filter((t) => t.i === i)
          return (
            <div key={i} className="flex flex-col items-center gap-1">
              <div className="flex h-5 items-end gap-0.5 text-[10px] font-semibold">
                {here.map((t, k) => <span key={k} className={cx('rounded px-1', t.tone === 'bad' ? 'bg-danger/20 text-danger' : t.tone === 'good' ? 'bg-emerald/20 text-emerald-strong' : t.tone === 'warn' ? 'bg-warn/20 text-warn' : 'bg-accent/20 text-accent-strong')}>{t.label}</span>)}
              </div>
              <div className={cx('flex items-end justify-center rounded-t-md border text-xs font-medium tabular-nums transition-all duration-150', toneBar[tone(i)], bars ? 'w-9 pb-1' : 'h-11 w-11 items-center rounded-md')}
                style={bars ? { height: 24 + (Math.abs(v) / max) * 150 } : undefined}>{v}</div>
              <div className="text-[10px] text-ink-mute">{i}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export function StackView({ stack, popped, peeked, error }: { stack: number[]; popped: number | null; peeked: number | null; error: string | null }) {
  return (
    <div className="flex flex-col items-center gap-3 py-2" role="img" aria-label={`Stack with ${stack.length} items, top is ${stack.length ? stack[stack.length - 1] : 'none'}`}>
      <div className="flex h-8 items-center gap-3 text-xs">
        {popped !== null && <span className="rounded bg-warn/20 px-2 py-1 text-warn">popped {popped}</span>}
        {peeked !== null && <span className="rounded bg-accent/20 px-2 py-1 text-accent-strong">peek = {peeked}</span>}
        {error && <span className="rounded bg-danger/20 px-2 py-1 text-danger">{error === 'underflow' ? 'underflow: stack is empty' : 'stack is empty'}</span>}
      </div>
      <div className="flex min-h-[200px] w-40 flex-col-reverse justify-start gap-1 rounded-b-lg border-x-2 border-b-2 border-line-strong px-2 pb-2 pt-2">
        {stack.map((v, i) => (
          <div key={i} className={cx('relative flex h-9 items-center justify-center rounded-md border text-sm font-medium tabular-nums', i === stack.length - 1 ? 'border-accent bg-accent/70' : 'border-line-strong bg-surface-3')}>
            {v}{i === stack.length - 1 && <span className="absolute -right-12 text-[10px] text-accent-strong">top</span>}
          </div>
        ))}
        {stack.length === 0 && <div className="m-auto text-xs text-ink-mute">empty</div>}
      </div>
    </div>
  )
}

/** Nodes on a circle; colours from traversal/Dijkstra state. */
export function GraphView({ g, nodeFill, nodeNote, edgeTone, queueLabel, queue }: {
  g: Graph; nodeFill: (i: number) => Tone; nodeNote: (i: number) => string; edgeTone: (u: number, v: number) => Tone; queueLabel?: string; queue?: string[]
}) {
  const n = g.labels.length, R = 120, cx0 = 170, cy0 = 150
  const pos = g.labels.map((_, i) => { const a = (2 * Math.PI * i) / n - Math.PI / 2; return [cx0 + R * Math.cos(a), cy0 + R * Math.sin(a)] as const })
  const fill: Record<Tone, string> = { idle: C.surf3, active: C.accent, good: C.emerald, warn: C.warn, bad: C.danger, dim: C.surf }
  const weighted = g.edges.some((e) => e[2] !== 1)
  return (
    <div>
      <svg viewBox="0 0 340 325" className="mx-auto w-full max-w-[460px]" role="img" aria-label={`Graph with ${n} nodes and ${g.edges.length} edges`}>
        {g.edges.map(([u, v, w], k) => {
          const [x1, y1] = pos[u], [x2, y2] = pos[v], t = edgeTone(u, v)
          return (
            <g key={k}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={t === 'idle' || t === 'dim' ? C.line : fill[t]} strokeWidth={t === 'idle' || t === 'dim' ? 1.5 : 3} />
              {weighted && <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 4} textAnchor="middle" fontSize="10" fill={C.ink} stroke={C.surf} strokeWidth="3" paintOrder="stroke">{w}</text>}
            </g>
          )
        })}
        {g.labels.map((l, i) => (
          <g key={l}>
            <circle cx={pos[i][0]} cy={pos[i][1]} r="17" fill={fill[nodeFill(i)]} stroke={C.line} strokeWidth="1.5" />
            <text x={pos[i][0]} y={pos[i][1] + 4} textAnchor="middle" fontSize="12" fontWeight="600" fill={nodeFill(i) === 'idle' || nodeFill(i) === 'dim' ? C.ink : '#06101F'}>{l}</text>
            <text x={pos[i][0]} y={pos[i][1] + 31} textAnchor="middle" fontSize="10" fill={C.ink} stroke={C.surf} strokeWidth="3" paintOrder="stroke">{nodeNote(i)}</text>
          </g>
        ))}
      </svg>
      {queue && <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs"><span className="text-ink-mute">{queueLabel}</span>{queue.length ? queue.map((q, i) => <span key={i} className="rounded border border-line-strong bg-surface-3 px-1.5 py-0.5 tabular-nums">{q}</span>) : <span className="text-ink-mute">(empty)</span>}</div>}
    </div>
  )
}
