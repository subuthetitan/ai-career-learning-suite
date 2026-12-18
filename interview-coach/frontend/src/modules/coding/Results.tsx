import { useState } from 'react'
import { CheckCircle2, XCircle, AlertTriangle, Clock, Lock, ShieldCheck, ChevronDown, ChevronRight } from 'lucide-react'
import { Badge, cx } from '@/ui'
import type { RunReport, TestResult } from './types'

const J = (v: unknown) => { try { return typeof v === 'string' ? JSON.stringify(v) : JSON.stringify(v) } catch { return String(v) } }
const clip = (s: string, n = 400) => (s.length > n ? s.slice(0, n) + ' ...' : s)

export function statusTone(s: string): 'green' | 'red' | 'amber' | 'neutral' { return s === 'Accepted' ? 'green' : s === 'Wrong Answer' ? 'red' : s === 'Time Limit Exceeded' || s === 'Memory Limit Exceeded' ? 'amber' : 'red' }

function Row({ t }: { t: TestResult }) {
  const [open, setOpen] = useState(t.status !== 'pass' && !t.hidden)
  const icon = t.status === 'pass' ? <CheckCircle2 className="h-4 w-4 text-emerald" aria-label="passed" /> : t.status === 'skipped' ? <Clock className="h-4 w-4 text-ink-mute" aria-label="not run" />
    : t.status === 'timeout' || t.status === 'memory' ? <AlertTriangle className="h-4 w-4 text-warn" aria-label={t.status} /> : <XCircle className="h-4 w-4 text-danger" aria-label="failed" />
  const detail = !t.hidden || t.error || t.stdout
  return (
    <li className="rounded-lg border border-line bg-surface-2">
      <button className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm" onClick={() => setOpen(!open)} aria-expanded={open} disabled={!detail}>
        {icon}
        <span className="flex-1 truncate">{t.hidden && <Lock className="mr-1 inline h-3 w-3 text-ink-mute" aria-label="hidden test" />}{t.label || `Test ${t.index + 1}`}</span>
        <span className="text-xs tabular-nums text-ink-mute">{t.status === 'skipped' ? 'not run' : `${t.ms.toFixed(2)} ms`}</span>
        <Badge tone={t.status === 'pass' ? 'green' : t.status === 'skipped' ? 'neutral' : t.status === 'fail' || t.status === 'error' ? 'red' : 'amber'}>{t.status === 'fail' ? 'wrong' : t.status}</Badge>
        {detail && (open ? <ChevronDown className="h-3.5 w-3.5 text-ink-mute" /> : <ChevronRight className="h-3.5 w-3.5 text-ink-mute" />)}
      </button>
      {open && detail && (
        <div className="space-y-2 border-t border-line px-3 py-2 font-mono text-xs">
          {t.input !== undefined && <div><span className="text-ink-mute">input </span>{clip(J(t.input))}</div>}
          {t.expected !== undefined && <div><span className="text-ink-mute">expected </span><span className="text-emerald-strong">{clip(J(t.expected))}</span></div>}
          {t.actual !== undefined && <div><span className="text-ink-mute">actual </span><span className={t.status === 'pass' ? 'text-emerald-strong' : 'text-danger'}>{clip(J(t.actual))}</span></div>}
          {t.error && <pre className="whitespace-pre-wrap break-words text-danger">{t.error}</pre>}
          {t.note && <div className="font-sans text-warn">{t.note}</div>}
          {t.stdout && <div><div className="text-ink-mute">your print output</div><pre className="whitespace-pre-wrap break-words text-ink-soft">{clip(t.stdout, 800)}</pre></div>}
          {t.hidden && t.status === 'fail' && <div className="font-sans text-ink-mute">The input and expected value of hidden tests are not shown. The label above names the kind of case to re-check.</div>}
        </div>
      )}
    </li>
  )
}

export function Results({ report, busy }: { report: RunReport | null; busy: string | null }) {
  if (busy) return <div className="flex items-center gap-2 p-4 text-sm text-ink-soft" role="status"><span className="h-3 w-3 animate-spin rounded-full border-2 border-accent border-t-transparent" />{busy}</div>
  if (!report) return <div className="p-4 text-sm text-ink-mute">Press <b>Run</b> to execute the public examples, or <b>Submit</b> to also run the hidden tests. Results come from real execution in an isolated process.</div>
  const pub = report.tests.filter((t) => !t.hidden), hid = report.tests.filter((t) => t.hidden)
  return (
    <div className="space-y-3 p-3">
      <div className={cx('relative overflow-hidden rounded-xl border p-3', report.status === 'Accepted' ? 'border-emerald/40 bg-gradient-to-br from-emerald/15 to-transparent' : 'border-danger/40 bg-gradient-to-br from-danger/15 to-transparent')}>
        <div className="flex flex-wrap items-center gap-3">
          {report.status === 'Accepted' ? <CheckCircle2 className="h-6 w-6 text-emerald" aria-hidden /> : <XCircle className="h-6 w-6 text-danger" aria-hidden />}
          <div>
            <div className="font-display text-lg font-semibold leading-tight tracking-tight">{report.status}</div>
            <div className="text-xs text-ink-soft tnum">{report.passed} / {report.total} tests passed | {report.runtime_ms.toFixed(1)} ms in your code</div>
          </div>
          <div className="ml-auto flex max-w-[50%] flex-wrap justify-end gap-1" aria-hidden>
            {report.tests.map((t) => <span key={t.index} title={`${t.hidden ? 'hidden ' : ''}test ${t.index + 1}: ${t.status}`} className={cx('h-2.5 w-2.5 rounded-[3px]', t.status === 'pass' ? 'bg-emerald' : t.status === 'skipped' ? 'bg-line-strong' : t.status === 'timeout' || t.status === 'memory' ? 'bg-warn' : 'bg-danger')} />)}
          </div>
        </div>
        <div className="mt-1.5 text-[11px] text-ink-mute">{report.kind === 'run' ? 'Run: public examples only (not recorded in mastery)' : 'Submission: public + hidden tests'} | {report.language}</div>
      </div>
      {report.runner_error && <pre className="whitespace-pre-wrap rounded-md border border-danger/40 bg-danger-soft p-2 font-mono text-xs text-danger">{report.runner_error}</pre>}
      {report.stderr && report.status !== 'Accepted' && !report.tests.some((t) => t.error) && <pre className="whitespace-pre-wrap rounded-md border border-line bg-surface-0 p-2 font-mono text-xs text-ink-soft">{report.stderr}</pre>}
      {pub.length > 0 && <div><h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-ink-mute">Public examples</h3><ul className="space-y-1.5">{pub.map((t) => <Row key={t.index} t={t} />)}</ul></div>}
      {hid.length > 0 && (
        <div><h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-ink-mute">Hidden tests ({hid.filter((t) => t.status === 'pass').length}/{hid.length} passed)</h3>
          <ul className="space-y-1.5">{hid.map((t) => <Row key={t.index} t={t} />)}</ul></div>
      )}
      <div className="flex items-start gap-1.5 text-[11px] text-ink-mute"><ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden /><span>{report.source}. Isolation: {report.isolation.join(', ')}. Limits: {report.limits.per_test_s}s per test, {report.limits.memory_mb} MB. Local demo-grade isolation, not production sandboxing.</span></div>
    </div>
  )
}

