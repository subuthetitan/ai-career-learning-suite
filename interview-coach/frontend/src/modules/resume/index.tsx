import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileUp, Mic, Pencil, Plus, ShieldCheck, Sparkles, Trash2, X } from 'lucide-react'
import { Tilt, Badge, Button, EmptyState, ErrorState, PageHeader, Panel, Skeleton, Tabs, cx } from '@/ui'
import { api, post, ApiError } from '@/lib/api'
import { useApi } from '@/lib/useApi'

interface Project { id?: string; name: string; description: string; technologies: string[]; responsibilities: string; challenges: string; results: string }
interface Experience { title: string; period: string; details: string; technologies: string[] }
interface Saved { languages: string[]; technologies: string[]; experience: Experience[]; education: string[]; projects: Project[]; updated_at: string | null }
interface Parsed { languages: string[]; technologies: string[]; projects: Project[]; experience: Experience[]; education: string[]; confidence_note: string }
interface Question { id: string; type: string; question: string; category: string; skill_ids: string[]; difficulty: number; intent: string; project: string }

const emptyProject = (): Project => ({ name: '', description: '', technologies: [], responsibilities: '', challenges: '', results: '' })
const inputCls = 'w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm placeholder:text-ink-mute focus:border-accent focus:outline-none'

function Chips({ label, items, onChange }: { label: string; items: string[]; onChange: (v: string[]) => void }) {
  const [v, setV] = useState('')
  const add = () => { const t = v.trim(); if (t && !items.includes(t) && items.length < 40) onChange([...items, t]); setV('') }
  return (
    <div>
      <div className="mb-1.5 text-xs font-medium text-ink-soft">{label}</div>
      <div className="flex flex-wrap items-center gap-1.5">
        {items.map((t) => (
          <span key={t} className="inline-flex items-center gap-1 rounded-md border border-line bg-surface-3 py-0.5 pl-2 pr-1 text-xs">
            {t}<button onClick={() => onChange(items.filter((x) => x !== t))} aria-label={`Remove ${t}`} className="rounded p-0.5 text-ink-mute hover:text-danger"><X className="h-3 w-3" /></button>
          </span>
        ))}
        <input value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } }} onBlur={add}
          placeholder="Add and press Enter" aria-label={`Add to ${label}`} className="min-w-[8rem] flex-1 bg-transparent px-1 py-1 text-xs placeholder:text-ink-mute focus:outline-none" />
      </div>
    </div>
  )
}

function ProjectForm({ initial, onSave, onCancel }: { initial: Project; onSave: (p: Project) => Promise<void>; onCancel: () => void }) {
  const [p, setP] = useState(initial)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const set = (k: keyof Project) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setP({ ...p, [k]: e.target.value })
  const submit = async () => {
    if (!p.name.trim()) { setErr('Project name is required'); return }
    setBusy(true); setErr(null)
    try { await onSave(p) } catch (e) { setErr(e instanceof ApiError ? e.message : 'Could not save') } finally { setBusy(false) }
  }
  const L = ({ t, children }: { t: string; children: React.ReactNode }) => <label className="block text-xs font-medium text-ink-soft"><span className="mb-1 block">{t}</span>{children}</label>
  return (
    <div className="space-y-3 rounded-lg border border-line bg-surface-2 p-4">
      <L t="Project name"><input className={inputCls} value={p.name} onChange={set('name')} maxLength={90} /></L>
      <L t="What it does (1-3 sentences)"><textarea className={inputCls} rows={2} value={p.description} onChange={set('description')} maxLength={1500} /></L>
      <Chips label="Technologies" items={p.technologies} onChange={(technologies) => setP({ ...p, technologies })} />
      <L t="Your responsibilities (what you personally built)"><textarea className={inputCls} rows={2} value={p.responsibilities} onChange={set('responsibilities')} maxLength={1200} /></L>
      <L t="Hardest challenge you faced"><textarea className={inputCls} rows={2} value={p.challenges} onChange={set('challenges')} maxLength={1200} /></L>
      <L t="Results (only what you can back up; leave blank if unmeasured)"><input className={inputCls} value={p.results} onChange={set('results')} maxLength={600} /></L>
      <p className="text-xs text-ink-mute">Be accurate: interviewers will ask how you measured any result. Questions are generated only from what you write here.</p>
      {err && <p role="alert" className="text-xs text-danger">{err}</p>}
      <div className="flex gap-2"><Button variant="primary" loading={busy} onClick={submit}>Save project</Button><Button variant="ghost" onClick={onCancel}>Cancel</Button></div>
    </div>
  )
}

