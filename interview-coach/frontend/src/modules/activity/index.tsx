import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Orbit, Square } from 'lucide-react'
import { useApi } from '@/lib/useApi'
import { api } from '@/lib/api'
import { Panel, Badge, ErrorState, EmptyState, PageHeader, Skeleton, Button, cx, usePrefersReducedMotion } from '@/ui'

const Graph3D = lazy(() => import('./Graph3D'))
function webglOk() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false } }

const POS: Record<string, [number, number]> = { load_profile: [60, 40], assess_skills: [200, 40], plan_interview: [340, 40], ask_question: [480, 40], evaluate_answer: [480, 130], update_mastery: [340, 130], decide_next: [200, 130], reflection: [200, 220], report_generator: [340, 220], update_recommendations: [480, 220] }

export default function ActivityPage() {
  const runs = useApi<any[]>('/activity/runs')
  const graph = useApi<any>('/interviews/graph/definition')
  const [run, setRun] = useState<string | null>(null)
  const [events, setEvents] = useState<any[]>([])
  const [all, setAll] = useState<any[]>([])
  const [live, setLive] = useState(true)
  const [step, setStep] = useState<number | null>(null)
  const reduced = usePrefersReducedMotion()
  const [view, setView] = useState<'3d' | '2d'>(() => (reduced || !webglOk() ? '2d' : '3d'))

  useEffect(() => { if (!run && runs.data?.length) setRun(runs.data[0].run_id) }, [runs.data])
  useEffect(() => { if (run) api<any[]>(`/activity/events?run_id=${run}`).then((e) => { setEvents(e); setStep(null) }).catch(() => {}) }, [run])
  useEffect(() => {
    const f = () => { api<any[]>('/activity/events?limit=60').then(setAll).catch(() => {}); if (live) runs.refetch() }
    f(); const t = setInterval(f, 4000); return () => clearInterval(t)
  }, [live])

  const shown = step == null ? events : events.slice(0, step + 1)
  const touched = useMemo(() => new Set(shown.map((e) => e.agent.replace('interview-agent:', ''))), [shown])
  const active = shown.length ? shown[shown.length - 1].agent.replace('interview-agent:', '') : null

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Transparency" title="Agent Activity" subtitle="Real events emitted by graph nodes and modules while they ran. Nothing here is simulated, except rows tagged 'synthetic demo'." actions={<label className="flex items-center gap-2 text-xs text-ink-soft"><input type="checkbox" checked={live} onChange={(e) => setLive(e.target.checked)} />Auto-refresh</label>} />
      {runs.error && <ErrorState message={runs.error} onRetry={runs.refetch} />}
      <div className="grid gap-4 xl:grid-cols-3 [&>*]:min-w-0">
        <Panel title="Runs" pad={false}>
          <ul className="max-h-[340px] divide-y divide-white/[0.06] overflow-y-auto text-sm">
            {runs.loading && !runs.data && <li className="p-4"><Skeleton /></li>}
            {runs.data?.map((r) => <li key={r.run_id}><button onClick={() => setRun(r.run_id)} className={cx('flex w-full items-center justify-between gap-2 px-4 py-2.5 text-left hover:bg-white/[0.04]', run === r.run_id && 'bg-accent/15')}><span className="min-w-0"><span className="block truncate text-xs">{r.run_id}</span><span className="text-[11px] text-ink-mute">{r.started} - {r.events} events - {r.total_ms} ms</span></span>{r.is_demo ? <Badge tone="amber">synthetic demo</Badge> : r.errors ? <Badge tone="red">errors</Badge> : <Badge tone="green">ok</Badge>}</button></li>)}
            {runs.data?.length === 0 && <li className="p-4"><EmptyState title="No runs yet" hint="Run a mock interview or solve a coding problem." /></li>}
          </ul>
        </Panel>
        <Panel hero title="Interview agent graph" subtitle={step == null ? 'Highlighting nodes executed in the selected run' : `Replaying event ${step + 1} of ${events.length}`} className="xl:col-span-2"
          actions={<><div className="mr-1 flex gap-1 rounded-xl bg-white/[0.05] p-0.5"><Button size="sm" variant={view === '3d' ? 'secondary' : 'ghost'} aria-pressed={view === '3d'} onClick={() => setView('3d')}><Orbit className="h-3.5 w-3.5" />3D</Button><Button size="sm" variant={view === '2d' ? 'secondary' : 'ghost'} aria-pressed={view === '2d'} onClick={() => setView('2d')}><Square className="h-3.5 w-3.5" />2D</Button></div><Button size="sm" onClick={() => setStep((s) => (s == null ? 0 : Math.max(0, s - 1)))} disabled={!events.length}>Prev</Button><Button size="sm" onClick={() => setStep((s) => (s == null ? 0 : Math.min(events.length - 1, s + 1)))} disabled={!events.length}>Step</Button><Button size="sm" variant="ghost" onClick={() => setStep(null)}>All</Button></>}>
          {graph.data && view === '3d' ? (
            <div className="h-[340px]"><Suspense fallback={<Skeleton className="h-full" />}><Graph3D nodes={graph.data.nodes} edges={graph.data.edges} pos2d={POS} touched={touched} active={active} reducedMotion={reduced} onFail={() => setView('2d')} /></Suspense></div>
          ) : graph.data ? (
            <div className="overflow-x-auto"><svg viewBox="0 0 560 270" className="min-w-[520px] w-full" role="img" aria-label="LangGraph node diagram">
              <defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#4A586C" /></marker></defs>
              {graph.data.edges.map(([a, b]: [string, string], i: number) => { const [x1, y1] = POS[a], [x2, y2] = POS[b]; const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1; return <line key={i} x1={x1 + (dx / L) * 52} y1={y1 + (dy / L) * 20} x2={x2 - (dx / L) * 52} y2={y2 - (dy / L) * 20} stroke="#3A4659" strokeWidth={1.2} markerEnd="url(#ar)" /> })}
              {graph.data.nodes.map((n: string) => { const [x, y] = POS[n]; const on = touched.has(n), act = active === n; return (
                <g key={n}><rect x={x - 54} y={y - 20} width={108} height={40} rx={9} fill={act ? '#12254A' : on ? '#0D3329' : '#0C111C'} stroke={act ? '#8DB8FF' : on ? '#2FD8A0' : '#2D3A52'} strokeWidth={act ? 2 : 1} />
                  <text x={x} y={y + 4} textAnchor="middle" fontSize="10.5" fill={on || act ? '#EEF2FA' : '#8491A8'}>{n.replace(/_/g, ' ')}</text></g>) })}
            </svg></div>) : <Skeleton className="h-52" />}
          <p className="mt-2 text-[11px] text-ink-mute">Green = executed in this run. Blue = most recent node. Edges show possible transitions; conditional routing (follow-up, finish, more assessment) is decided at runtime.</p>
        </Panel>
      </div>
      <Panel className="min-w-0" title={run ? `Events for ${run}` : 'Events'} pad={false}>
        <EventTable rows={shown} />
      </Panel>
      <Panel className="min-w-0" title="Latest events across all modules" subtitle="Interview, coding, design and planning agents" pad={false}><EventTable rows={all} showRun /></Panel>
    </div>
  )
}

