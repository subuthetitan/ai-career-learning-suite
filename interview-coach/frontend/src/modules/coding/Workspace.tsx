import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Editor from '@monaco-editor/react'
import '@/lib/monaco'
import { ArrowLeft, Play, Send, RotateCcw, Lightbulb, Lock, ListChecks, Timer, ArrowRight, CheckCircle2 } from 'lucide-react'
import { Panel, Button, Badge, Skeleton, ErrorState, Tabs, cx } from '@/ui'
import { api } from '@/lib/api'
import { useApi } from '@/lib/useApi'
import { Results, statusTone } from './Results'
import { skillLabel } from './ProblemList'
import type { ProblemDetail, Lang, RunReport, Hint, Recommendation } from './types'

const J = (v: unknown) => JSON.stringify(v)
const HINT_NAMES = ['Conceptual nudge', 'Approach / data structure', 'Detailed reasoning', 'Full solution explanation']

const EXT: Record<string, string> = { python: 'py', javascript: 'js', java: 'java', cpp: 'cpp' }
function defineTheme(monaco: any) {
  monaco.editor.defineTheme('forge-dark', {
    base: 'vs-dark', inherit: true,
    rules: [
      { token: '', foreground: 'D7DEEB' },
      { token: 'comment', foreground: '5E6E8C', fontStyle: 'italic' },
      { token: 'keyword', foreground: '7AA7FF' }, { token: 'keyword.control', foreground: '7AA7FF' },
      { token: 'string', foreground: '34D3A0' }, { token: 'string.escape', foreground: '7FE8C6' },
      { token: 'number', foreground: 'F2B84B' }, { token: 'constant', foreground: 'F2B84B' },
      { token: 'type', foreground: 'B58CFF' }, { token: 'type.identifier', foreground: 'B58CFF' }, { token: 'identifier', foreground: 'D7DEEB' },
      { token: 'delimiter', foreground: '8A99B8' }, { token: 'operator', foreground: '9DB4DD' },
      { token: 'predefined', foreground: '9ED0FF' }, { token: 'tag', foreground: 'F0707A' },
    ],
    colors: {
      'editor.background': '#080B14', 'editor.foreground': '#D7DEEB',
      'editor.lineHighlightBackground': '#0F1527', 'editor.lineHighlightBorder': '#0F1527',
      'editorLineNumber.foreground': '#3C4A68', 'editorLineNumber.activeForeground': '#8DB8FF',
      'editorCursor.foreground': '#5B9BFF', 'editor.selectionBackground': '#1B2E5588', 'editor.inactiveSelectionBackground': '#1B2E5555',
      'editor.selectionHighlightBackground': '#1B2E5544', 'editor.wordHighlightBackground': '#1B2E5555',
      'editorIndentGuide.background1': '#151D33', 'editorIndentGuide.activeBackground1': '#2B3B62',
      'editorBracketMatch.background': '#1B2E5566', 'editorBracketMatch.border': '#5B9BFF88',
      'editorWhitespace.foreground': '#1E2742', 'editorGutter.background': '#080B14',
      'editorWidget.background': '#0D1222', 'editorWidget.border': '#1E2742', 'editorSuggestWidget.background': '#0D1222', 'editorSuggestWidget.selectedBackground': '#16223F',
      'scrollbarSlider.background': '#2B3B6244', 'scrollbarSlider.hoverBackground': '#2B3B6288', 'scrollbarSlider.activeBackground': '#3A5090AA',
      'editorBracketHighlight.foreground1': '#7AA7FF', 'editorBracketHighlight.foreground2': '#34D3A0', 'editorBracketHighlight.foreground3': '#F2B84B',
    } })
}

