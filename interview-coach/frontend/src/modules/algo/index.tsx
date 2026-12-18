import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Box, Square, Play, Pause, SkipBack, SkipForward, RotateCcw, StepBack, StepForward, Code2, Info } from 'lucide-react'
import { webglOk, prefersReducedMotion } from '@/lib/Stage3D'
import { PageHeader, Panel, Button, Badge, ErrorState, ProgressBar, cx } from '@/ui'
import { api } from '@/lib/api'
import { useApi } from '@/lib/useApi'
import { ALGOS, AlgoDef } from './registry'
import { ArrayView as A2, StackView as S2, GraphView as G2, Tone, Tag } from './Viz'
import type { Step } from './algorithms'
const Array3D = lazy(() => import('./Viz3D').then((m) => ({ default: m.Array3D })))
const Stack3D = lazy(() => import('./Viz3D').then((m) => ({ default: m.Stack3D })))
const Graph3D = lazy(() => import('./Viz3D').then((m) => ({ default: m.Graph3D })))

const SPEEDS = [{ l: '0.5x', ms: 1400 }, { l: '1x', ms: 800 }, { l: '2x', ms: 400 }, { l: '4x', ms: 180 }]

function Visual({ algo, step, graph, view, onFail }: { algo: AlgoDef; step: Step<any>; graph?: any; view: '2d' | '3d'; onFail: () => void }) {
  const s = step.state
  const d3 = view === '3d'
  const ArrayView = (d3 ? Array3D : A2) as unknown as typeof A2, StackView = (d3 ? Stack3D : S2) as unknown as typeof S2, GraphView = (d3 ? Graph3D : G2) as unknown as typeof G2
  const fp = d3 ? { onFail } : {}
  switch (algo.kind) {
    case 'array': {
      const tags: Tag[] = []
      if (s.lo <= s.hi) { tags.push({ i: s.lo, label: 'lo' }); tags.push({ i: s.hi, label: 'hi' }) }
      if (s.mid !== null) tags.push({ i: s.mid, label: 'mid', tone: 'warn' })
      return <ArrayView {...fp} label={`Sorted array, searching for ${s.target}`} values={s.arr} tags={tags}
        tone={(i) => (s.status === 'found' && i === s.index ? 'good' : i === s.mid ? 'active' : i >= s.lo && i <= s.hi ? 'idle' : 'dim')} />
    }
    case 'sort':
      return <ArrayView {...fp} bars label="Array being sorted by bubble sort" values={s.arr} tags={s.compare ? [{ i: s.compare[0], label: 'a' }, { i: s.compare[1], label: 'b' }] : []}
        tone={(i) => (i >= s.sortedFrom ? 'good' : s.compare && s.compare.includes(i) ? (step.op === 'swap' ? 'warn' : 'active') : 'idle')} />
    case 'merge': {
      const merged = (i: number) => s.sortedRanges.some(([a, b]: number[]) => i >= a && i <= b)
      return (
        <div>
          <ArrayView {...fp} bars label="Array being sorted by merge sort" values={s.arr} tags={s.write !== null ? [{ i: s.write, label: 'write' }] : []}
            tone={(i) => (s.done ? 'good' : s.write === i ? 'active' : i >= s.lo && i <= s.hi && s.left.length ? 'warn' : merged(i) ? 'good' : 'idle')} />
          {(s.left.length > 0 || s.right.length > 0) && (
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {[['Left half', s.left, s.li], ['Right half', s.right, s.ri]].map(([name, arr, cur]: any) => (
                <div key={name} className="rounded-md border border-line bg-surface-2 p-2 text-xs"><div className="mb-1 text-ink-mute">{name} (next item underlined)</div>
                  <div className="flex flex-wrap gap-1">{arr.map((v: number, i: number) => <span key={i} className={cx('rounded border px-1.5 py-0.5 tabular-nums', i < cur ? 'border-line text-ink-mute line-through' : i === cur ? 'border-accent bg-accent/20 underline' : 'border-line-strong')}>{v}</span>)}</div></div>
              ))}
            </div>
          )}
        </div>
      )
    }
    case 'window': {
      const tags: Tag[] = s.right >= 0 ? [{ i: Math.max(0, s.left), label: 'L' }, { i: s.right, label: 'R', tone: 'warn' }] : []
      return (
        <div>
          <ArrayView {...fp} label={`Sliding window of size ${s.k}`} values={s.arr} tags={tags}
            tone={(i) => (s.phase === 'done' && i >= s.bestStart && i < s.bestStart + s.k ? 'good' : s.right >= 0 && i >= s.left && i <= s.right ? 'active' : 'idle')} />
          <div className="mt-2 flex flex-wrap justify-center gap-4 text-sm"><span>Window sum: <b className="tabular-nums">{s.sum}</b></span><span>Best so far: <b className="tabular-nums text-emerald-strong">{s.best ?? '-'}</b></span></div>
        </div>
      )
    }
    case 'twoptr':
      return (
        <div>
          <ArrayView {...fp} label={`Two pointers searching for sum ${s.target}`} values={s.arr} tags={[{ i: s.left, label: 'left' }, { i: s.right, label: 'right', tone: 'warn' }]}
            tone={(i) => (s.status === 'found' && (i === s.left || i === s.right) ? 'good' : i === s.left || i === s.right ? 'active' : s.status === 'searching' && i > s.left && i < s.right ? 'idle' : 'dim')} />
          <div className="mt-2 text-center text-sm">target <b>{s.target}</b>{s.sum !== null && <> | current sum <b className={s.sum === s.target ? 'text-emerald-strong' : 'text-warn'}>{s.sum}</b></>}</div>
        </div>
      )
    case 'stack':
      return <StackView {...fp} stack={s.stack} popped={s.popped} peeked={s.peeked} error={s.error} />
    case 'graph': {
      const L = graph.labels
      const inFr = new Set(s.frontier as number[])
      return <GraphView {...fp} g={graph} queueLabel={s.frontierKind === 'queue' ? 'Queue (front first):' : 'Stack (top last):'} queue={(s.frontier as number[]).map((i) => L[i])}
        nodeFill={(i): Tone => (s.current === i ? 'active' : s.visited[i] ? 'good' : inFr.has(i) ? 'warn' : 'idle')}
        nodeNote={(i) => (s.dist[i] === null ? '' : `d=${s.dist[i]}`)}
        edgeTone={(u, v): Tone => (s.considering && ((s.considering[0] === u && s.considering[1] === v) || (!graph.directed && s.considering[0] === v && s.considering[1] === u)) ? 'warn' : s.parent[v] === u || (!graph.directed && s.parent[u] === v) ? 'good' : 'idle')} />
    }
    case 'dijkstra': {
      const L = graph.labels
      const inPq = new Set((s.pq as [number, number][]).map((p) => p[1]))
      return <GraphView {...fp} g={graph} queueLabel="Priority queue (dist, node):" queue={(s.pq as [number, number][]).map((p) => `${p[0]}, ${L[p[1]]}`)}
        nodeFill={(i): Tone => (s.current === i ? 'active' : s.settled[i] ? 'good' : inPq.has(i) ? 'warn' : 'idle')}
        nodeNote={(i) => (s.dist[i] === null ? 'inf' : `d=${s.dist[i]}`)}
        edgeTone={(u, v): Tone => (s.relax && ((s.relax.from === u && s.relax.to === v) || (!graph.directed && s.relax.from === v && s.relax.to === u)) ? (s.relax.improved ? 'warn' : 'bad') : s.parent[v] === u || (!graph.directed && s.parent[u] === v) ? 'good' : 'idle')} />
    }
  }
}

