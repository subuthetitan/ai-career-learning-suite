import { AlertOctagon, AlertTriangle, CheckCircle2, Info, MessageCircleQuestion, Plus } from 'lucide-react'
import { Badge, Panel, ProgressBar, cx } from '@/ui'

export interface Finding { check_id: string; dimension: string; severity: 'critical' | 'major' | 'minor'; message: string; fix: string | null }
export interface Evaluation {
  overall: number; overall_capped_by_critical: boolean
  dimensions: { id: string; name: string; score: number | null; checks_passed: number; checks_total: number }[]
  findings: Finding[]; strengths: string[]; improvements: string[]; followup_questions: string[]
  reference_overlay: { missing_types: string[]; notes: string }
  estimates: { steps: string[]; peak_qps: number }
  ai_feedback: { mode: 'live' | 'offline'; label: string; summary: string; reasoning_strengths: string[]; reasoning_gaps: string[]; interviewer_questions: string[] }
  mastery?: { skill_id: string; score: number; confidence: number }
  method: string; checks_run: number
}

const tone = (s: number) => (s >= 7.5 ? 'green' : s >= 5 ? 'blue' : s >= 3 ? 'amber' : 'red') as 'green' | 'blue' | 'amber' | 'red'

function Ring({ value }: { value: number }) {
  const r = 34, c = 2 * Math.PI * r
  const col = value >= 75 ? '#34D3A0' : value >= 50 ? '#5B9BFF' : value >= 30 ? '#F2B84B' : '#F0707A'
  return (
    <svg viewBox="0 0 84 84" className="h-24 w-24 shrink-0" role="img" aria-label={`Overall score ${Math.round(value)} out of 100`}>
      <circle cx="42" cy="42" r={r} fill="none" stroke="#222A36" strokeWidth="7" />
      <circle cx="42" cy="42" r={r} fill="none" stroke={col} strokeWidth="7" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - value / 100)} transform="rotate(-90 42 42)" />
      <text x="42" y="46" textAnchor="middle" className="fill-ink" style={{ fontSize: 20, fontWeight: 600 }}>{Math.round(value)}</text>
    </svg>
  )
}

const SEV = {
  critical: { icon: AlertOctagon, cls: 'text-danger', badge: 'red' as const },
  major: { icon: AlertTriangle, cls: 'text-warn', badge: 'amber' as const },
  minor: { icon: Info, cls: 'text-accent-strong', badge: 'blue' as const },
}

export function Results({ ev, onAddMissing }: { ev: Evaluation; onAddMissing: () => void }) {
  const ai = ev.ai_feedback
  return (
    <div className="space-y-4" aria-live="polite">
      <Panel>
        <div className="flex items-center gap-4">
          <Ring value={ev.overall} />
          <div className="min-w-0">
            <div className="text-sm font-semibold">Design score</div>
            <p className="text-xs text-ink-mute">{ev.checks_run} deterministic checks, scaled to this scenario. Not a prediction of an interview result.</p>
            {ev.overall_capped_by_critical && <p className="mt-1 text-xs text-danger">Capped at 40: a critical structural problem remains.</p>}
            {ev.mastery && <p className="mt-1 text-xs text-emerald-strong">System design mastery updated to {Math.round(ev.mastery.score * 100)}%.</p>}
          </div>
        </div>
      </Panel>

      <Panel title="Dimensions" subtitle="Each is the share of weighted checks passed in that area">
        <ul className="space-y-2.5">
          {ev.dimensions.map((d) => (
            <li key={d.id}>
              <div className="mb-1 flex items-baseline justify-between text-xs"><span className="text-ink-soft">{d.name}</span><span className="tabular-nums text-ink-mute">{d.score === null ? 'n/a' : `${d.score}/10`} <span className="text-[10px]">({d.checks_passed}/{d.checks_total})</span></span></div>
              <ProgressBar value={(d.score ?? 0) / 10} tone={d.score === null ? 'blue' : tone(d.score)} label={d.name} />
            </li>
          ))}
        </ul>
      </Panel>

      <Panel title={`Findings (${ev.findings.length})`} subtitle="From named checks, most severe first">
        {ev.findings.length === 0 ? <p className="flex items-center gap-2 text-sm text-emerald-strong"><CheckCircle2 className="h-4 w-4" aria-hidden />No structural findings.</p> : (
          <ul className="space-y-3">
            {ev.findings.map((f) => { const S = SEV[f.severity]; return (
              <li key={f.check_id} className="flex gap-2.5">
                <S.icon className={cx('mt-0.5 h-4 w-4 shrink-0', S.cls)} aria-hidden />
                <div className="min-w-0 text-sm"><div className="flex flex-wrap items-center gap-1.5"><Badge tone={S.badge}>{f.severity}</Badge><span className="text-[11px] text-ink-mute">{f.dimension.replace('_', ' ')}</span></div>
                  <p className="mt-1 text-ink-soft">{f.message}</p>
                  {f.fix && <p className="mt-0.5 text-xs text-ink-mute"><span className="font-medium text-ink-soft">Fix: </span>{f.fix}</p>}</div>
              </li>) })}
          </ul>
        )}
        {ev.reference_overlay.missing_types.length > 0 && (
          <div className="mt-4 rounded-lg border border-line bg-surface-2 p-3 text-xs text-ink-soft">
            The reference design also uses: {ev.reference_overlay.missing_types.map((t) => t.replace('_', ' ')).join(', ')}. This is a comparison, not a requirement; small designs can be correct without all of them.
            <div className="mt-2"><button onClick={onAddMissing} className="inline-flex items-center gap-1 rounded-md border border-line bg-surface-3 px-2 py-1 text-xs hover:bg-line-strong"><Plus className="h-3 w-3" aria-hidden />Show them as ghost nodes on the canvas</button></div>
          </div>
        )}
      </Panel>

      {ev.strengths.length > 0 && <Panel title="What works"><ul className="list-disc space-y-1 pl-5 text-sm text-ink-soft">{ev.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul></Panel>}

      <Panel title="Written feedback" subtitle={ai.label} actions={<Badge tone={ai.mode === 'live' ? 'green' : 'amber'}>{ai.mode === 'live' ? 'Live AI' : 'Offline / simulated'}</Badge>}>
        <p className="text-sm text-ink-soft">{ai.summary}</p>
        {ai.reasoning_gaps.length > 0 && <><div className="mt-3 text-xs font-semibold uppercase tracking-wider text-ink-mute">Gaps</div><ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-ink-soft">{ai.reasoning_gaps.map((s, i) => <li key={i}>{s}</li>)}</ul></>}
      </Panel>

      <Panel title="Follow-up interview questions" subtitle="Be ready to answer these aloud">
        <ol className="space-y-2">{(ai.interviewer_questions.length ? ai.interviewer_questions : ev.followup_questions).map((q, i) => (
          <li key={i} className="flex gap-2 text-sm text-ink-soft"><MessageCircleQuestion className="mt-0.5 h-4 w-4 shrink-0 text-accent-strong" aria-hidden />{q}</li>))}</ol>
      </Panel>
      <p className="px-1 text-[11px] text-ink-mute">Method: {ev.method}</p>
    </div>
  )
}