export default function Workspace({ id, onBack, onOpen }: { id: string; onBack: () => void; onOpen: (id: string) => void }) {
  const prob = useApi<ProblemDetail>(`/coding/problems/${id}`)
  const langs = useApi<Lang[]>('/coding/languages')
  const [language, setLanguage] = useState('python')
  const [code, setCode] = useState('')
  const [report, setReport] = useState<RunReport | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [hints, setHints] = useState<Record<number, Hint>>({})
  const [tab, setTab] = useState('problem')
  const [split, setSplit] = useState(42)
  const [next, setNext] = useState<Recommendation | null>(null)
  const [startedAt, setStartedAt] = useState(Date.now())
  const [now, setNow] = useState(Date.now())
  const [cursor, setCursor] = useState({ ln: 1, col: 1 })
  const attempts = useApi<any[]>(tab === 'subs' ? `/coding/attempts?problem_id=${id}` : null)
  const p = prob.data
  const loadedFor = useRef('')

  useEffect(() => { setReport(null); setHints({}); setNext(null); setTab('problem'); setStartedAt(Date.now()); loadedFor.current = '' }, [id])
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t) }, [])

  // choose initial code: saved draft > last server attempt (same language) > starter
  useEffect(() => {
    if (!p || p.id !== id) return
    const key = `${id}:${language}`
    if (loadedFor.current === key) return
    loadedFor.current = key
    const draft = localStorage.getItem(`forge.code.${key}`)
    setCode(draft ?? (p.last_code && p.last_code.language === language ? p.last_code.code : p.starter[language] ?? ''))
  }, [p, language, id])
  useEffect(() => { if (loadedFor.current === `${id}:${language}` && code) localStorage.setItem(`forge.code.${id}:${language}`, code) }, [code, id, language])

  const enabled = useMemo(() => (langs.data ?? []).filter((l) => l.enabled), [langs.data])
  useEffect(() => { if (langs.data && !enabled.find((l) => l.id === language) && enabled[0]) setLanguage(enabled[0].id) }, [langs.data])

  const exec = useCallback(async (kind: 'run' | 'submit') => {
    if (!p || busy) return
    setErr(null); setBusy(kind === 'run' ? 'Running public examples in an isolated process...' : 'Running all tests in an isolated process...')
    try {
      const r = await api<RunReport>(`/coding/${kind}`, { method: 'POST', body: { problem_id: id, language, code, elapsed_s: Math.round((Date.now() - startedAt) / 1000) } })
      setReport(r)
      if (kind === 'submit') {
        prob.refetch()
        api<Recommendation[]>('/coding/recommend?limit=2').then((rs) => setNext(rs.find((x) => x.ref !== id) ?? null)).catch(() => {})
        if (r.status === 'Accepted') api<Hint>('/coding/hint', { method: 'POST', body: { problem_id: id, level: 4, confirm: true } }).then((h) => setHints((x) => ({ ...x, 4: h }))).catch(() => {})
      }
    } catch (e: any) { setErr(e.message); setReport(null) } finally { setBusy(null) }
  }, [p, busy, id, language, code, startedAt, prob])
  const execRef = useRef(exec); execRef.current = exec

  const getHint = async (level: number, confirm = false) => {
    try { const h = await api<Hint>('/coding/hint', { method: 'POST', body: { problem_id: id, level, code, confirm } }); setHints((x) => ({ ...x, [level]: h })); setTab('hints') } catch (e: any) { setErr(e.message) }
  }

  const drag = useRef(false)
  const onDown = (e: React.PointerEvent) => { drag.current = true; (e.target as HTMLElement).setPointerCapture(e.pointerId) }
  const onMove = (e: React.PointerEvent) => { if (!drag.current) return; const box = (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect(); setSplit(Math.min(70, Math.max(25, ((e.clientX - box.left) / box.width) * 100))) }

  if (prob.error) return <ErrorState message={prob.error} onRetry={prob.refetch} />
  if (!p) return <div className="space-y-3"><Skeleton className="h-8 w-64" /><Skeleton className="h-96" /></div>
  const secs = Math.floor((now - startedAt) / 1000)
  const hl = langs.data?.find((l) => l.id === language)

  const left = (
    <div className="min-w-0">
      <Tabs tabs={[{ id: 'problem', label: 'Problem' }, { id: 'hints', label: `Hints${p.hints_used ? ` (${p.hints_used})` : ''}` }, { id: 'subs', label: 'Submissions' }]} value={tab} onChange={setTab}>
        {(active) => active === 'problem' ? (
          <div className="space-y-4 text-sm">
            <div className="prose-forge"><ReactMarkdown remarkPlugins={[remarkGfm]}>{p.statement}</ReactMarkdown></div>
            <div><h3 className="mb-1 text-xs font-semibold uppercase tracking-wider text-ink-mute">Function</h3><code className="block rounded-md bg-surface-0 p-2 font-mono text-xs">{language === 'javascript' ? p.function_js : p.function}({p.params.map((x) => x.name).join(', ')})</code></div>
            <div><h3 className="mb-1 text-xs font-semibold uppercase tracking-wider text-ink-mute">Examples</h3>
              {p.examples.map((ex, i) => (
                <div key={i} className="mb-2 rounded-md border border-line bg-surface-2 p-2.5 font-mono text-xs">
                  {p.params.map((pm, k) => <div key={pm.name}><span className="text-ink-mute">{pm.name} = </span>{J(ex.args[k])}</div>)}
                  <div><span className="text-ink-mute">output = </span><span className="text-emerald-strong">{J(ex.output)}</span></div>
                  {ex.note && <div className="mt-1 font-sans text-ink-soft">{ex.note}</div>}
                </div>
              ))}</div>
            <div><h3 className="mb-1 text-xs font-semibold uppercase tracking-wider text-ink-mute">Constraints</h3><ul className="list-disc space-y-0.5 pl-5 text-ink-soft">{p.constraints.map((c) => <li key={c}>{c}</li>)}</ul></div>
            <p className="text-xs text-ink-mute">Each test has a {p.limits.per_test_s}s limit. {p.hidden_test_count} hidden tests (edge cases, random cases and a large input) run on Submit.</p>
            {p.follow_up && <p className="text-xs text-ink-soft"><b>Follow-up:</b> {p.follow_up}</p>}
          </div>
        ) : active === 'hints' ? (
          <div className="space-y-2.5 text-sm">
            <p className="text-xs text-ink-mute">Hints reveal progressively. Each one you use slightly lowers the evidence your solve records, so try first. {hints[1]?.source === 'ai' ? '' : 'Offline mode uses curated hints.'}</p>
            {[1, 2, 3, 4].map((lv) => {
              const h = hints[lv]
              return (
                <div key={lv} className="rounded-lg border border-line bg-surface-2 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 font-medium">{lv === 4 ? <Lock className="h-3.5 w-3.5 text-ink-mute" aria-hidden /> : <Lightbulb className="h-3.5 w-3.5 text-warn" aria-hidden />}Hint {lv}: {HINT_NAMES[lv - 1]}</span>
                    {!h?.text && <Button size="sm" onClick={() => getHint(lv)} disabled={lv > 1 && !hints[lv - 1]?.text}>{lv === 4 ? 'Show explanation' : 'Reveal'}</Button>}
                    {h?.source && <Badge tone={h.source === 'ai' ? 'blue' : 'neutral'}>{h.source === 'ai' ? 'AI hint' : 'curated'}</Badge>}
                  </div>
                  {h?.locked && <div className="mt-2 text-xs text-ink-soft">{h.message} <Button size="sm" className="ml-2" onClick={() => getHint(4, true)}>I want to see it</Button></div>}
                  {h?.text && <div className="prose-forge mt-2 text-sm"><ReactMarkdown remarkPlugins={[remarkGfm]}>{h.text}</ReactMarkdown>{h.complexity && <p className="text-xs text-ink-mute">Time {h.complexity.time} | Space {h.complexity.space}</p>}</div>}
                </div>
              )
            })}
          </div>
        ) : (
          <div className="text-sm">
            {attempts.loading && <Skeleton className="h-16" />}
            {attempts.data && attempts.data.length === 0 && <p className="text-ink-mute">No attempts yet.</p>}
            <ul className="space-y-1.5">{attempts.data?.map((a) => (
              <li key={a.id} className="flex items-center gap-2 rounded-md border border-line bg-surface-2 px-3 py-2 text-xs"><Badge tone={statusTone(a.status)}>{a.status}</Badge><span className="tabular-nums">{a.passed}/{a.total}</span><span className="text-ink-mute">{a.kind} | {a.language}</span><span className="ml-auto text-ink-mute">{String(a.created_at).slice(5, 16)}</span></li>))}</ul>
          </div>
        )}
      </Tabs>
    </div>
  )

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <Button size="sm" variant="ghost" onClick={onBack}><ArrowLeft className="h-3.5 w-3.5" />All problems</Button>
        <h1 className="text-lg font-semibold tracking-tight">{p.title}</h1>
        <Badge tone={p.difficulty === 1 ? 'green' : p.difficulty === 2 ? 'amber' : 'red'}>{p.difficulty_label}</Badge>
        {p.progress?.solved && <Badge tone="green"><CheckCircle2 className="h-3 w-3" />Solved</Badge>}
        {p.skills.map((s) => <Badge key={s} tone="blue">{skillLabel(s)}</Badge>)}
        <span className="ml-auto flex items-center gap-1 text-xs tabular-nums text-ink-mute" title="Time on this problem"><Timer className="h-3.5 w-3.5" aria-hidden />{String(Math.floor(secs / 60)).padStart(2, '0')}:{String(secs % 60).padStart(2, '0')}</span>
      </div>
      <div className="flex flex-col gap-3 lg:h-[calc(100vh-11.5rem)] lg:min-h-[560px] lg:flex-row lg:gap-0">
        <div className="min-h-0 overflow-y-auto rounded-xl border border-line bg-surface-1 p-4 lg:rounded-r-none" style={{ flexBasis: `${split}%`, flexShrink: 0 }}>{left}</div>
        <div role="separator" aria-orientation="vertical" aria-label="Resize panes" tabIndex={0} onPointerDown={onDown} onPointerUp={() => (drag.current = false)} onPointerMove={onMove}
          onKeyDown={(e) => { if (e.key === 'ArrowLeft') setSplit((s) => Math.max(25, s - 3)); if (e.key === 'ArrowRight') setSplit((s) => Math.min(70, s + 3)) }}
          className="hidden w-1.5 shrink-0 cursor-col-resize bg-line transition-colors hover:bg-accent focus-visible:bg-accent lg:block" />
        <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-3 lg:gap-0">
          <div className="flex min-h-0 flex-[3] flex-col overflow-hidden rounded-xl border border-line bg-surface-1 lg:rounded-b-none lg:rounded-l-none">
            <div className="flex flex-wrap items-center gap-2 border-b border-line bg-surface-0/80 px-3 py-1.5">
              <span className="-mb-px inline-flex items-center gap-2 rounded-t-md border border-b-0 border-line bg-[#080B14] px-3 py-1.5 font-mono text-xs text-ink" aria-hidden><span className="h-1.5 w-1.5 rounded-full bg-accent" />solution.{EXT[language] ?? 'txt'}</span>
              <label className="sr-only" htmlFor="lang">Language</label>
              <select id="lang" value={language} onChange={(e) => setLanguage(e.target.value)} className="rounded-md border border-line bg-surface-2 px-2 py-1.5 text-sm">
                {(langs.data ?? []).map((l) => <option key={l.id} value={l.id} disabled={!l.enabled}>{l.name}{l.enabled ? '' : ' (unavailable)'}</option>)}
              </select>
              <span className="hidden max-w-[320px] truncate text-[11px] text-ink-mute 2xl:inline" title={(langs.data ?? []).filter((l) => !l.enabled).map((l) => `${l.name}: ${l.reason}`).join('\n')}>{hl?.reason}{(langs.data ?? []).some((l) => !l.enabled) ? ' | Java and C++ shown disabled (hover for why)' : ''}</span>
              <div className="ml-auto flex gap-2">
                <Button size="sm" title="Replace the editor with the starter code" onClick={() => { if (confirm('Reset your code to the starter template?')) { setCode(p.starter[language] ?? '') } }}><RotateCcw className="h-3.5 w-3.5" />Reset</Button>
                <Button size="sm" onClick={() => exec('run')} loading={busy?.startsWith('Running public') ?? false} disabled={!!busy} title="Ctrl+Enter"><Play className="h-3.5 w-3.5" />Run</Button>
                <Button size="sm" variant="primary" onClick={() => exec('submit')} loading={busy?.startsWith('Running all') ?? false} disabled={!!busy}><Send className="h-3.5 w-3.5" />Submit</Button>
              </div>
            </div>
            <div className="min-h-[300px] flex-1" aria-label="Code editor">
              <Editor height="100%" language={hl?.monaco ?? 'python'} theme="forge-dark" value={code} onChange={(v) => setCode(v ?? '')}
                beforeMount={defineTheme} onMount={(ed, monaco) => { ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => execRef.current('run')); ed.onDidChangeCursorPosition((e: any) => setCursor({ ln: e.position.lineNumber, col: e.position.column })) }}
                loading={<div className="p-4 text-sm text-ink-mute">Loading editor...</div>}
                options={{ fontFamily: '"JetBrains Mono Variable", ui-monospace, monospace', fontSize: 14, lineHeight: 22, fontLigatures: true, minimap: { enabled: false }, scrollBeyondLastLine: false, automaticLayout: true, tabSize: 4, padding: { top: 14, bottom: 14 }, renderLineHighlight: 'all', smoothScrolling: true, cursorBlinking: 'smooth', cursorSmoothCaretAnimation: 'on', bracketPairColorization: { enabled: true }, guides: { indentation: true, bracketPairs: true }, lineNumbersMinChars: 3, roundedSelection: true, overviewRulerBorder: false, hideCursorInOverviewRuler: true, scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10 } }} />
            </div>
            <div className="flex items-center gap-4 border-t border-line bg-surface-0/80 px-3 py-1 font-mono text-[11px] text-ink-mute" aria-hidden>
              <span className="tnum">Ln {cursor.ln}, Col {cursor.col}</span><span>Spaces: 4</span><span>UTF-8</span>
              <span className="ml-auto">{hl?.name ?? language}</span><span className="hidden sm:inline">Isolated runner, time-limited</span>
            </div>
          </div>
          <div className="min-h-[200px] flex-[2] overflow-y-auto rounded-xl border border-line bg-surface-1 lg:rounded-l-none lg:rounded-t-none lg:border-t-0" aria-label="Test results" aria-live="polite">
            {err && <div className="p-3"><ErrorState message={err} /></div>}
            {report?.kind === 'submit' && (
              <div className="space-y-3 border-b border-line p-3">
                {report.mastery && (
                  <div className="text-xs"><div className="mb-1 font-semibold uppercase tracking-wider text-ink-mute">Mastery updated (evidence from real test results, outcome {report.outcome?.toFixed(2)}{report.error_tag ? `, tag: ${report.error_tag}` : ''})</div>
                    <div className="flex flex-wrap gap-2">{report.mastery.map((m) => <Badge key={m.skill_id} tone="blue">{m.name}: {(m.mastery * 100).toFixed(0)}% mastery, {(m.confidence * 100).toFixed(0)}% confidence, {m.attempts} attempt(s)</Badge>)}</div></div>
                )}
                {report.status === 'Accepted' && report.complexity && <div className="text-xs text-ink-soft">Reference complexity: time {report.complexity.time}, space {report.complexity.space}. The explanation tab under Hints is now open.</div>}
                {next && (
                  <button onClick={() => onOpen(next.ref)} className="flex w-full items-start justify-between gap-3 rounded-lg border border-line bg-surface-2 p-3 text-left hover:border-accent">
                    <span><span className="text-xs font-semibold uppercase tracking-wider text-emerald-strong">Recommended next</span><span className="mt-0.5 block text-sm font-medium">{next.problem.title} <Badge tone={next.problem.difficulty === 1 ? 'green' : next.problem.difficulty === 2 ? 'amber' : 'red'}>{next.problem.difficulty_label}</Badge></span><span className="mt-1 block text-xs text-ink-soft">{next.why}</span></span>
                    <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-accent" aria-hidden />
                  </button>
                )}
              </div>
            )}
            <Results report={report} busy={busy} />
          </div>
        </div>
      </div>
    </div>
  )
}

