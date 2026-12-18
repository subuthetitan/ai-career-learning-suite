import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, Radar, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { ArrowRight, Calendar, Target, Info, Orbit, Square, Flame, Code2, Network, MessagesSquare, ListChecks, X, Sparkles } from 'lucide-react'
import { useApi } from '@/lib/useApi'
import { Panel, Stat, Badge, Button, Skeleton, ErrorState, EmptyState, ProgressBar, RingGauge, CountUp, Reveal, Tilt, masteryTone, palette, chartAxis, tooltipStyle, usePrefersReducedMotion, cx } from '@/ui'
import Constellation2D from './Constellation2D'
import Heatmap from './Heatmap'
import type { SkillNode } from './constellation'
import { colorFor, GROUP_LABEL, GROUP_TINT } from './constellation'

const Constellation3D = lazy(() => import('./constellation'))
const Gauge3D = lazy(() => import('./ReadinessGauge3D'))
const routeFor = (k: string) => ({ problem: '/coding', design: '/design', topic: '/library', interview: '/interviews' } as any)[k] || '/'
const pct = (x: number) => `${Math.round(x * 100)}%`

function webglOk() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false } }

export default function Overview() {
  const { data, error, loading, refetch } = useApi<any>('/dashboard')
  const nav = useNavigate()
  const reduced = usePrefersReducedMotion()
  const lowEnd = useMemo(() => (navigator.hardwareConcurrency || 8) <= 2, [])
  const [mode, setMode] = useState<'3d' | '2d'>(() => (reduced || lowEnd || !webglOk() ? '2d' : '3d'))
  const [gaugeOk, setGaugeOk] = useState(() => webglOk() && !lowEnd)
  const [sel, setSel] = useState<string | null>(null)
  useEffect(() => { if (data && !sel) setSel(data.nodes.filter((n: SkillNode) => n.attempts).sort((a: SkillNode, b: SkillNode) => b.priority - a.priority)[0]?.id ?? null) }, [data])

  if (loading && !data) return <div className="space-y-4"><Skeleton className="h-16 w-96" /><div className="grid gap-4 lg:grid-cols-12"><Skeleton className="h-[540px] lg:col-span-8" /><Skeleton className="h-[540px] lg:col-span-4" /></div></div>
  if (error) return <ErrorState message={error} onRetry={refetch} />
  if (!data) return null
  const d = data
  const node: SkillNode | undefined = d.nodes.find((n: SkillNode) => n.id === sel)
  const trend = d.readiness_trend
  const delta = trend.length > 1 ? +(trend[trend.length - 1].readiness - trend[0].readiness).toFixed(1) : 0
  const src = (s: string) => d.evidence_by_source.find((x: any) => x.source === s)
  const next = d.next_action
  const doneToday = d.plan_today.filter((p: any) => p.done).length
  const byId = (id: string) => d.nodes.find((n: SkillNode) => n.id === id)
  const first = d.profile.name.split(' ')[0]
  const role = d.profile.target_role.replace('-', ' ')
  const score = d.readiness.score

  return (
    <div className="space-y-6">
      <Reveal>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="eyebrow mb-2">Mission control</div>
            <h1 className="font-display text-3xl font-semibold tracking-tight sm:text-4xl lg:text-[44px] lg:leading-[1.05]">Welcome back, <span className="text-grad">{first}</span></h1>
            <p className="mt-2 text-sm text-ink-mute">{d.days_to_interview != null ? <>Interview target in <span className="font-medium text-ink">{d.days_to_interview} days</span> - {role}</> : <>Target role: <span className="text-ink-soft">{role}</span></>}</p>
          </div>
          {d.uses_demo_data && <Badge tone="amber">History below is synthetic demo data</Badge>}
        </div>
      </Reveal>

      <div className="grid gap-4 lg:grid-cols-12">
        {/* HERO: constellation */}
        <Reveal delay={0.05} className="lg:col-span-8 [&>section]:h-full">
          <Panel hero pad={false} className="h-full overflow-hidden" title="Skill constellation" subtitle="Node size = mastery. Colour = performance. Lines = prerequisites; moving light shows dependency flow."
            actions={<div className="flex gap-1 rounded-xl bg-white/[0.05] p-0.5"><Button size="sm" variant={mode === '3d' ? 'secondary' : 'ghost'} aria-pressed={mode === '3d'} onClick={() => setMode('3d')}><Orbit className="h-3.5 w-3.5" />3D</Button><Button size="sm" variant={mode === '2d' ? 'secondary' : 'ghost'} aria-pressed={mode === '2d'} onClick={() => setMode('2d')}><Square className="h-3.5 w-3.5" />2D</Button></div>}>
            <div className={cx('relative', mode === '2d' ? 'lg:grid lg:grid-cols-[1fr_300px] lg:items-start lg:gap-4 lg:p-4' : '')}>
              <div className="relative h-[400px] sm:h-[560px] lg:h-[730px]">
              {mode === '3d' ? <Suspense fallback={<Skeleton className="m-5 h-[440px]" />}><Constellation3D nodes={d.nodes} selected={sel} recommended={next?.skill_id ?? null} onSelect={setSel} onFail={() => setMode('2d')} reducedMotion={reduced} /></Suspense>
                : <Constellation2D nodes={d.nodes} selected={sel} onSelect={setSel} />}
              <div className="pointer-events-none absolute bottom-3 left-4 hidden flex-wrap gap-x-3 gap-y-1 text-[11px] text-ink-mute sm:flex">
                {Object.keys(GROUP_LABEL).filter((g) => d.nodes.some((n: SkillNode) => n.group === g)).map((g) => <span key={g} className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: GROUP_TINT[g] }} />{GROUP_LABEL[g]}</span>)}
              </div>
              {mode === '3d' && <div className="pointer-events-none absolute bottom-3 right-4 text-[11px] text-ink-mute">Drag to orbit - scroll to zoom - click a node</div>}
              </div>
              {node && (
                <aside aria-label="Selected skill" className={cx('rounded-2xl border', mode === '3d' ? 'absolute right-3 top-3 w-[min(300px,calc(100%-1.5rem))]' : 'm-3 lg:m-0') + ' border-white/10 bg-[#070B14]/85 p-4 shadow-lift backdrop-blur-xl'}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0"><div className="flex items-center gap-2"><span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: colorFor(node), boxShadow: `0 0 10px ${colorFor(node)}` }} /><span className="truncate font-display text-base font-semibold">{node.name}</span></div><div className="mt-0.5 text-[11px] text-ink-mute">{GROUP_LABEL[node.group] ?? node.group} - role weight {node.role_weight.toFixed(2)}</div></div>
                    <button onClick={() => setSel(null)} aria-label="Close skill details" className="rounded-md p-1 text-ink-mute hover:bg-white/10 hover:text-ink"><X className="h-3.5 w-3.5" /></button>
                  </div>
                  <div className="mt-3"><div className="mb-1 flex justify-between text-xs text-ink-soft"><span>Mastery</span><span className="tnum">{pct(node.mastery)} <span className="text-ink-mute">(confidence {pct(node.confidence)})</span></span></div><ProgressBar value={node.mastery} tone={masteryTone(node.mastery)} label="mastery" /></div>
                  <div className="mt-3 grid grid-cols-3 gap-2 text-center"><Mini l="Attempts" v={node.attempts} /><Mini l="Successful" v={Math.round(node.correct)} /><Mini l="Last 5" v={node.attempts ? pct(node.recent_rate) : '-'} /></div>
                  <div className="mt-2.5 text-[11px] text-ink-mute">Last practised: <span className="text-ink-soft">{node.last_practiced ? node.last_practiced.slice(0, 10) : 'never'}</span></div>
                  {node.weak_areas.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{node.weak_areas.map(([t, c]) => <Badge key={t} tone="red">{t} x{c}</Badge>)}</div>}
                  <div className="mt-2 text-[11px] leading-snug text-ink-mute">Prerequisites: {node.prerequisites.length ? node.prerequisites.map((p) => byId(p)?.name).join(', ') : 'none'}</div>
                  <Button variant="primary" className="mt-3 w-full" onClick={() => nav(`${routeFor(node.kind)}?skill=${node.id}`)}><Target className="h-4 w-4" />Start targeted practice</Button>
                </aside>
              )}
              {!node && mode === '3d' && <div className="pointer-events-none absolute right-3 top-3 hidden rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-xs text-ink-mute backdrop-blur sm:block">Select a skill to see evidence and start targeted practice.</div>}
            </div>
          </Panel>
        </Reveal>

        {/* RIGHT COLUMN: readiness gauge + next action */}
        <div className="flex flex-col gap-4 lg:col-span-4">
          <Reveal delay={0.1}>
            <Panel title="Readiness" subtitle="Practice-progress indicator" glow>
              <div className="relative mx-auto h-56 w-full max-w-[300px]">
                {gaugeOk && mode !== undefined ? <Suspense fallback={<Skeleton className="h-full" />}><Gauge3D score={score} reducedMotion={reduced} onFail={() => setGaugeOk(false)} fallback={<div className="grid h-full place-items-center"><RingGauge value={score / 100} size={190} stroke={12} /></div>} /></Suspense>
                  : <div className="grid h-full place-items-center"><RingGauge value={score / 100} size={190} stroke={12} /></div>}
                <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
                  <div><div className="font-display text-5xl font-semibold leading-none tracking-tight text-grad"><CountUp value={score} /></div><div className="mt-1 text-[11px] uppercase tracking-[0.16em] text-ink-mute">of 100</div></div>
                </div>
              </div>
              <div className="mt-1 flex items-center justify-between gap-2">
                {delta !== 0 ? <Badge tone={delta > 0 ? 'green' : 'red'}>{delta > 0 ? '+' : ''}{delta} in 8 wks</Badge> : <span />}
                <div className="h-10 w-28"><ResponsiveContainer><AreaChart data={trend}><defs><linearGradient id="rg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={palette.blue} stopOpacity={0.5} /><stop offset="100%" stopColor={palette.blue} stopOpacity={0} /></linearGradient></defs><Area dataKey="readiness" stroke={palette.blue} fill="url(#rg)" strokeWidth={2} isAnimationActive={!reduced} /></AreaChart></ResponsiveContainer></div>
              </div>
              <p className="mt-2 flex gap-1.5 text-[11px] leading-snug text-ink-mute"><Info className="mt-0.5 h-3 w-3 shrink-0" aria-hidden />Role-weighted average of skill mastery. Not a validated prediction of interview or employment outcomes.</p>
            </Panel>
          </Reveal>
          <Reveal delay={0.15} className="flex-1">
            <Panel className="h-full" title={<span className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-emerald" aria-hidden />Recommended next action</span>} subtitle="Ranked from mastery, role importance, prerequisites, recency and repeated mistakes">
              {next ? (
                <div className="flex h-full flex-col gap-3">
                  <div className="flex flex-wrap items-center gap-2"><span className="font-display text-xl font-semibold leading-tight">{next.title}</span><Badge tone="blue">{next.kind}</Badge><Badge>priority {next.priority}</Badge></div>
                  <p className="text-sm leading-relaxed text-ink-soft"><span className="font-medium text-ink">Why: </span>{next.why}</p>
                  <Button variant="primary" size="lg" className="mt-auto self-start" onClick={() => nav(`${next.route}?skill=${next.skill_id}`)}>Start <ArrowRight className="h-4 w-4" /></Button>
                </div>
              ) : <EmptyState title="No recommendation yet" />}
            </Panel>
          </Reveal>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          <Stat key="c" icon={<Code2 className="h-4 w-4" />} label="Coding progress" value={src('coding') ? <CountUp value={Math.round(src('coding').avg * 100)} suffix="%" /> : '-'} hint={`${src('coding')?.n ?? 0} graded attempts`} tone="blue" />,
          <Stat key="d" icon={<Network className="h-4 w-4" />} label="System design" value={byId('system-design').attempts ? <CountUp value={Math.round(byId('system-design').mastery * 100)} suffix="%" /> : '-'} hint="mastery" tone="green" />,
          <Stat key="b" icon={<MessagesSquare className="h-4 w-4" />} label="Behavioral" value={<CountUp value={Math.round(byId('behavioral').mastery * 100)} suffix="%" />} hint="mastery" tone="amber" />,
          <Stat key="t" icon={<ListChecks className="h-4 w-4" />} label="Today's plan" value={`${doneToday}/${d.plan_today.length}`} hint="items done" />,
        ].map((s, i) => <Reveal key={i} delay={0.2 + i * 0.05}><Tilt max={4}>{s}</Tilt></Reveal>)}
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <Panel className="lg:col-span-4" title="Topic radar" subtitle="Mastery by headline area"><div className="h-64"><ResponsiveContainer><RadarChart outerRadius="68%" data={d.headline.map((h: any) => ({ area: h.area.replace('Programming Languages', 'Languages').replace('Data Structures', 'Data Struct.'), v: Math.round(h.mastery * 100) }))}><defs><linearGradient id="rad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={palette.green} stopOpacity={0.55} /><stop offset="1" stopColor={palette.blue} stopOpacity={0.25} /></linearGradient></defs><PolarGrid stroke="#222C40" /><PolarAngleAxis dataKey="area" tick={{ ...chartAxis, fontSize: 10 }} /><Radar dataKey="v" stroke={palette.green} strokeWidth={2} fill="url(#rad)" isAnimationActive={!reduced} /><Tooltip contentStyle={tooltipStyle} /></RadarChart></ResponsiveContainer></div></Panel>
        <Panel className="lg:col-span-5" title="Readiness trend" subtitle="Recomputed from evidence available at each date"><div className="h-64"><ResponsiveContainer><AreaChart data={trend} margin={{ left: -10, right: 8, top: 8 }}><defs><linearGradient id="tr" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={palette.blue} stopOpacity={0.45} /><stop offset="100%" stopColor={palette.blue} stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="date" tick={chartAxis} tickLine={false} axisLine={false} tickFormatter={(x) => x.slice(5)} /><YAxis tick={chartAxis} tickLine={false} axisLine={false} width={34} /><Tooltip contentStyle={tooltipStyle} cursor={{ stroke: '#2D3A52' }} /><Area dataKey="readiness" stroke={palette.blue} fill="url(#tr)" strokeWidth={2.5} dot={false} isAnimationActive={!reduced} /></AreaChart></ResponsiveContainer></div></Panel>
        <Panel className="lg:col-span-3" title="Weakest skills" subtitle="Among practised skills">
          <ul className="space-y-4">{d.weakest.map((n: SkillNode) => <li key={n.id}><div className="mb-1.5 flex justify-between text-sm"><span>{n.name}</span><span className="tnum text-ink-mute">{pct(n.mastery)}</span></div><ProgressBar value={n.mastery} tone={masteryTone(n.mastery)} label={n.name} /></li>)}</ul>
          {d.weakest.length === 0 && <EmptyState title="No practice evidence yet" />}
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title={<span className="flex items-center gap-2"><Flame className="h-4 w-4 text-warn" aria-hidden />Practice calendar</span>} subtitle="Minutes per day, last 17 weeks" className="lg:col-span-2"><Heatmap data={d.heatmap} /></Panel>
        <Panel title="Upcoming goals" actions={<Link to="/roadmap" className="text-xs text-accent-strong hover:underline">Roadmap</Link>}>
          <ul className="space-y-2.5 text-sm">
            {d.days_to_interview != null && <li className="flex items-center gap-2"><Calendar className="h-4 w-4 text-warn" aria-hidden />Interview on {d.profile.interview_date} ({d.days_to_interview} days)</li>}
            {d.plan_today.map((p: any) => <li key={p.id} className="flex items-center justify-between gap-2"><span className={p.done ? 'text-ink-mute line-through' : ''}>{p.title}</span><span className="tnum text-xs text-ink-mute">{p.minutes}m</span></li>)}
            {!d.plan_today.length && <li className="text-ink-mute">No plan for today. Open the Roadmap to generate one.</li>}
          </ul>
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Recent mock interviews" actions={<Link to="/interviews" className="text-xs text-accent-strong hover:underline">Start one</Link>}>
          <ul className="divide-y divide-white/[0.06] text-sm">{d.sessions.map((s: any) => <li key={s.id} className="flex items-center justify-between py-2.5"><span className="capitalize">{s.type}</span><span className="flex items-center gap-2 text-ink-soft"><span className="tnum">{s.score ?? '-'}</span>{s.is_demo ? <Badge tone="amber">demo</Badge> : null}<span className="text-xs text-ink-mute">{s.created_at.slice(5, 10)}</span></span></li>)}</ul>
          {!d.sessions.length && <EmptyState title="No interviews yet" hint="Run your first mock interview to start building evidence." />}
        </Panel>
        <Panel title="Recent feedback">
          {d.recent_feedback.length ? d.recent_feedback.map((f: any, i: number) => <div key={i} className="mb-3 text-sm"><div className="text-ink">{f.question}</div><div className="text-xs text-ink-mute">Score {f.score}. {(f.evaluation.missing_concepts || []).slice(0, 2).join(', ') && 'Missing: ' + (f.evaluation.missing_concepts || []).slice(0, 2).join(', ')}</div></div>)
            : <EmptyState title="No live feedback yet" hint="Answer a mock interview question to see feedback here." />}
        </Panel>
        <Panel title="Recommended challenge">
          {d.challenge ? <div className="space-y-2 text-sm"><div className="font-display text-base font-medium">{d.challenge.title} problem set</div><p className="text-xs leading-relaxed text-ink-soft">{d.challenge.why}</p><Button size="sm" onClick={() => nav(`/coding?skill=${d.challenge.skill_id}`)}>Open in Coding Arena</Button></div> : <EmptyState title="Nothing to recommend" />}
        </Panel>
      </div>

      <Panel title="Ranked recommendations" subtitle="Each item explains itself. Order changes as new evidence arrives.">
        <ol className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{d.recommendations.slice(0, 6).map((r: any, i: number) => (
          <li key={r.skill_id} className="glass-flat p-4 transition-colors hover:bg-white/[0.045]"><div className="flex items-center justify-between gap-2"><span className="flex items-center gap-2 text-sm font-medium"><span className="grid h-6 w-6 place-items-center rounded-full bg-accent/15 text-[11px] font-semibold text-accent-strong tnum">{i + 1}</span>{r.title}</span><Badge tone="blue">{r.kind}</Badge></div><p className="mt-2 text-xs leading-relaxed text-ink-soft">{r.why}</p><Link to={`${r.route}?skill=${r.skill_id}`} className="mt-2.5 inline-flex items-center gap-1 text-xs text-accent-strong hover:underline">Practise <ArrowRight className="h-3 w-3" /></Link></li>))}</ol>
      </Panel>
    </div>
  )
}
const Mini = ({ l, v }: { l: string; v: any }) => <div className="rounded-lg bg-white/[0.05] py-1.5"><div className="tnum text-sm font-semibold">{v}</div><div className="text-[10px] uppercase tracking-wider text-ink-mute">{l}</div></div>