function EventTable({ rows, showRun }: { rows: any[]; showRun?: boolean }) {
  if (!rows.length) return <div className="p-4"><EmptyState title="No events" /></div>
  return (
    <div className="overflow-x-auto"><table className="w-full min-w-[720px] text-left text-xs">
      <thead className="border-b border-white/[0.07] text-ink-mute"><tr><th className="px-4 py-2 font-medium">Time</th><th className="px-2 font-medium">Agent</th><th className="px-2 font-medium">Status</th><th className="px-2 font-medium">Tool</th><th className="px-2 font-medium">Result</th><th className="px-2 font-medium">ms</th><th className="px-2 font-medium">Outcome</th></tr></thead>
      <tbody className="divide-y divide-white/[0.06]">{rows.map((e) => <tr key={e.id} className="align-top"><td className="whitespace-nowrap px-4 py-2 text-ink-mute">{e.created_at.slice(5, 16)}</td><td className="px-2 py-2">{e.agent}{e.is_demo ? <span className="ml-1 text-warn">(synthetic)</span> : null}</td><td className="px-2"><Badge tone={e.status === 'error' ? 'red' : e.status === 'done' ? 'green' : 'blue'}>{e.status}</Badge></td><td className="px-2 font-mono text-[11px] text-ink-soft">{e.tool}</td><td className="px-2 text-ink-soft">{e.summary}</td><td className="px-2 tabular-nums">{e.duration_ms}</td><td className="px-2 text-ink-mute">{e.outcome}</td></tr>)}</tbody>
    </table></div>
  )
}