function ConsentDialog({ text, onClose, onResult }: { text: string; onClose: () => void; onResult: (s: Parsed) => void }) {
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { ref.current?.focus() }, [])
  const send = async () => {
    setBusy(true); setErr(null)
    try { const r = await post('/resume/refine', { consent: true, text }); onResult({ ...r.suggestions, experience: [], education: [], confidence_note: '' }); onClose() }
    catch (e) { setErr(e instanceof ApiError ? e.message : 'Failed') } finally { setBusy(false) }
  }
  return (
    <div role="dialog" aria-modal="true" aria-labelledby="consent-title" className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" onKeyDown={(e) => e.key === 'Escape' && onClose()}>
      <div ref={ref} tabIndex={-1} className="glass glass-hero flex max-h-[90vh] w-full max-w-2xl flex-col shadow-lift focus:outline-none">
        <header className="border-b border-line px-5 py-4"><h2 id="consent-title" className="text-base font-semibold">Send this text to your AI provider?</h2>
          <p className="mt-1 text-xs text-ink-mute">Exactly the text below will be sent to the configured provider to improve extraction. Nothing else is sent. Contact details are not extracted, but they may appear in this text: edit it before sending.</p></header>
        <div className="min-h-0 flex-1 overflow-y-auto p-5"><pre className="whitespace-pre-wrap break-words rounded-lg border border-line bg-surface-0 p-3 font-mono text-xs text-ink-soft">{text}</pre></div>
        {err && <p role="alert" className="px-5 text-xs text-danger">{err}</p>}
        <footer className="flex justify-end gap-2 border-t border-line px-5 py-3"><Button variant="ghost" onClick={onClose}>Cancel, keep it local</Button><Button variant="primary" loading={busy} onClick={send}>I consent, send it</Button></footer>
      </div>
    </div>
  )
}

