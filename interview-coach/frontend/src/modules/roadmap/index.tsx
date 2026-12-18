import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Check, RotateCcw, CalendarClock } from 'lucide-react'
import { useApi } from '@/lib/useApi'
import { post } from '@/lib/api'
import { Panel, Button, Badge, ErrorState, EmptyState, PageHeader, ProgressBar, Skeleton, Tabs, RingGauge, CountUp, Reveal, masteryTone, cx } from '@/ui'

export default function Roadmap() {
  const plan = useApi<any>('/roadmap/plan')
  const road = useApi<any>('/roadmap/roadmap')
  const srs = useApi<any[]>('/roadmap/srs/due')
  const [mins, setMins] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const run = async (fn: () => Promise<any>) => { setBusy(true); try { await fn(); plan.refetch(); road.refetch(); srs.refetch() } finally { setBusy(false) } }
  const m = mins ?? plan.data?.minutes_per_day ?? 60
  const today = new Date().toISOString().slice(0, 10)

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Plan" title="Roadmap and daily plan" subtitle="Generated from your mastery evidence, role, interview date and time budget. Re-plan after any assessment." />
      <Tabs tabs={[{ id: 'plan', label: 'Daily plan' }, { id: 'road', label: 'Roadmap' }, { id: 'srs', label: 'Spaced repetition' }]}>
        {(tab) => tab === 'plan' ? (
          <div className="grid gap-4 lg:grid-cols-3">
            <Panel hero title="Plan" className="lg:col-span-2" subtitle="Items ranked by what moves your readiness most" actions={<div className="flex items-center gap-3"><span className="hidden text-xs text-ink-mute sm:block">completed in the last 7 days</span><RingGauge value={plan.data?.completion_7d ?? 0} size={52} stroke={6} tone="green"><span className="text-[11px] font-semibold tnum"><CountUp value={plan.data ? Math.round(plan.data.completion_7d * 100) : 0} suffix="%" /></span></RingGauge></div>}>
              {plan.error && <ErrorState message={plan.error} onRetry={plan.refetch} />}
              {!plan.data && !plan.error && <Skeleton className="h-40" />}
              <ul className="space-y-2">{plan.data?.items.map((i: any) => (
                <li key={i.id} className={cx('glass-flat p-3.5 transition-colors hover:bg-white/[0.045]', i.done && 'opacity-60')}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2"><span className={cx('text-sm font-medium', i.done && 'line-through')}>{i.title}</span><Badge>{i.minutes} min</Badge><Badge tone="blue">{i.kind}</Badge>{i.day !== today && <Badge tone="amber">{i.day}</Badge>}</div>
                    <div className="flex items-center gap-1.5">
                      <Link to={`${({ problem: '/coding', design: '/design', topic: '/library', interview: '/interviews' } as any)[i.kind]}?skill=${i.skill_ids[0]}`} className="text-xs text-accent-strong hover:underline">Open</Link>
                      <Button size="sm" variant="ghost" aria-label={i.done ? 'Mark not done' : 'Mark done'} onClick={() => run(() => post(`/roadmap/plan/${i.id}/done`))}><Check className="h-3.5 w-3.5" /></Button>
                      <Button size="sm" variant="ghost" aria-label="Reschedule to tomorrow" onClick={() => run(() => post(`/roadmap/plan/${i.id}/reschedule`))}><CalendarClock className="h-3.5 w-3.5" /></Button>
                    </div>
                  </div>
                  <p className="mt-1 text-xs text-ink-mute">{i.why}</p>
                </li>))}</ul>
              {plan.data?.items.length === 0 && <EmptyState title="Nothing planned" hint="Generate a plan below." />}
            </Panel>
            <Panel title="Adjust time budget" subtitle="The plan fits what you can actually do today">
              <label className="text-xs text-ink-mute">Available today: {m} minutes<input type="range" min={15} max={240} step={15} value={m} onChange={(e) => setMins(+e.target.value)} className="mt-2 w-full accent-[#4F8DFF]" /></label>
              <Button className="mt-3 w-full" variant="primary" loading={busy} onClick={() => run(() => post('/roadmap/plan/regenerate', { minutes_per_day: m }))}><RotateCcw className="h-4 w-4" />Rebuild today's plan</Button>
              <p className="mt-3 text-xs leading-relaxed text-ink-mute">Rebuilding keeps items you already completed, drops unfinished ones, and re-ranks using your latest mastery. Due revision items come first.</p>
            </Panel>
          </div>
        ) : tab === 'road' ? (
          <div className="space-y-4">
            {road.error && <ErrorState message={road.error} onRetry={road.refetch} />}
            {road.data && <p className="text-sm text-ink-soft">{road.data.days_to_interview != null ? `${road.data.days_to_interview} days to your interview` : 'No interview date set'} - roadmap spans {road.data.weeks} weeks - target mastery {Math.round(road.data.target_mastery * 100)}% per skill.</p>}
            <div className="relative grid gap-4 lg:grid-cols-3">
              <div className="pointer-events-none absolute left-[8%] right-[8%] top-[-10px] hidden h-px bg-gradient-to-r from-accent/0 via-accent/60 to-emerald/0 lg:block" aria-hidden />
              {road.data?.phases.map((p: any, i: number) => (
              <Panel key={p.name} className={i === 0 ? 'lg:translate-y-0' : i === 1 ? 'lg:translate-y-3' : 'lg:translate-y-6'} hero={i === 0} title={<span className="flex items-center gap-2.5"><span className="grid h-7 w-7 place-items-center rounded-full bg-gradient-to-br from-accent to-emerald text-xs font-bold text-[#04101F]">{i + 1}</span>{p.name}</span>} subtitle={`${p.weeks} week(s) - ${p.description}`}>
                <ul className="space-y-3">{p.skills.map((s: any) => <li key={s.skill_id}><div className="flex justify-between text-sm"><Link to={`${s.route}?skill=${s.skill_id}`} className="hover:text-accent-strong">{s.title}</Link><span className="text-xs text-ink-mute">{Math.round(s.mastery * 100)}% to {Math.round(s.target * 100)}%</span></div><ProgressBar value={s.mastery / s.target} tone={masteryTone(s.mastery)} label={s.title} /></li>)}{!p.skills.length && <li className="text-xs text-ink-mute">All skills here meet the target.</li>}</ul>
              </Panel>))}</div>
          </div>
        ) : (
          <Panel title="Revision queue" subtitle="SM-2 style: weak concepts return after 1, 3, then growing intervals. Rate recall 0-5 after reviewing.">
            {srs.data?.length ? <ul className="divide-y divide-white/[0.06]">{srs.data.map((i) => <li key={i.skill_id + i.topic} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm"><span>{i.topic} <span className="text-xs text-ink-mute">due {i.due} - interval {i.interval_days}d - ease {i.ease.toFixed(2)}</span></span><span className="flex gap-1">{[1, 3, 5].map((q) => <Button key={q} size="sm" onClick={() => run(() => post('/roadmap/srs/review', { skill_id: i.skill_id, topic: i.topic, quality: q }))}>{q === 1 ? 'Forgot' : q === 3 ? 'Hard' : 'Easy'}</Button>)}</span></li>)}</ul>
              : <EmptyState title="Nothing to revise" hint="Concepts you score below 60 in a mock interview are queued here automatically." />}
          </Panel>
        )}
      </Tabs>
    </div>
  )
}
