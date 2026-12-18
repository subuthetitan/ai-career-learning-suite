import { useState } from 'react'
import { useApi } from '@/lib/useApi'
import { api, post, useProfile } from '@/lib/api'
import { Panel, Badge, Button, ErrorState, PageHeader, Skeleton } from '@/ui'
import { Check, X } from 'lucide-react'

export default function SettingsPage() {
  const s = useApi<any>('/settings/status')
  const { profile, setProfileId } = useProfile()
  const [msg, setMsg] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const act = async (fn: () => Promise<any>, ok: string) => { setBusy(true); try { await fn(); setMsg(ok); s.refetch() } catch (e: any) { setMsg('Failed: ' + e.message) } finally { setBusy(false) } }
  if (s.error) return <ErrorState message={s.error} onRetry={s.refetch} />
  if (!s.data) return <Skeleton className="h-64" />
  const d = s.data
  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Workspace" title="Settings" subtitle="Provider status, local data and privacy" />
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel hero glow={d.mode === "live"} title="AI provider" subtitle="Configured in backend/.env, never in the browser">
          <div className="mb-3 flex items-center gap-2">{d.mode === 'live' ? <Badge tone="green">LIVE AI MODE</Badge> : <Badge tone="amber">OFFLINE DEMO MODE</Badge>}<span className="text-sm text-ink-soft">{d.provider}</span></div>
          {d.last_error && <p className="mb-2 text-xs text-danger">Last provider error: {d.last_error}</p>}
          <ul className="space-y-1 text-xs">{Object.entries(d.keys_configured).map(([k, v]: any) => <li key={k} className="flex items-center gap-2 font-mono">{v ? <Check className="h-3.5 w-3.5 text-emerald" /> : <X className="h-3.5 w-3.5 text-ink-mute" />}{k}<span className="font-sans text-ink-mute">{v ? 'configured' : 'not set'}</span></li>)}</ul>
          <p className="mt-3 text-xs leading-relaxed text-ink-mute">{d.offline_note} Add any one key to <code>backend/.env</code> and restart to enable live mode.</p>
        </Panel>
        <Panel title="Local data" subtitle={`SQLite file: ${d.database}`}>
          <dl className="grid grid-cols-2 gap-2 text-xs">{Object.entries(d.counts).map(([k, v]: any) => <div key={k} className="glass-flat p-3"><dt className="text-ink-mute">{k.replace('_', ' ')}</dt><dd className="font-display text-xl font-semibold text-ink tnum">{v}</dd></div>)}<div className="glass-flat p-3"><dt className="text-ink-mute">question bank</dt><dd className="font-display text-xl font-semibold tnum">{d.question_bank}</dd></div></dl>
          <div className="mt-4 flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => act(() => post('/settings/reset-demo'), 'Demo data regenerated.')}>Reset demo data</Button>
            <Button variant="danger" disabled={busy} onClick={() => confirm(`Delete all practice history for "${profile?.name}"?`) && act(() => post('/settings/reset-my-data'), 'History cleared.')}>Clear this profile's history</Button>
            {!profile?.is_demo && <Button variant="danger" disabled={busy} onClick={() => confirm('Delete this profile permanently?') && act(async () => { await api('/profiles/me', { method: 'DELETE' }); setProfileId(null) }, 'Deleted.')}>Delete profile</Button>}
          </div>
          {msg && <p role="status" className="mt-2 text-xs text-ink-soft">{msg}</p>}
        </Panel>
      </div>
      <Panel title="Privacy"><ul className="list-disc space-y-1 pl-5 text-sm text-ink-soft">{d.privacy.map((x: string) => <li key={x}>{x}</li>)}</ul></Panel>
      <Panel title="About this project" subtitle="Project information"><p className="text-sm text-ink-soft">FORGE Interview Coach - Agentic AI coursework project by Priyanka Chockalinga Kaviraj (USN 1CR24CS137), 3rd year CSE, CMR Institute of Technology Bengaluru, Section 5B, AY 2026-2027. Faculty reference repository (not accessible during development) informed only the problem statement.</p></Panel>
    </div>
  )
}
