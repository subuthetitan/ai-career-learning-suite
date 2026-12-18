import { lazy, Suspense, useEffect, useState } from 'react'
import { ArrowRight, FlaskConical, UserPlus, ShieldAlert } from 'lucide-react'
import { api, useProfile, Profile } from './lib/api'
import { Button, Panel, Badge, Skeleton, ErrorState, cx, usePrefersReducedMotion, Reveal } from './ui'
import { Logo } from './App'

const GateScene = lazy(() => import('./shell/GateScene'))

const LANGS = ['Python', 'Java', 'JavaScript', 'C++']
const SKILL_CHOICES = [['ds-arrays', 'Arrays'], ['ds-hashing', 'Hash maps'], ['ds-trees', 'Trees'], ['algo-dp', 'Dynamic programming'], ['os', 'Operating systems'], ['dbms', 'Databases'], ['networks', 'Networks'], ['oop', 'OOP']]
const TYPES = ['technical', 'dsa', 'behavioral', 'hr', 'system-design', 'mixed']

export default function ProfileGate({ loading }: { loading: boolean }) {
  const { setProfileId } = useProfile()
  const [profiles, setProfiles] = useState<Profile[] | null>(null)
  const [roles, setRoles] = useState<{ id: string; label: string }[]>([])
  const [err, setErr] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  const [busy, setBusy] = useState(false)
  const [f, setF] = useState<any>({ name: '', education: 'B.E. Computer Science', year: '3rd year', college: '', languages: ['Python'], existing_skills: [], target_role: 'software-engineer', experience: 'student', interview_date: '', minutes_per_day: 60, confidence: 3, preferred_type: 'technical' })

  const load = () => { api('/profiles').then(setProfiles).catch((e) => setErr(e.message)); api('/profiles/roles').then(setRoles).catch(() => {}) }
  useEffect(load, [])

  const create = async () => {
    setBusy(true)
    try { const p = await api<Profile>('/profiles', { body: { ...f, interview_date: f.interview_date || null } }); setProfileId(p.id) } catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  const toggle = (k: string, v: string) => setF({ ...f, [k]: f[k].includes(v) ? f[k].filter((x: string) => x !== v) : [...f[k], v] })
  const reduced = usePrefersReducedMotion()
  const input = 'mt-1 w-full rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-sm text-ink outline-none transition-colors focus:border-accent focus:bg-white/[0.07]'

  if (loading) return <div className="grid h-full place-items-center"><Skeleton className="h-8 w-40" /></div>
  return (
    <div className="relative min-h-full overflow-x-hidden overflow-y-auto">
      <div className="ambient" aria-hidden />
      <div className="relative z-10 mx-auto grid min-h-full max-w-6xl grid-cols-1 items-center gap-8 px-5 py-10 lg:grid-cols-[1.05fr_1fr] [&>*]:min-w-0">
        <div className="relative">
          <div className="pointer-events-none absolute -left-10 -top-24 h-[420px] w-[520px] max-w-[130%] opacity-95 lg:-top-32 lg:h-[560px] lg:w-[640px] [mask-image:radial-gradient(closest-side,#000_70%,transparent)]" aria-hidden>
            <Suspense fallback={null}><GateScene reducedMotion={reduced} /></Suspense>
          </div>
          <Reveal>
            <div className="relative pt-[300px] lg:pt-[340px]">
              <div className="flex items-center gap-3"><Logo size={36} /><span className="font-display text-xl font-semibold tracking-tight">FORGE</span><span className="eyebrow">Interview Intelligence</span></div>
              <h1 className="mt-4 font-display text-4xl font-semibold leading-[1.05] tracking-tight sm:text-5xl">Forge interview <span className="text-grad">readiness</span>, one honest signal at a time.</h1>
              <p className="mt-4 max-w-lg text-sm leading-relaxed text-ink-soft">An adaptive interview-prep platform: mock interviews driven by a LangGraph agent, a coding arena with real test execution, a system design studio, and mastery tracking that explains every recommendation.</p>
            </div>
          </Reveal>
        </div>
        <div className="relative flex flex-col gap-4">
      {err && <ErrorState message={err} onRetry={() => { setErr(null); load() }} />}
      {!creating ? (
        <div className="flex flex-col gap-4">
          <Panel hero title="Choose a local profile" subtitle="A local selector, not authentication. Nothing leaves this machine.">
            <div className="max-h-[300px] space-y-2 overflow-y-auto pr-1">
              {!profiles && <Skeleton className="h-16" />}
              {profiles?.map((p) => (
                <button key={p.id} onClick={() => setProfileId(p.id)} className="flex w-full items-center justify-between gap-3 rounded-xl border border-white/[0.08] bg-white/[0.035] px-4 py-3 text-left transition-all hover:border-accent/50 hover:bg-white/[0.07]">
                  <span className="min-w-0"><span className="block truncate text-sm font-medium">{p.name}</span><span className="block truncate text-xs text-ink-mute">{p.year}{p.college ? ` - ${p.college}` : ''}</span></span>
                  {p.is_demo ? <Badge tone="amber">Demo - synthetic data</Badge> : <ArrowRight className="h-4 w-4 text-ink-mute" />}
                </button>
              ))}
              {profiles?.length === 0 && <p className="text-sm text-ink-mute">No profiles yet.</p>}
            </div>
          </Panel>
          <Panel title="Start fresh" subtitle="Create your own profile with an empty history.">
            <div className="flex flex-col gap-3 text-sm text-ink-soft">
              <p>Your recommendations start from what you tell us, then adapt as you practise.</p>
              <Button variant="primary" onClick={() => setCreating(true)}><UserPlus className="h-4 w-4" />Create profile</Button>
              <div className="flex items-start gap-2 rounded-xl bg-warn-soft/70 p-3 text-xs text-warn"><FlaskConical className="mt-0.5 h-4 w-4 shrink-0" />The demo student's history is synthetic and exists only to showcase analytics. It is not real performance data.</div>
            </div>
          </Panel>
        </div>
      ) : (
        <Panel title="Create your profile" subtitle="Used to rank what you should practise first." actions={<Button size="sm" variant="ghost" onClick={() => setCreating(false)}>Back</Button>}>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="text-xs text-ink-mute">Name<input className={input} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Education<input className={input} value={f.education} onChange={(e) => setF({ ...f, education: e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Year<select className={input} value={f.year} onChange={(e) => setF({ ...f, year: e.target.value })}>{['1st year', '2nd year', '3rd year', '4th year', 'Graduate', 'Working professional'].map((x) => <option key={x}>{x}</option>)}</select></label>
            <label className="text-xs text-ink-mute">College / organisation<input className={input} value={f.college} onChange={(e) => setF({ ...f, college: e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Target role<select className={input} value={f.target_role} onChange={(e) => setF({ ...f, target_role: e.target.value })}>{roles.map((r) => <option key={r.id} value={r.id}>{r.label}</option>)}</select></label>
            <label className="text-xs text-ink-mute">Experience level<select className={input} value={f.experience} onChange={(e) => setF({ ...f, experience: e.target.value })}>{['student', 'intern', '0-2 years', '2+ years'].map((x) => <option key={x}>{x}</option>)}</select></label>
            <label className="text-xs text-ink-mute">Target interview date (optional)<input type="date" className={input} value={f.interview_date} onChange={(e) => setF({ ...f, interview_date: e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Prep time per day: {f.minutes_per_day} min<input type="range" min={15} max={240} step={15} className="mt-2 w-full accent-[#4F8DFF]" value={f.minutes_per_day} onChange={(e) => setF({ ...f, minutes_per_day: +e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Self-rated confidence: {f.confidence}/5<input type="range" min={1} max={5} className="mt-2 w-full accent-[#4F8DFF]" value={f.confidence} onChange={(e) => setF({ ...f, confidence: +e.target.value })} /></label>
            <label className="text-xs text-ink-mute">Preferred interview type<select className={input} value={f.preferred_type} onChange={(e) => setF({ ...f, preferred_type: e.target.value })}>{TYPES.map((x) => <option key={x}>{x}</option>)}</select></label>
            <fieldset className="text-xs text-ink-mute"><legend>Preferred languages</legend><div className="mt-1 flex flex-wrap gap-2">{LANGS.map((l) => <Chip key={l} on={f.languages.includes(l)} onClick={() => toggle('languages', l)}>{l}</Chip>)}</div></fieldset>
            <fieldset className="text-xs text-ink-mute md:col-span-2"><legend>Skills you already feel solid in (counted only as light self-reported evidence)</legend><div className="mt-1 flex flex-wrap gap-2">{SKILL_CHOICES.map(([id, l]) => <Chip key={id} on={f.existing_skills.includes(id)} onClick={() => toggle('existing_skills', id)}>{l}</Chip>)}</div></fieldset>
          </div>
          <div className="mt-5 flex items-center justify-between gap-3">
            <p className="flex items-center gap-1.5 text-xs text-ink-mute"><ShieldAlert className="h-3.5 w-3.5" />Stored locally only.</p>
            <Button variant="primary" disabled={!f.name.trim()} loading={busy} onClick={create}>Create and continue</Button>
          </div>
        </Panel>
      )}
        </div>
      </div>
    </div>
  )
}
function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return <button type="button" aria-pressed={on} onClick={onClick} className={cx('rounded-full border px-3 py-1 text-xs transition-colors', on ? 'border-accent bg-accent-soft text-accent-strong' : 'border-white/10 text-ink-soft hover:border-white/25')}>{children}</button>
}
