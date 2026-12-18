import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Mic, MicOff, Volume2, Send, Flag, Download, Printer, FileText } from 'lucide-react'
import { api, post, useProfile } from '@/lib/api'
import { useApi } from '@/lib/useApi'
import { RingGauge, Panel, Button, Badge, ErrorState, EmptyState, PageHeader, ProgressBar, Skeleton, masteryTone, cx } from '@/ui'
import { jsPDF } from 'jspdf'
import { OrbCard } from './OrbCard'

const DIM_LABEL: Record<string, string> = { technical_correctness: 'Technical correctness', completeness: 'Completeness', conceptual_understanding: 'Conceptual understanding', problem_solving: 'Problem solving', clarity: 'Clarity', edge_cases: 'Edge cases', trade_offs: 'Trade-offs', structure: 'Structure', relevance: 'Relevance', situation: 'Situation', task: 'Task', action: 'Action', result: 'Result', specificity: 'Specificity', reflection: 'Reflection' }
const SR: any = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition

export default function Interviews() {
  const [sp] = useSearchParams()
  const opts = useApi<any>('/interviews/options')
  const past = useApi<any[]>('/interviews')
  const [cfg, setCfg] = useState({ type: 'technical', difficulty: 'adaptive', duration_min: 20 })
  const [st, setSt] = useState<any>(null)
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [ans, setAns] = useState('')
  const [feedback, setFeedback] = useState<any>(null)
  const [events, setEvents] = useState<any[]>([])
  const [listening, setListening] = useState(false)
  const recRef = useRef<any>(null)
  const [tts, setTts] = useState(false)
  const profileId = useProfile((s) => s.profileId)

  useEffect(() => { const ty = sp.get('type'); if (ty && ['resume', 'project', 'technical', 'dsa', 'behavioral', 'hr', 'system-design', 'mixed', 'role-specific'].includes(ty)) setCfg((c) => ({ ...c, type: ty })); const t = sp.get('skill'); if (t === 'behavioral' || t === 'communication') setCfg((c) => ({ ...c, type: 'behavioral' })); else if (t === 'system-design') setCfg((c) => ({ ...c, type: 'system-design' })); else if (t === 'projects') setCfg((c) => ({ ...c, type: 'project' })) }, [])
  const loadEvents = (run: string) => api<any[]>(`/activity/events?run_id=${run}`).then(setEvents).catch(() => {})
  const speak = (t: string) => { if (tts && 'speechSynthesis' in window) { window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(t)) } }

  const start = async () => {
    setBusy(true); setErr(null); setFeedback(null); setAns('')
    try { const r = await post('/interviews/start', cfg); setSt(r); loadEvents(r.run_id); r.question && speak(r.question.question) } catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  const submit = async () => {
    if (!ans.trim() || !st) return
    setBusy(true); setErr(null)
    try { const r = await post(`/interviews/${st.session_id}/answer`, { answer: ans }); setFeedback(r.last_evaluation); setSt(r); setAns(''); loadEvents(r.run_id); past.refetch(); r.question && speak(r.question.question) } catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  const finish = async () => { setBusy(true); try { const r = await post(`/interviews/${st.session_id}/finish`); setSt(r); loadEvents(r.run_id); past.refetch() } catch (e: any) { setErr(e.message) } finally { setBusy(false) } }
  const toggleMic = () => {
    if (!SR) return
    if (listening) { recRef.current?.stop(); return }
    const r = new SR(); r.continuous = true; r.interimResults = false; r.lang = 'en-US'
    r.onresult = (e: any) => { let t = ''; for (let i = e.resultIndex; i < e.results.length; i++) t += e.results[i][0].transcript; setAns((a) => (a ? a + ' ' : '') + t.trim()) }
    r.onend = () => setListening(false); r.onerror = () => setListening(false)
    recRef.current = r; r.start(); setListening(true)
  }
  const openPast = async (id: string) => { try { const r = await api(`/interviews/${id}`); setSt(r); setFeedback(null); loadEvents(r.run_id) } catch (e: any) { setErr(e.message) } }

  if (st?.status === 'finished' && st.report) return <ReportView rep={st.report} sid={st.session_id} events={events} onNew={() => { setSt(null); setFeedback(null) }} pid={profileId!} />

  if (!st) return (
    <div className="space-y-5">
      <PageHeader title="Mock Interviews" eyebrow="Practice" subtitle="A LangGraph interviewer asks one question at a time, probes weak answers, adapts difficulty and updates your mastery." />
      {err && <ErrorState message={err} />}
      <div className="grid gap-4 lg:grid-cols-3">
        <Panel hero glow title="Configure session" className="lg:col-span-2">
          {!opts.data ? <Skeleton className="h-40" /> : <div className="space-y-4">
            <div><div className="mb-2 text-xs text-ink-mute">Interview type</div><div className="grid gap-2 sm:grid-cols-3">{opts.data.types.map((t: any) => <button key={t.id} onClick={() => setCfg({ ...cfg, type: t.id })} aria-pressed={cfg.type === t.id} className={cx('rounded-xl border px-3.5 py-3 text-left text-sm transition-all', cfg.type === t.id ? 'border-accent bg-accent-soft text-ink shadow-glow' : 'glass-flat text-ink-soft hover:border-line-strong hover:text-ink')}>{t.label}</button>)}</div></div>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="text-xs text-ink-mute">Difficulty<select className="mt-1 w-full rounded-lg border border-line bg-surface-0 px-3 py-2 text-sm text-ink" value={cfg.difficulty} onChange={(e) => setCfg({ ...cfg, difficulty: e.target.value })}>{opts.data.difficulties.map((d: string) => <option key={d}>{d}</option>)}</select></label>
              <label className="text-xs text-ink-mute">Duration<select className="mt-1 w-full rounded-lg border border-line bg-surface-0 px-3 py-2 text-sm text-ink" value={cfg.duration_min} onChange={(e) => setCfg({ ...cfg, duration_min: +e.target.value })}>{opts.data.durations.map((d: number) => <option key={d} value={d}>{d} minutes</option>)}</select></label>
            </div>
            <label className="flex items-center gap-2 text-xs text-ink-soft"><input type="checkbox" checked={tts} onChange={(e) => setTts(e.target.checked)} disabled={!('speechSynthesis' in window)} />Read questions aloud (browser speech synthesis)</label>
            <Button variant="primary" loading={busy} onClick={start}>Begin interview</Button>
          </div>}
        </Panel>
        <Panel title="How it works">
          <ul className="space-y-2 text-xs leading-relaxed text-ink-soft">
            <li>Topics are chosen from your weakest, role-relevant skills.</li>
            <li>Follow-ups probe incomplete answers; adaptive mode raises or lowers difficulty from your scores.</li>
            <li>Offline mode scores with a transparent concept-coverage rubric, clearly labelled. It is weaker than an LLM judge.</li>
            <li>No face, voice or emotion analysis is performed. Voice input only converts speech to text in your browser.</li>
          </ul>
        </Panel>
      </div>
      <Panel title="Past sessions">
        {past.data?.length ? <ul className="divide-y divide-line text-sm">{past.data.slice(0, 8).map((s) => <li key={s.id}><button className="flex w-full items-center justify-between py-2 text-left hover:text-accent-strong" onClick={() => openPast(s.id)}><span className="capitalize">{s.type} - {s.created_at.slice(0, 10)}</span><span className="flex items-center gap-2">{s.is_demo ? <Badge tone="amber">demo</Badge> : null}<Badge tone={s.status === 'finished' ? 'green' : 'blue'}>{s.status}</Badge><span className="w-10 text-right text-ink-soft">{s.score ?? '-'}</span></span></button></li>)}</ul> : <EmptyState title="No sessions yet" />}
      </Panel>
    </div>
  )

  const q = st.question
  return (
    <div className="space-y-4">
      <PageHeader title={`${st.session_type} interview`} subtitle={`Question ${st.question_number} of about ${st.planned_total} - difficulty ${st.current_difficulty}/3 (${st.difficulty_mode})`}
        actions={<Button variant="danger" size="sm" onClick={finish} loading={busy}><Flag className="h-3.5 w-3.5" />End and get report</Button>} />
      {err && <ErrorState message={err} />}
      <div className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          {feedback && <FeedbackCard fb={feedback} decision={st.decision} />}
          {q && <Panel title={<span className="flex items-center gap-2">{q.is_followup ? <Badge tone="amber">Follow-up</Badge> : <Badge tone="blue">Question {st.question_number}</Badge>}<span className="text-ink-mute">{q.topic}</span></span>} actions={'speechSynthesis' in window ? <Button size="sm" variant="ghost" onClick={() => { window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(q.question)) }} aria-label="Read question aloud"><Volume2 className="h-3.5 w-3.5" /></Button> : undefined}>
            <p className="text-base leading-relaxed">{q.question}</p>
            {q.star && <p className="mt-2 text-xs text-ink-mute">Tip: describe the Situation, your Task, the Actions you took, the Result, and what you learned.</p>}
            <textarea aria-label="Your answer" value={ans} onChange={(e) => setAns(e.target.value)} rows={8} placeholder="Type your answer. Explain your reasoning, not just the conclusion." onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') submit() }}
              className="mt-4 w-full resize-y rounded-lg border border-line bg-surface-0 p-3 text-sm leading-relaxed outline-none focus:border-accent" />
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs text-ink-mute"><span>{ans.trim() ? ans.trim().split(/\s+/).length : 0} words</span>{SR ? <Button size="sm" variant={listening ? 'danger' : 'secondary'} onClick={toggleMic}>{listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}{listening ? 'Stop dictation' : 'Dictate'}</Button> : <span>Voice input unavailable in this browser</span>}</div>
              <Button variant="primary" onClick={submit} loading={busy} disabled={!ans.trim()}><Send className="h-4 w-4" />Submit answer</Button>
            </div>
          </Panel>}
        </div>
        <div className="space-y-4"><OrbCard thinking={busy} /><AgentTrace events={events} /></div>
      </div>
    </div>
  )
}

