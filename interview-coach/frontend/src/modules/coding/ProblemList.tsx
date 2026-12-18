import { useMemo, useState } from 'react'
import { Search, CheckCircle2, Circle, CircleDot, Sparkles } from 'lucide-react'
import { Tilt, RingGauge, Panel, Badge, Skeleton, EmptyState, ErrorState, ProgressBar, cx } from '@/ui'
import type { ProblemSummary, Recommendation } from './types'

const SKILL_LABEL: Record<string, string> = { 'ds-arrays': 'Arrays', 'ds-strings': 'Strings', 'ds-hashing': 'Hashing', 'ds-linked-lists': 'Linked lists', 'ds-stacks-queues': 'Stacks & queues', 'ds-trees': 'Trees', 'ds-graphs': 'Graphs',
  'algo-sorting': 'Sorting', 'algo-binary-search': 'Binary search', 'algo-two-pointers': 'Two pointers', 'algo-sliding-window': 'Sliding window', 'algo-recursion-backtracking': 'Recursion & backtracking', 'algo-dp': 'Dynamic programming', 'algo-greedy': 'Greedy', complexity: 'Complexity' }
export const skillLabel = (s: string) => SKILL_LABEL[s] ?? s
const dTone = (d: number) => (d === 1 ? 'green' : d === 2 ? 'amber' : 'red') as 'green' | 'amber' | 'red'

export default function ProblemList({ problems, loading, error, recs, onOpen, skillFilter, onClearSkill }: {
  problems: ProblemSummary[] | null; loading: boolean; error: string | null; recs: Recommendation[] | null; onOpen: (id: string) => void
  skillFilter: string | null; onClearSkill: () => void
}) {
  const [q, setQ] = useState('')
  const [diff, setDiff] = useState(0)
  const [status, setStatus] = useState<'all' | 'todo' | 'solved'>('all')
  const [topic, setTopic] = useState('')
  const topics = useMemo(() => Array.from(new Set((problems ?? []).flatMap((p) => p.skills))).sort(), [problems])
  const shown = useMemo(() => (problems ?? []).filter((p) =>
    (!q || (p.title + ' ' + p.tags.join(' ')).toLowerCase().includes(q.toLowerCase())) && (!diff || p.difficulty === diff) &&
    (status === 'all' || (status === 'solved') === !!p.progress?.solved) && (!topic || p.skills.includes(topic)) && (!skillFilter || p.skills.includes(skillFilter))), [problems, q, diff, status, topic, skillFilter])
  const solved = (problems ?? []).filter((p) => p.progress?.solved).length

  return (
    <div className="space-y-4">
      {problems && problems.length > 0 && (
        <div className="glass glass-hero flex flex-wrap items-center gap-6 p-5">
          <RingGauge value={solved / problems.length} size={84} stroke={8} tone="green"><span className="font-display text-lg font-semibold tnum">{solved}</span></RingGauge>
          <div><div className="eyebrow">Solved</div><div className="font-display text-2xl font-semibold tracking-tight tnum">{solved} <span className="text-base text-ink-mute">of {problems.length}</span></div></div>
          <div className="ml-auto flex flex-wrap gap-3">
            {([1, 2, 3] as const).map((d) => { const all = problems.filter((p) => p.difficulty === d), done = all.filter((p) => p.progress?.solved).length
              return <div key={d} className="glass-flat min-w-[96px] px-3 py-2"><div className="text-[11px] text-ink-mute">{d === 1 ? 'Easy' : d === 2 ? 'Medium' : 'Hard'}</div><div className="font-display text-lg font-semibold tnum">{done}<span className="text-sm text-ink-mute"> / {all.length}</span></div></div> })}
          </div>
        </div>
      )}
      {recs && recs.length > 0 && (
        <Panel title={<span className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-emerald" aria-hidden />Recommended for you</span>} subtitle="Ranked from your mastery, role relevance, prerequisites, recency and repeated mistakes (not random)">
          <div className="grid gap-3 lg:grid-cols-3">
            {recs.map((r) => (
              <Tilt key={r.ref}><button onClick={() => onOpen(r.ref)} className="glass-flat h-full w-full p-4 text-left transition-colors hover:border-accent hover:shadow-lift">
                <div className="flex items-center justify-between gap-2"><span className="font-medium">{r.problem.title}</span><Badge tone={dTone(r.problem.difficulty)}>{r.problem.difficulty_label}</Badge></div>
                <p className="mt-1.5 text-xs leading-relaxed text-ink-soft">{r.why}</p>
              </button></Tilt>
            ))}
          </div>
        </Panel>
      )}
      <Panel title="Problem bank" subtitle={problems ? `${problems.length} original problems | ${solved} solved` : undefined}
        actions={problems ? <div className="hidden w-40 sm:block"><ProgressBar value={problems.length ? solved / problems.length : 0} tone="green" label="Solved problems" /></div> : undefined}>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <label className="relative min-w-[200px] flex-1"><span className="sr-only">Search problems</span><Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-ink-mute" aria-hidden />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search title or tag" className="w-full rounded-md border border-line bg-surface-2 py-2 pl-8 pr-2 text-sm outline-none focus:border-accent" /></label>
          <select aria-label="Difficulty" value={diff} onChange={(e) => setDiff(+e.target.value)} className="rounded-md border border-line bg-surface-2 px-2 py-2 text-sm"><option value={0}>All levels</option><option value={1}>Easy</option><option value={2}>Medium</option><option value={3}>Hard</option></select>
          <select aria-label="Topic" value={topic} onChange={(e) => setTopic(e.target.value)} className="rounded-md border border-line bg-surface-2 px-2 py-2 text-sm"><option value="">All topics</option>{topics.map((t) => <option key={t} value={t}>{skillLabel(t)}</option>)}</select>
          <select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value as any)} className="rounded-md border border-line bg-surface-2 px-2 py-2 text-sm"><option value="all">Any status</option><option value="todo">Not solved</option><option value="solved">Solved</option></select>
        </div>
        {skillFilter && <div className="mb-3 flex items-center gap-2 text-sm"><Badge tone="blue">Targeted practice: {skillLabel(skillFilter)}</Badge><button className="text-xs text-ink-mute underline" onClick={onClearSkill}>clear</button></div>}
        {error && <ErrorState message={error} />}
        {loading && <div className="space-y-2">{[0, 1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-11" />)}</div>}
        {!loading && !error && shown.length === 0 && <EmptyState title="No problems match" hint="Clear a filter to see more." />}
        <ul className="divide-y divide-line">
          {shown.map((p) => (
            <li key={p.id}>
              <button onClick={() => onOpen(p.id)} className="flex w-full items-center gap-3 px-1 py-2.5 text-left hover:bg-surface-2/60">
                {p.progress?.solved ? <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald" aria-label="solved" /> : p.progress?.attempts ? <CircleDot className="h-4 w-4 shrink-0 text-warn" aria-label="attempted" /> : <Circle className="h-4 w-4 shrink-0 text-ink-mute" aria-label="not started" />}
                <span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">{p.title}</span><span className="block truncate text-xs text-ink-mute">{p.skills.map(skillLabel).join(' | ')}</span></span>
                <span className="hidden gap-1 md:flex">{p.tags.slice(0, 3).map((t) => <Badge key={t}>{t}</Badge>)}</span>
                <Badge tone={dTone(p.difficulty)}>{p.difficulty_label}</Badge>
              </button>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  )
}

