import { useState } from 'react'
import { ResponsiveContainer, LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts'
import { Download, FileText, Info } from 'lucide-react'
import { jsPDF } from 'jspdf'
import { useApi } from '@/lib/useApi'
import { api } from '@/lib/api'
import { Panel, Button, Badge, ErrorState, EmptyState, PageHeader, Skeleton, Stat, CountUp, Reveal, palette, tooltipStyle, chartAxis, usePrefersReducedMotion } from '@/ui'
import { lazy, Suspense } from 'react'
import { Orbit, Square } from 'lucide-react'
import Heatmap from '../overview/Heatmap'
const Terrain = lazy(() => import('./Terrain3D'))
function webglOk() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false } }

const tip = tooltipStyle
const ax = chartAxis

export default function Analytics() {
  const [days, setDays] = useState(30)
  const { data, error, refetch } = useApi<any>(`/analytics?days=${days}`)
  if (error) return <ErrorState message={error} onRetry={refetch} />
  if (!data) return <div className="space-y-3"><Skeleton className="h-10 w-48" /><Skeleton className="h-64" /></div>
  const a = data
  const csv = async () => { const r: Response = await api(`/analytics/export.csv?days=${days}`, { raw: true }); const b = await r.blob(); const l = document.createElement('a'); l.href = URL.createObjectURL(b); l.download = `forge-analytics-${days}d.csv`; l.click() }
  const pdf = () => {
    const d = new jsPDF({ unit: 'pt', format: 'a4' }); let y = 50
    const ln = (t: string, s = 10, b = false) => { d.setFont('helvetica', b ? 'bold' : 'normal'); d.setFontSize(s); d.splitTextToSize(t, 500).forEach((x: string) => { if (y > 790) { d.addPage(); y = 50 } d.text(x, 48, y); y += s + 4 }) }
    ln(`FORGE analytics - last ${days} days`, 16, true); y += 6
    ln(`Coverage: ${a.coverage.covered}/${a.coverage.total} skills with evidence. Plan: ${a.plan.done}/${a.plan.total} done.`)
    ln('Insights', 12, true); a.insights.forEach((i: any) => ln(`- ${i.title}: ${i.detail}`)); y += 6
    ln('Topic mastery (%)', 12, true); a.topics.filter((t: any) => t.attempts).forEach((t: any) => ln(`${t.name}: ${t.mastery} (attempts ${t.attempts})`)); y += 6
    ln('Repeated mistakes', 12, true); a.mistakes.forEach((m: any) => ln(`${m.skill}: ${m.tag} x${m.n}`)); y += 6
    ln('Definitions', 12, true); Object.entries(a.explanations).forEach(([k, v]) => ln(`${k}: ${v}`, 9))
    d.save(`forge-analytics-${days}d.pdf`)
  }
  const c = a.comparison
  const delta = c.current.avg != null && c.previous.avg != null ? +(c.current.avg - c.previous.avg).toFixed(1) : null
  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Evidence" title="Analytics" subtitle="Every figure is computed from stored evidence. Hover the info notes for definitions."
        actions={<><select aria-label="Date range" value={days} onChange={(e) => setDays(+e.target.value)} className="rounded-xl border border-white/10 bg-white/[0.05] px-2.5 py-1.5 text-sm text-ink">{[[14, 'Last 14 days'], [30, 'Last 30 days'], [60, 'Last 60 days'], [90, 'Last 90 days'], [365, 'Last year']].map(([v, l]) => <option key={v as number} value={v as number}>{l}</option>)}</select><Button size="sm" onClick={csv}><FileText className="h-3.5 w-3.5" />CSV</Button><Button size="sm" onClick={pdf}><Download className="h-3.5 w-3.5" />PDF</Button></>} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Avg outcome" value={c.current.avg != null ? `${c.current.avg}%` : '-'} hint={delta != null ? `${delta >= 0 ? '+' : ''}${delta} vs previous period` : 'no previous period'} tone="blue" />
        <Stat label="Evidence items" value={c.current.n} hint={`previous: ${c.previous.n}`} tone="green" />
        <Stat label="Minutes practised" value={Math.round(c.current.minutes)} hint={`previous: ${Math.round(c.previous.minutes)}`} />
        <Stat label="Skill coverage" value={`${a.coverage.covered}/${a.coverage.total}`} hint={`Plan done ${a.plan.done}/${a.plan.total}`} tone="amber" />
      </div>
      <Terrain3DPanel />
      <Panel title="Insights from your data">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{a.insights.map((i: any) => <div key={i.title} className="glass-flat p-4"><Badge tone={i.tone}>{i.title}</Badge><p className="mt-2 text-xs text-ink-soft">{i.detail}</p></div>)}</div>
        {!a.insights.length && <EmptyState title="Not enough data yet" hint="Complete a few activities to unlock insights." />}
      </Panel>
      <div className="grid gap-4 lg:grid-cols-2">
        <Chart title="Scores over time" note={a.explanations.scores_over_time}><LineChart data={a.weekly}><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="start" tick={ax} tickFormatter={(x) => x.slice(5)} /><YAxis domain={[0, 100]} tick={ax} width={28} /><Tooltip contentStyle={tip} /><Line dataKey="avg_score" name="Avg outcome %" stroke="#4F8DFF" strokeWidth={2} dot /></LineChart></Chart>
        <Chart title="Mock interview scores" note="Overall score of each finished mock interview."><LineChart data={a.interviews}><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="date" tick={ax} tickFormatter={(x) => x.slice(5)} /><YAxis domain={[0, 100]} tick={ax} width={28} /><Tooltip contentStyle={tip} /><Line dataKey="score" stroke="#2FD8A0" strokeWidth={2} dot /></LineChart></Chart>
        <Chart title="Difficulty progression" note={a.explanations.difficulty_progression}><LineChart data={a.weekly}><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="start" tick={ax} tickFormatter={(x) => x.slice(5)} /><YAxis domain={[1, 3]} tick={ax} width={28} /><Tooltip contentStyle={tip} /><Line dataKey="avg_diff" name="Avg difficulty" stroke="#F5B94A" strokeWidth={2} dot /></LineChart></Chart>
        <Chart title="Time practised (minutes/week)" note={a.explanations.time_practiced}><BarChart data={a.minutes}><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="wk" tick={ax} /><YAxis tick={ax} width={34} /><Tooltip contentStyle={tip} /><Bar dataKey="minutes" fill="#2FD8A0" radius={[3, 3, 0, 0]} /></BarChart></Chart>
        <Chart title="Performance by source" note="Average outcome by where evidence came from (interview, coding, design, quiz, self)."><BarChart data={a.by_source}><CartesianGrid stroke="#161D2C" vertical={false} /><XAxis dataKey="source" tick={ax} /><YAxis domain={[0, 100]} tick={ax} width={28} /><Tooltip contentStyle={tip} /><Bar dataKey="avg_score" name="Avg %" fill="#4F8DFF" radius={[3, 3, 0, 0]} /></BarChart></Chart>
        <Chart title="Topic performance (practised skills)" note={a.explanations.topic_performance} tall><BarChart layout="vertical" data={a.topics.filter((t: any) => t.attempts).slice(0, 14)} margin={{ left: 40 }}><CartesianGrid stroke="#161D2C" horizontal={false} /><XAxis type="number" domain={[0, 100]} tick={ax} /><YAxis type="category" dataKey="name" tick={ax} width={110} /><Tooltip contentStyle={tip} /><Legend /><Bar dataKey="mastery" fill="#4F8DFF" name="Mastery %" radius={[0, 3, 3, 0]} /><Bar dataKey="confidence" fill="#2FD8A044" name="Confidence %" radius={[0, 3, 3, 0]} /></BarChart></Chart>
      </div>
      <Panel title="Repeated mistakes" subtitle={a.explanations.repeated_mistakes}>
        {a.mistakes.length ? <table className="w-full text-left text-sm"><thead className="text-xs text-ink-mute"><tr><th className="py-1 font-medium">Skill</th><th className="font-medium">Mistake</th><th className="font-medium">Count</th></tr></thead><tbody className="divide-y divide-white/[0.06]">{a.mistakes.map((m: any) => <tr key={m.skill_id + m.tag}><td className="py-1.5">{m.skill}</td><td className="text-ink-soft">{m.tag}</td><td>{m.n}</td></tr>)}</tbody></table> : <EmptyState title="No repeated mistakes recorded" />}
      </Panel>
      <Panel title="How these metrics are derived"><dl className="grid gap-3 md:grid-cols-2">{Object.entries(a.explanations).map(([k, v]: any) => <div key={k}><dt className="text-xs font-medium capitalize text-ink">{k.replace(/_/g, ' ')}</dt><dd className="text-xs text-ink-mute">{v}</dd></div>)}</dl></Panel>
    </div>
  )
}
function Chart({ title, note, children, tall }: { title: string; note: string; children: any; tall?: boolean }) {
  return <Panel title={title} subtitle={<span className="flex items-start gap-1"><Info className="mt-0.5 h-3 w-3 shrink-0" />{note}</span>}><div className={tall ? 'h-80' : 'h-56'}><ResponsiveContainer>{children}</ResponsiveContainer></div></Panel>
}