function ImportTab({ saved, onSaved }: { saved: Saved; onSaved: () => void }) {
  const [text, setText] = useState('')
  const [parsed, setParsed] = useState<Parsed | null>(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [consent, setConsent] = useState(false)
  const [over, setOver] = useState(false)
  const [pick, setPick] = useState<Record<number, boolean>>({})
  const fileRef = useRef<HTMLInputElement>(null)
  const { data: rs } = useApi<{ available: boolean; provider: string | null; explain: string }>('/resume/refine/status')

  const onParsed = (r: { parsed: Parsed; text: string }) => { setParsed(r.parsed); setText(r.text); setPick(Object.fromEntries(r.parsed.projects.map((_, i) => [i, true]))) }
  const upload = async (f: File) => {
    setBusy(true); setErr(null)
    try { const fd = new FormData(); fd.append('file', f); onParsed(await api('/resume/parse', { method: 'POST', body: fd })) }
    catch (e) { setErr(e instanceof ApiError ? e.message : 'Upload failed') } finally { setBusy(false); if (fileRef.current) fileRef.current.value = '' }
  }
  const parseText = async () => {
    setBusy(true); setErr(null)
    try { onParsed(await post('/resume/parse-text', { text })) } catch (e) { setErr(e instanceof ApiError ? e.message : 'Parse failed') } finally { setBusy(false) }
  }
  const approve = async () => {
    if (!parsed) return
    setSaving(true); setErr(null)
    try {
      await api('/resume/profile', { method: 'PUT', body: { languages: parsed.languages, technologies: parsed.technologies, experience: parsed.experience, education: parsed.education } })
      for (const [i, p] of parsed.projects.entries()) if (pick[i] && p.name.trim()) await post('/resume/projects', { ...p, name: p.name.slice(0, 90) })
      setParsed(null); setText(''); onSaved()
    } catch (e) { setErr(e instanceof ApiError ? e.message : 'Save failed') } finally { setSaving(false) }
  }

  return (
    <div className="space-y-5">
      <Panel title="1. Import (optional)" subtitle="Everything works without a resume: you can add projects by hand in the Projects tab.">
        <div className="grid gap-4 md:grid-cols-2">
          <div className={cx("space-y-2 rounded-2xl border border-dashed p-5 transition-colors", over ? "border-accent bg-accent-soft" : "border-line-strong bg-surface-0/50")} onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files?.[0]; if (f && !busy) upload(f) }}>
            <FileUp className="h-6 w-6 text-accent" aria-hidden />
            <div className="text-sm font-medium">Upload a PDF <span className="font-normal text-ink-mute">(drop it here or choose a file)</span></div>
            <p className="text-xs text-ink-mute">Max 5 MB, up to 8 pages, text-based PDFs only. The file is read in memory and discarded; only fields you approve are stored.</p>
            <input ref={fileRef} type="file" accept="application/pdf,.pdf" className="sr-only" id="pdf" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
            <label htmlFor="pdf" className={cx('inline-flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-surface-3 px-3.5 py-2 text-sm hover:bg-line-strong focus-within:outline focus-within:outline-2', busy && 'pointer-events-none opacity-50')}><FileUp className="h-4 w-4" aria-hidden />Choose PDF</label>
          </div>
          <div className="space-y-2">
            <label htmlFor="rtext" className="text-sm font-medium">...or paste resume text</label>
            <textarea id="rtext" className={inputCls} rows={5} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste the text of your resume here" />
            <Button onClick={parseText} loading={busy} disabled={text.trim().length < 30}>Extract fields</Button>
          </div>
        </div>
        {err && <div className="mt-3"><ErrorState message={err} /></div>}
      </Panel>

      {parsed && (
        <Panel title="2. Review and edit" subtitle="Deterministic extraction (no AI). It is approximate: correct anything wrong. Nothing is saved until you approve."
          actions={<>
            <Button size="sm" onClick={() => setConsent(true)} disabled={!rs?.available} title={rs?.available ? '' : 'Offline mode: no AI provider configured'}><Sparkles className="h-3.5 w-3.5" aria-hidden />Refine with AI</Button>
          </>}>
          {!rs?.available && <p className="mb-3 text-xs text-ink-mute"><Badge tone="amber">Offline</Badge> AI refinement is disabled because no AI provider is configured. The heuristic result below is what you get offline.</p>}
          <div className="space-y-4">
            <Chips label="Programming languages" items={parsed.languages} onChange={(languages) => setParsed({ ...parsed, languages })} />
            <Chips label="Technologies and tools" items={parsed.technologies} onChange={(technologies) => setParsed({ ...parsed, technologies })} />
            <div>
              <div className="mb-1.5 text-xs font-medium text-ink-soft">Projects found ({parsed.projects.length})</div>
              {parsed.projects.length === 0 && <p className="text-xs text-ink-mute">No projects detected. Add them in the Projects tab.</p>}
              <ul className="space-y-2">
                {parsed.projects.map((p, i) => (
                  <li key={i} className="rounded-lg border border-line bg-surface-2 p-3">
                    <label className="flex items-start gap-2.5">
                      <input type="checkbox" checked={!!pick[i]} onChange={(e) => setPick({ ...pick, [i]: e.target.checked })} className="mt-1 accent-[#5B9BFF]" aria-label={`Save project ${p.name}`} />
                      <div className="min-w-0 flex-1">
                        <input className={cx(inputCls, 'mb-1.5 py-1')} value={p.name} aria-label="Project name" onChange={(e) => { const projects = [...parsed.projects]; projects[i] = { ...p, name: e.target.value }; setParsed({ ...parsed, projects }) }} />
                        <p className="line-clamp-2 text-xs text-ink-mute">{p.description}</p>
                        <div className="mt-1.5 flex flex-wrap gap-1">{p.technologies.map((t) => <Badge key={t}>{t}</Badge>)}</div>
                      </div>
                    </label>
                  </li>
                ))}
              </ul>
            </div>
            {parsed.experience.length > 0 && <div><div className="mb-1 text-xs font-medium text-ink-soft">Experience found</div><ul className="space-y-1 text-xs text-ink-soft">{parsed.experience.map((e, i) => <li key={i}>{e.title}{e.period && <span className="text-ink-mute"> ({e.period})</span>}</li>)}</ul></div>}
            {parsed.education.length > 0 && <div><div className="mb-1 text-xs font-medium text-ink-soft">Education found</div><ul className="space-y-1 text-xs text-ink-soft">{parsed.education.map((e, i) => <li key={i}>{e}</li>)}</ul></div>}
            <div className="flex gap-2"><Button variant="primary" loading={saving} onClick={approve}><ShieldCheck className="h-4 w-4" aria-hidden />Approve and save selected</Button><Button variant="ghost" onClick={() => setParsed(null)}>Discard</Button></div>
          </div>
        </Panel>
      )}
      {consent && <ConsentDialog text={text.slice(0, 20000)} onClose={() => setConsent(false)} onResult={(s) => parsed && setParsed({ ...parsed, languages: Array.from(new Set([...parsed.languages, ...s.languages])), technologies: Array.from(new Set([...parsed.technologies, ...s.technologies])) })} />}

      <Panel title="Saved profile" subtitle={saved.updated_at ? `Updated ${saved.updated_at}` : 'Nothing saved yet'}>
        {saved.languages.length + saved.technologies.length + saved.experience.length === 0 ? <EmptyState title="No saved resume data" hint="Import above or enter projects manually." /> : (
          <div className="space-y-3 text-sm">
            <div className="flex flex-wrap gap-1.5">{[...saved.languages, ...saved.technologies].map((t) => <Badge key={t} tone="blue">{t}</Badge>)}</div>
            {saved.experience.length > 0 && <ul className="text-xs text-ink-soft">{saved.experience.map((e, i) => <li key={i}>{e.title}</li>)}</ul>}
            <SavedDelete onDone={onSaved} />
          </div>
        )}
      </Panel>
    </div>
  )
}