function FeedbackCard({ fb, decision }: { fb: any; decision: string }) {
  return (
    <Panel title="Feedback on your last answer" subtitle={fb.label} actions={<Badge tone={fb.score >= 70 ? 'green' : fb.score >= 45 ? 'amber' : 'red'}>{Math.round(fb.score)}/100</Badge>}>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2">{Object.entries(fb.dimensions || {}).map(([k, v]: any) => <div key={k}><div className="flex justify-between text-xs"><span className="text-ink-soft">{DIM_LABEL[k] || k}</span><span className="text-ink-mute">{Math.round(v * 100)}</span></div><ProgressBar value={v} tone={masteryTone(v)} label={k} /></div>)}</div>
        <div className="space-y-3 text-sm">
          <List title="Strengths" items={fb.strengths} tone="text-emerald-strong" /><List title="Mistakes / gaps" items={fb.mistakes} tone="text-danger" /><List title="Missing concepts" items={fb.missing_concepts} tone="text-warn" />
        </div>
      </div>
      <details className="mt-3 text-sm"><summary className="cursor-pointer text-accent-strong">Improved answer outline and practice</summary>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-ink-soft">{(fb.improved_outline || []).map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
        <p className="mt-2 text-xs text-ink-mute">Practice: {fb.practice_exercise}</p></details>
      <p className="mt-3 text-xs text-ink-mute">Evaluator: {fb.evaluator}. Interviewer decision: {decision === 'followup' ? 'asking a follow-up' : decision === 'next' ? 'moving to the next question' : decision}.</p>
    </Panel>
  )
}
const List = ({ title, items, tone }: { title: string; items?: string[]; tone: string }) => !items?.length ? null : <div><div className={cx('text-xs font-medium', tone)}>{title}</div><ul className="list-disc pl-5 text-xs text-ink-soft">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></div>