function Terrain3DPanel() {
  const heat = useApi<any>('/dashboard')
  const reduced = usePrefersReducedMotion()
  const [mode, setMode] = useState<'3d' | '2d'>(() => (reduced || !webglOk() ? '2d' : '3d'))
  const data = heat.data?.heatmap as { d: string; n: number; minutes: number }[] | undefined
  return (
    <Panel hero title="Practice terrain" subtitle="Each bar is one day over the last 17 weeks; height = minutes practised (from stored evidence)"
      actions={<div className="flex gap-1 rounded-xl bg-white/[0.05] p-0.5"><Button size="sm" variant={mode === '3d' ? 'secondary' : 'ghost'} aria-pressed={mode === '3d'} onClick={() => setMode('3d')}><Orbit className="h-3.5 w-3.5" />3D</Button><Button size="sm" variant={mode === '2d' ? 'secondary' : 'ghost'} aria-pressed={mode === '2d'} onClick={() => setMode('2d')}><Square className="h-3.5 w-3.5" />2D</Button></div>}>
      {!data ? <Skeleton className="h-64" /> : mode === '3d'
        ? <div className="h-[320px]"><Suspense fallback={<Skeleton className="h-full" />}><Terrain data={data} reducedMotion={reduced} onFail={() => setMode('2d')} /></Suspense></div>
        : <Heatmap data={data} />}
    </Panel>
  )
}