function SavedDelete({ onDone }: { onDone: () => void }) {
  const [sure, setSure] = useState(false)
  return sure
    ? <div className="flex items-center gap-2 text-xs">Delete all saved resume data and projects? <Button size="sm" variant="danger" onClick={async () => { await api('/resume/profile', { method: 'DELETE' }); setSure(false); onDone() }}>Yes, delete</Button><Button size="sm" variant="ghost" onClick={() => setSure(false)}>Cancel</Button></div>
    : <Button size="sm" variant="ghost" onClick={() => setSure(true)}><Trash2 className="h-3.5 w-3.5" aria-hidden />Delete my resume data</Button>
}

function ProjectsTab({ saved, onSaved }: { saved: Saved; onSaved: () => void }) {
  const [editing, setEditing] = useState<Project | 'new' | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const save = async (p: Project) => {
    if (p.id) await api(`/resume/projects/${p.id}`, { method: 'PUT', body: p }); else await post('/resume/projects', p)
    setEditing(null); onSaved()
  }
  const del = async (id: string) => { try { await api(`/resume/projects/${id}`, { method: 'DELETE' }); onSaved() } catch (e) { setErr(e instanceof ApiError ? e.message : 'Delete failed') } }
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><p className="text-sm text-ink-mute">{saved.projects.length} of 15 projects</p>{editing === null && <Button variant="primary" onClick={() => setEditing('new')}><Plus className="h-4 w-4" aria-hidden />Add project</Button>}</div>
      {err && <ErrorState message={err} />}
      {editing && <ProjectForm initial={editing === 'new' ? emptyProject() : editing} onSave={save} onCancel={() => setEditing(null)} />}
      {saved.projects.length === 0 && !editing && <EmptyState title="No projects yet" hint="Add a project with what you built and what you can honestly defend. The interview questions are generated from these fields." />}
      <ul className="grid gap-3 md:grid-cols-2">
        {saved.projects.map((p) => (
          <li key={p.id}><Tilt max={3}><div className="glass-flat h-full p-4 transition-shadow hover:shadow-lift">
            <div className="flex items-start justify-between gap-2"><h3 className="text-sm font-semibold">{p.name}</h3>
              <div className="flex shrink-0 gap-1"><Button size="sm" variant="ghost" aria-label={`Edit ${p.name}`} onClick={() => setEditing(p)}><Pencil className="h-3.5 w-3.5" /></Button><Button size="sm" variant="ghost" aria-label={`Delete ${p.name}`} onClick={() => p.id && del(p.id)}><Trash2 className="h-3.5 w-3.5" /></Button></div></div>
            {p.description && <p className="mt-1 line-clamp-3 text-xs text-ink-mute">{p.description}</p>}
            <div className="mt-2 flex flex-wrap gap-1">{p.technologies.map((t) => <Badge key={t}>{t}</Badge>)}</div>
          </div></Tilt></li>
        ))}
      </ul>
    </div>
  )
}