export default function AlgorithmStudio() {
  const [sp, setSp] = useSearchParams()
  const nav = useNavigate()
  const algo = ALGOS.find((a) => a.id === sp.get('algo')) ?? ALGOS[0]
  const [inputs, setInputs] = useState<Record<string, string>>(algo.defaults)
  const [built, setBuilt] = useState<{ steps: Step<any>[]; graph?: any } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [idx, setIdx] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const reported = useRef<string>('')
  const catalog = useApi<any[]>('/algo/catalog')
  const [studied, setStudied] = useState<string | null>(null)
  const canGl = useMemo(() => webglOk(), [])
  const [view, setView] = useState<'2d' | '3d'>(() => { const v = localStorage.getItem('forge.algo.view'); return v === '3d' && canGl && !prefersReducedMotion() ? '3d' : '2d' })
  const [glFailed, setGlFailed] = useState(false)
  const pickView = (v: '2d' | '3d') => { setView(v); try { localStorage.setItem('forge.algo.view', v) } catch { /* private mode */ } }
  const shown = view === '3d' && !glFailed ? '3d' : '2d'

  const apply = useCallback((vals: Record<string, string>) => {
    try { const b = algo.build(vals); setBuilt(b); setError(null); setIdx(0); setPlaying(false); reported.current = ''; setStudied(null) }
    catch (e: any) { setError(e.message); setBuilt(null); setPlaying(false) }
  }, [algo])
  useEffect(() => { setInputs(algo.defaults); apply(algo.defaults) }, [algo, apply])

  const steps = built?.steps ?? []
  const last = steps.length - 1
  useEffect(() => {
    if (!playing) return
    if (idx >= last) { setPlaying(false); return }
    const t = setTimeout(() => setIdx((i) => Math.min(last, i + 1)), SPEEDS[speed].ms)
    return () => clearTimeout(t)
  }, [playing, idx, last, speed])

  // light "studied" evidence once the learner has seen >= 80% of a run
  useEffect(() => {
    if (!steps.length || idx < Math.floor(0.8 * last) || reported.current === `${algo.id}:${JSON.stringify(inputs)}`) return
    reported.current = `${algo.id}:${JSON.stringify(inputs)}`
    api('/algo/studied', { method: 'POST', body: { algo_id: algo.id, steps_viewed: idx + 1, total_steps: steps.length } })
      .then((r: any) => setStudied(r.recorded ? 'Recorded as light self-study evidence (low weight) for ' + (catalog.data?.find((c) => c.id === algo.id)?.skill_name ?? 'this skill') : null)).catch(() => {})
  }, [idx])

  const onKey = (e: React.KeyboardEvent) => {
    if ((e.target as HTMLElement).tagName === 'INPUT' || (e.target as HTMLElement).tagName === 'SELECT') return
    if (e.key === 'ArrowRight') { e.preventDefault(); setIdx((i) => Math.min(last, i + 1)) }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)) }
    else if (e.key === ' ') { e.preventDefault(); setPlaying((p) => !p) }
  }

  const step = steps[Math.min(idx, last)]
  const related = catalog.data?.find((c) => c.id === algo.id)

  return (
    <div onKeyDown={onKey}>
      <PageHeader title="Algorithm Studio" eyebrow="Visualise" subtitle="Every frame below is real algorithm state computed step by step from your input (pure, unit-tested step generators), not a canned animation." />
      <div className="mb-4 flex flex-wrap gap-1.5" role="tablist" aria-label="Algorithms">
        {ALGOS.map((a) => (
          <button key={a.id} role="tab" aria-selected={a.id === algo.id} onClick={() => setSp({ algo: a.id })}
            className={cx('rounded-lg border px-3 py-1.5 text-sm transition-colors', a.id === algo.id ? 'border-accent bg-accent-soft text-accent-strong' : 'border-line bg-surface-1 text-ink-soft hover:bg-surface-2')}>{a.name}</button>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-4">
          <Panel hero title={algo.name} subtitle={algo.blurb} actions={<><Badge tone="blue">time {algo.complexity.time}</Badge><Badge>space {algo.complexity.space}</Badge></>}>
            <form className="mb-3 flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); apply(inputs) }}>
              {algo.fields.map((f) => (
                <label key={f.key} className={cx('flex flex-col gap-1 text-xs text-ink-mute', f.kind === 'numbers' || f.kind === 'text' ? 'min-w-[220px] flex-1' : 'w-28')}>
                  {f.label}
                  <input value={inputs[f.key] ?? ''} onChange={(e) => setInputs({ ...inputs, [f.key]: e.target.value })} placeholder={f.hint}
                    className="rounded-md border border-line bg-surface-2 px-2.5 py-1.5 font-mono text-sm text-ink outline-none focus:border-accent" spellCheck={false} />
                </label>
              ))}
              <Button type="submit" variant="primary">Run on this input</Button>
              <Button type="button" onClick={() => { setInputs(algo.defaults); apply(algo.defaults) }}>Use example</Button>
            </form>
            {error && <ErrorState message={error} />}
            {step && built && (
              <>
                <div className="mb-2 flex items-center justify-end gap-2 text-xs text-ink-mute">
                  {glFailed && <span>3D unavailable on this device</span>}
                  <div role="group" aria-label="Render mode" className="inline-flex rounded-lg border border-line bg-surface-2 p-0.5">
                    <button type="button" aria-pressed={shown === '2d'} onClick={() => pickView('2d')} className={cx('inline-flex items-center gap-1 rounded-md px-2.5 py-1', shown === '2d' ? 'bg-accent-soft text-accent-strong' : 'hover:text-ink')}><Square className="h-3 w-3" aria-hidden />2D</button>
                    <button type="button" aria-pressed={shown === '3d'} disabled={!canGl || glFailed} onClick={() => pickView('3d')} className={cx('inline-flex items-center gap-1 rounded-md px-2.5 py-1 disabled:opacity-40', shown === '3d' ? 'bg-accent-soft text-accent-strong' : 'hover:text-ink')}><Box className="h-3 w-3" aria-hidden />3D</button>
                  </div>
                </div>
                <div className="overflow-x-auto rounded-lg border border-line bg-surface-0 p-3"><Suspense fallback={<div className="h-[280px] animate-pulse rounded-lg bg-surface-2" />}><Visual algo={algo} step={step} graph={built.graph} view={shown} onFail={() => setGlFailed(true)} /></Suspense></div>
                <div aria-live="polite" className="mt-3 flex items-start gap-2 rounded-lg border border-line bg-surface-2 px-3 py-2.5 text-sm"><Info className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden /><span><span className="mr-2 rounded bg-surface-3 px-1.5 py-0.5 font-mono text-[11px] text-ink-soft">{step.op}</span>{step.note}</span></div>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <Button size="sm" aria-label="Reset" onClick={() => { setIdx(0); setPlaying(false) }}><RotateCcw className="h-3.5 w-3.5" />Reset</Button>
                  <Button size="sm" aria-label="First step" onClick={() => { setIdx(0); setPlaying(false) }} disabled={idx === 0}><SkipBack className="h-3.5 w-3.5" /></Button>
                  <Button size="sm" aria-label="Step back" onClick={() => setIdx((i) => Math.max(0, i - 1))} disabled={idx === 0}><StepBack className="h-3.5 w-3.5" />Back</Button>
                  <Button size="sm" variant="primary" aria-label={playing ? 'Pause' : 'Play'} onClick={() => { if (idx >= last) setIdx(0); setPlaying(!playing) }}>{playing ? <><Pause className="h-3.5 w-3.5" />Pause</> : <><Play className="h-3.5 w-3.5" />Play</>}</Button>
                  <Button size="sm" aria-label="Step forward" onClick={() => setIdx((i) => Math.min(last, i + 1))} disabled={idx >= last}>Next<StepForward className="h-3.5 w-3.5" /></Button>
                  <Button size="sm" aria-label="Last step" onClick={() => { setIdx(last); setPlaying(false) }} disabled={idx >= last}><SkipForward className="h-3.5 w-3.5" /></Button>
                  <div className="ml-auto flex items-center gap-1" role="group" aria-label="Speed">{SPEEDS.map((s, i) => <button key={s.l} onClick={() => setSpeed(i)} aria-pressed={speed === i} className={cx('rounded px-2 py-1 text-xs', speed === i ? 'bg-accent-soft text-accent-strong' : 'text-ink-mute hover:text-ink')}>{s.l}</button>)}</div>
                </div>
                <div className="mt-3 flex items-center gap-3 text-xs text-ink-mute">
                  <span className="tabular-nums">Step {idx + 1} / {steps.length}</span>
                  <input type="range" min={0} max={last} value={idx} onChange={(e) => { setIdx(+e.target.value); setPlaying(false) }} aria-label="Scrub through steps" className="h-1 flex-1 accent-[#5B9BFF]" />
                </div>
                <p className="mt-2 text-[11px] text-ink-mute">Keyboard: left / right arrows step, space plays or pauses.</p>
                {studied && <p className="mt-2 text-xs text-emerald-strong">{studied}</p>}
              </>
            )}
          </Panel>
        </div>
        <div className="space-y-4">
          <Panel title="Pseudocode" subtitle="Highlighted line = the operation of the current step">
            <pre className="overflow-x-auto rounded-md bg-surface-0 p-2 font-mono text-xs leading-6">
              {algo.code.map((l, i) => <div key={i} className={cx('whitespace-pre rounded px-1.5', step && step.line === i ? 'bg-accent/25 text-ink' : 'text-ink-soft')}>{l}</div>)}
            </pre>
          </Panel>
          <Panel title="Practice what you just watched" subtitle={related ? `Trains: ${related.skill_name}` : undefined}>
            <ul className="space-y-1.5">
              {(related?.problems ?? []).map((p: any) => (
                <li key={p.id}><button onClick={() => nav(`/coding?problem=${p.id}`)} className="flex w-full items-center justify-between gap-2 rounded-md border border-line bg-surface-2 px-3 py-2 text-left text-sm hover:border-accent"><span className="flex items-center gap-2"><Code2 className="h-3.5 w-3.5 text-accent" aria-hidden />{p.title}</span><Badge tone={p.difficulty === 1 ? 'green' : p.difficulty === 2 ? 'amber' : 'red'}>{p.difficulty_label}</Badge></button></li>
              ))}
              {catalog.loading && <li className="text-xs text-ink-mute">Loading related problems...</li>}
              {catalog.error && <li className="text-xs text-danger">Could not load related problems: {catalog.error}</li>}
            </ul>
            <div className="mt-3"><ProgressBar value={steps.length ? (idx + 1) / steps.length : 0} label="Run progress" /></div>
            <p className="mt-2 text-[11px] text-ink-mute">Watching a full run adds only light self-study evidence (weight 0.3, once per algorithm per day). Solving problems counts far more.</p>
          </Panel>
        </div>
      </div>
    </div>
  )
}