export function AgentTrace({ events }: { events: any[] }) {
  return (
    <Panel title="Agent trace" subtitle="Real events from the LangGraph run" pad={false}>
      <ol className="max-h-[520px] divide-y divide-line overflow-y-auto text-xs">
        {events.map((e) => <li key={e.id} className="px-4 py-2.5"><div className="flex items-center justify-between gap-2"><span className="font-medium text-ink">{e.agent.replace('interview-agent:', '')}</span><span className="text-ink-mute">{e.duration_ms} ms</span></div><div className="text-ink-soft">{e.summary}</div><div className="mt-0.5 text-ink-mute">tool: {e.tool} - <span className={e.status === 'error' ? 'text-danger' : 'text-emerald-strong'}>{e.status}</span></div></li>)}
        {!events.length && <li className="px-4 py-6 text-center text-ink-mute">Waiting for events</li>}
      </ol>
    </Panel>
  )
}

function ReportView({ rep, sid, events, onNew, pid }: { rep: any; sid: string; events: any[]; onNew: () => void; pid: string }) {
  const dlMd = async () => { const r: Response = await api(`/interviews/${sid}/report.md`, { raw: true }); const b = await r.blob(); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `interview-report-${sid}.md`; a.click() }
  const dlPdf = () => {
    const doc = new jsPDF({ unit: 'pt', format: 'a4' }); let y = 48; const W = 500
    const line = (t: string, size = 10, bold = false) => { doc.setFont('helvetica', bold ? 'bold' : 'normal'); doc.setFontSize(size); doc.splitTextToSize(t, W).forEach((l: string) => { if (y > 790) { doc.addPage(); y = 48 } doc.text(l, 48, y); y += size + 4 }) }
    line(`Interview report - ${rep.type}`, 16, true); line(`Overall score: ${rep.overall_score}/100`, 12, true); line(rep.summary); line(rep.evaluator_note, 8); y += 6
    line('Skill scores', 12, true); Object.entries(rep.skill_scores).forEach(([k, v]) => line(`${k}: ${v}`)); y += 6
    line('Improvement priorities', 12, true); rep.improvement_priorities.forEach((x: string) => line('- ' + x)); y += 6
    rep.questions.forEach((q: any, i: number) => { line(`${i + 1}. ${q.question}${q.is_followup ? ' (follow-up)' : ''}  [${q.score}/100]`, 10, true); line('Answer: ' + q.answer); if (q.missing_concepts.length) line('Missing: ' + q.missing_concepts.join('; ')); line('Outline: ' + q.improved_outline.join(' | ')); y += 4 })
    line('Suggested next session: ' + rep.suggested_next_session, 10, true)
    doc.save(`interview-report-${sid}.pdf`)
  }
  return (
    <div className="space-y-4">
      <PageHeader title="Interview report" subtitle={`${rep.type} - ${rep.primary_questions} questions, ${rep.follow_ups} follow-ups`} actions={<><Button size="sm" onClick={dlMd}><FileText className="h-3.5 w-3.5" />Markdown</Button><Button size="sm" onClick={dlPdf}><Download className="h-3.5 w-3.5" />PDF</Button><Button size="sm" onClick={() => window.print()}><Printer className="h-3.5 w-3.5" />Print</Button><Button size="sm" variant="primary" onClick={onNew}>New interview</Button></>} />
      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Overall" hero glow><div className="flex items-center gap-5"><RingGauge value={rep.overall_score / 100} size={112} stroke={10} tone={masteryTone(rep.overall_score / 100)}><span className="font-display text-3xl font-semibold tnum">{Math.round(rep.overall_score)}</span></RingGauge><div className="text-xs text-ink-mute">out of 100</div></div><p className="mt-3 text-sm text-ink-soft">{rep.summary}</p><p className="mt-2 text-xs text-ink-mute">{rep.evaluator_note}</p></Panel>
        <Panel title="Skill scores">{Object.entries(rep.skill_scores).map(([k, v]: any) => <div key={k} className="mb-2"><div className="flex justify-between text-xs"><span>{k}</span><span className="text-ink-mute">{v}</span></div><ProgressBar value={v / 100} tone={masteryTone(v / 100)} label={k} /></div>)}</Panel>
        <Panel title="Improvement priorities"><ul className="list-disc space-y-1 pl-5 text-sm text-ink-soft">{rep.improvement_priorities.map((x: string) => <li key={x}>{x}</li>)}{!rep.improvement_priorities.length && <li>No major gaps detected in the concepts checked.</li>}</ul><p className="mt-3 text-xs text-ink-mute">Next: {rep.suggested_next_session}</p></Panel>
      </div>
      {rep.next_recommendations && <Panel title="Updated recommendations after this session">{rep.next_recommendations.map((r: any) => <p key={r.skill_id} className="mb-2 text-sm text-ink-soft"><b className="text-ink">{r.title}:</b> {r.why}</p>)}</Panel>}
      <Panel title="Question by question">
        <div className="space-y-4">{rep.questions.map((q: any, i: number) => (
          <details key={i} className="rounded-lg border border-line bg-surface-2 p-3" open={i === 0}><summary className="cursor-pointer text-sm"><span className="font-medium">{q.question}</span> <Badge tone={q.score >= 70 ? 'green' : q.score >= 45 ? 'amber' : 'red'}>{q.score}</Badge>{q.is_followup && <Badge className="ml-1">follow-up</Badge>}</summary>
            <p className="mt-2 whitespace-pre-wrap text-xs text-ink-soft"><b>Your answer:</b> {q.answer || '(none)'}</p>
            <div className="mt-2 grid gap-3 md:grid-cols-3"><List title="Strengths" items={q.strengths} tone="text-emerald-strong" /><List title="Mistakes" items={q.mistakes} tone="text-danger" /><List title="Missing" items={q.missing_concepts} tone="text-warn" /></div>
            <List title="Improved outline" items={q.improved_outline} tone="text-accent-strong" /></details>))}</div>
      </Panel>
      <AgentTrace events={events} />
    </div>
  )
}