function QuestionsTab({ saved }: { saved: Saved }) {
  const nav = useNavigate()
  const [filter, setFilter] = useState('all')
  const { data, error, loading, refetch } = useApi<{ questions: Question[]; has_data: boolean; source: string }>(`/resume/questions?limit=100`)
  if (loading && !data) return <Skeleton className="h-40" />
  if (error) return <ErrorState message={error} onRetry={refetch} />
  if (!data?.has_data) return <EmptyState title="Add a project or import a resume first" hint="Questions are grounded in what you enter: your technologies, responsibilities, challenges and results." />
  const groups = Array.from(new Set(data.questions.map((q) => q.project || 'Resume overview')))
  const shown = data.questions.filter((q) => filter === 'all' || (q.project || 'Resume overview') === filter)
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2"><Badge tone="amber">Offline templates</Badge><span className="text-xs text-ink-mute">Filled from your fields. They never assume an achievement you did not state.</span></div>
        <div className="flex gap-2"><Button onClick={() => nav('/interviews?type=project')}><Mic className="h-4 w-4" aria-hidden />Project interview</Button><Button variant="primary" onClick={() => nav('/interviews?type=resume')}><Mic className="h-4 w-4" aria-hidden />Resume-based interview</Button></div>
      </div>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter questions">
        {['all', ...groups].map((g) => <button key={g} onClick={() => setFilter(g)} aria-pressed={filter === g} className={cx('rounded-full border px-3 py-1 text-xs', filter === g ? 'border-accent bg-accent-soft text-ink' : 'border-line text-ink-mute hover:text-ink')}>{g === 'all' ? 'All' : g}</button>)}
      </div>
      <ol className="space-y-2">
        {shown.map((q) => (
          <li key={q.id} className="glass-flat p-4">
            <p className="text-sm text-ink">{q.question}</p>
            <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]"><Badge tone="blue">{q.category}</Badge><Badge>{['', 'easier', 'medium', 'harder'][q.difficulty]}</Badge>{q.project && <Badge>{q.project}</Badge>}<span className="text-ink-mute">Why asked: {q.intent}</span></div>
          </li>
        ))}
      </ol>
    </div>
  )
}

export default function ResumePage() {
  const { data, error, loading, refetch } = useApi<Saved>('/resume/profile')
  const [tab, setTab] = useState('import')
  const reload = useCallback(() => refetch(), [refetch])
  return (
    <div>
      <PageHeader title="Resume & Projects" eyebrow="Profile" subtitle="Turn your real projects into the questions interviewers will ask. Local and optional: nothing leaves this machine unless you consent to AI refinement." />
      {error && <ErrorState message={error} onRetry={refetch} />}
      {loading && !data && <Skeleton className="h-48" />}
      {data && (
        <Tabs value={tab} onChange={setTab} tabs={[{ id: 'import', label: 'Import resume' }, { id: 'projects', label: `Projects (${data.projects.length})` }, { id: 'questions', label: 'Interview questions' }]}>
          {(t) => t === 'import' ? <ImportTab saved={data} onSaved={reload} /> : t === 'projects' ? <ProjectsTab saved={data} onSaved={reload} /> : <QuestionsTab key={`${data.updated_at}-${data.projects.map((p) => p.id).join()}`} saved={data} />}
        </Tabs>
      )}
    </div>
  )
}

