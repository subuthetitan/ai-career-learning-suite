import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { BookOpen, Check, ChevronRight, Clock, ExternalLink, ListTree, Search, X } from 'lucide-react'
import { Badge, Button, EmptyState, ErrorState, PageHeader, Panel, ProgressBar, Skeleton, cx } from '@/ui'
import { api, post, ApiError } from '@/lib/api'
import { useApi } from '@/lib/useApi'
import './hljs.css'

interface TopicBrief { key: string; slug: string; title: string; summary: string; skills: string[]; minutes: number; checks: number; studied?: boolean; checks_done?: number }
interface Area { id: string; name: string; topics: TopicBrief[] }
interface Index { areas: Area[]; total: number; studied: number }
interface Related { kind: string; ref: string; label: string }
interface Topic extends TopicBrief { area: string; body: string; related: Related[]; self_check: { index: number; q: string }[]; selfcheck_results: Record<string, string> }
interface SearchHit { key: string; title: string; area: string; summary: string; snippet: string }

function relatedHref(r: Related): string {
  switch (r.kind) {
    case 'coding': return `/coding?skill=${encodeURIComponent(r.ref)}`
    case 'design': return `/design?scenario=${encodeURIComponent(r.ref)}`
    case 'interview': return `/interviews?type=${encodeURIComponent(r.ref)}`
    case 'algorithm': return `/algorithms?algo=${encodeURIComponent(r.ref)}`
    case 'library': return `/library?t=${encodeURIComponent(r.ref)}`
    default: return '/'
  }
}

const RATINGS = [
  { id: 'got_it', label: 'I knew it', tone: 'green' as const },
  { id: 'partly', label: 'Partly', tone: 'amber' as const },
  { id: 'missed', label: 'I missed it', tone: 'red' as const },
]

function SelfCheck({ topic, onChanged }: { topic: Topic; onChanged: () => void }) {
  const [revealed, setRevealed] = useState<Record<number, { answer: string; rating: string; mastery: { score: number } | null }>>({})
  const [busy, setBusy] = useState<number | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => { setRevealed({}); setErr(null) }, [topic.key])
  if (!topic.self_check.length) return null

  const rate = async (index: number, rating: string) => {
    setBusy(index); setErr(null)
    try {
      const r = await post('/library/selfcheck', { key: topic.key, index, rating })
      setRevealed((s) => ({ ...s, [index]: r }))
      onChanged()
    } catch (e) { setErr(e instanceof ApiError ? e.message : 'Failed') } finally { setBusy(null) }
  }
  return (
    <Panel title="Self-check" subtitle="Answer in your head or on paper first, then reveal. Honest ratings feed your skill profile as light evidence only.">
      <div className="space-y-4">
        {topic.self_check.map((c) => {
          const done = revealed[c.index]
          const prior = topic.selfcheck_results[String(c.index)]
          return (
            <div key={c.index} className="rounded-lg border border-line bg-surface-2 p-3.5">
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-medium text-ink">{c.q}</p>
                {prior && !done && <Badge tone="neutral">last: {RATINGS.find((r) => r.id === prior)?.label}</Badge>}
              </div>
              {!done ? (
                <fieldset className="mt-3" disabled={busy === c.index}>
                  <legend className="mb-1.5 text-xs text-ink-mute">Reveal the model answer by rating how you did:</legend>
                  <div className="flex flex-wrap gap-2">
                    {RATINGS.map((r) => <Button key={r.id} size="sm" onClick={() => rate(c.index, r.id)}>{r.label}</Button>)}
                  </div>
                </fieldset>
              ) : (
                <div className="mt-3 rounded-md border border-emerald/30 bg-emerald-soft/40 p-3 text-sm text-ink-soft">
                  <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-emerald-strong">Model answer</div>
                  {done.answer}
                  {done.mastery && <div className="mt-2 text-xs text-ink-mute">Recorded as light self-assessed evidence. Current skill score: {Math.round(done.mastery.score * 100)}%.</div>}
                </div>
              )}
            </div>
          )
        })}
      </div>
      {err && <p role="alert" className="mt-3 text-xs text-danger">{err}</p>}
    </Panel>
  )
}

const slugify = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const textOf = (c: any): string => (typeof c === 'string' ? c : Array.isArray(c) ? c.map(textOf).join('') : c?.props?.children ? textOf(c.props.children) : '')

function TopicView({ k, onChanged }: { k: string; onChanged: () => void }) {
  const [area, slug] = k.split('/')
  const { data, error, loading, refetch } = useApi<Topic>(`/library/topics/${area}/${slug}`)
  const nav = useNavigate()
  const [busy, setBusy] = useState(false)
  if (loading && !data) return <div className="space-y-3"><Skeleton className="h-8 w-2/3" /><Skeleton className="h-4" /><Skeleton className="h-40" /></div>
  if (error) return <ErrorState message={error} onRetry={refetch} />
  if (!data) return null
  const toc = (data.body.match(/^##\s+(.+)$/gm) || []).map((h) => h.replace(/^##\s+/, '').trim())
  const toggle = async () => {
    setBusy(true)
    try { await post('/library/studied', { key: data.key, studied: !data.studied }); refetch(); onChanged() } finally { setBusy(false) }
  }
  return (
    <article className="space-y-6">
      <header className="glass glass-hero overflow-hidden px-6 py-7 sm:px-9">
        <div className="eyebrow">{data.area.replace(/-/g, ' ')}</div>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h2 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{data.title}</h2>
            <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-ink-soft">{data.summary}</p>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-ink-mute">
              <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" aria-hidden />{data.minutes} min read</span>
              {data.skills.map((s) => <Badge key={s} tone="blue">{s}</Badge>)}
            </div>
          </div>
          <Button variant={data.studied ? 'secondary' : 'primary'} loading={busy} onClick={toggle} aria-pressed={data.studied}>
            <Check className="h-4 w-4" aria-hidden />{data.studied ? 'Studied (undo)' : 'Mark as studied'}
          </Button>
        </div>
      </header>
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_200px]">
        <div className="glass min-w-0 px-6 py-8 sm:px-10">
          <div className="md-body prose-forge mx-auto max-w-[70ch] text-[15.5px]">
            <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[[rehypeHighlight, { detect: false, ignoreMissing: true }]]} components={{ h2: ({ children }) => <h2 id={slugify(textOf(children))}>{children}</h2> }}>{data.body}</ReactMarkdown>
          </div>
        </div>
        {toc.length > 1 && (
          <nav aria-label="In this article" className="hidden xl:block"><div className="sticky top-20">
            <div className="eyebrow mb-2">In this article</div>
            <ul className="space-y-1 border-l border-line text-xs">{toc.map((h) => <li key={h}><a href={`#${slugify(h)}`} onClick={(e) => { e.preventDefault(); document.getElementById(slugify(h))?.scrollIntoView({ behavior: 'smooth', block: 'start' }) }} className="-ml-px block border-l border-transparent py-1 pl-3 text-ink-mute hover:border-accent hover:text-ink">{h}</a></li>)}</ul>
          </div></nav>
        )}
      </div>      <SelfCheck topic={data} onChanged={() => { refetch(); onChanged() }} />
      {data.related.length > 0 && (
        <Panel title="Practice this">
          <ul className="flex flex-wrap gap-2">
            {data.related.map((r, i) => (
              <li key={i}><Button size="sm" onClick={() => nav(relatedHref(r))}>{r.label}<ExternalLink className="h-3 w-3" aria-hidden /></Button></li>
            ))}
          </ul>
        </Panel>
      )}
    </article>
  )
}

export default function LibraryPage() {
  const { data, error, loading, refetch } = useApi<Index>('/library')
  const [params, setParams] = useSearchParams()
  const sel = params.get('t')
  const [q, setQ] = useState('')
  const [hits, setHits] = useState<SearchHit[] | null>(null)
  const [searchErr, setSearchErr] = useState<string | null>(null)
  const [showList, setShowList] = useState(false)

  useEffect(() => {
    if (q.trim().length < 2) { setHits(null); setSearchErr(null); return }
    const ac = new AbortController()
    const t = setTimeout(() => {
      api<{ results: SearchHit[] }>(`/library/search?q=${encodeURIComponent(q.trim())}`, { signal: ac.signal })
        .then((r) => { setHits(r.results); setSearchErr(null) })
        .catch((e) => { if (e.name !== 'AbortError') setSearchErr(e.message) })
    }, 200)
    return () => { clearTimeout(t); ac.abort() }
  }, [q])

  const first = data?.areas[0]?.topics[0]?.key
  const current = sel || null
  const choose = (k: string) => { setParams({ t: k }); setShowList(false); setQ('') }
  const areaOf = useMemo(() => Object.fromEntries((data?.areas || []).map((a) => [a.id, a.name])), [data])

  return (
    <div>
      <PageHeader title="Knowledge Library" eyebrow="Study" subtitle="Original study notes with self-checks. Each topic links to practice."
        actions={data && <div className="hidden w-44 sm:block"><div className="mb-1 text-right text-xs text-ink-mute">{data.studied} of {data.total} studied</div><ProgressBar value={data.total ? data.studied / data.total : 0} tone="green" label="Library progress" /></div>} />
      {error && <ErrorState message={error} onRetry={refetch} />}
      {loading && !data && <Skeleton className="h-64" />}
      {data && (
        <div className="grid gap-5 lg:grid-cols-[300px_minmax(0,1fr)]">
          <div className="lg:hidden">
            <Button onClick={() => setShowList((v) => !v)} aria-expanded={showList} className="w-full justify-between"><span className="inline-flex items-center gap-2"><ListTree className="h-4 w-4" aria-hidden />{current ? (hitTitle(data, current) || 'Topics') : 'Browse topics'}</span><ChevronRight className={cx('h-4 w-4 transition-transform', showList && 'rotate-90')} aria-hidden /></Button>
          </div>
          <aside className={cx('space-y-3 lg:block', showList ? 'block' : 'hidden')} aria-label="Topics">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-ink-mute" aria-hidden />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search topics and content" aria-label="Search library"
                className="w-full rounded-lg border border-line bg-surface-2 py-2 pl-8 pr-8 text-sm placeholder:text-ink-mute focus:border-accent focus:outline-none" />
              {q && <button onClick={() => setQ('')} aria-label="Clear search" className="absolute right-2 top-2 text-ink-mute hover:text-ink"><X className="h-4 w-4" /></button>}
            </div>
            {searchErr && <ErrorState message={searchErr} />}
            {hits ? (
              hits.length === 0 ? <EmptyState title="No matches" hint="Try a different term, such as 'index' or 'handshake'." /> : (
                <ul className="space-y-1.5" aria-label="Search results">
                  {hits.map((h) => (
                    <li key={h.key}><button onClick={() => choose(h.key)} className="w-full rounded-lg border border-line bg-surface-1 p-2.5 text-left hover:border-accent/50">
                      <div className="text-sm font-medium text-ink">{h.title}</div>
                      <div className="text-[11px] text-ink-mute">{areaOf[h.area] || h.area}</div>
                      <div className="mt-1 line-clamp-2 text-xs text-ink-soft">{h.snippet}</div>
                    </button></li>
                  ))}
                </ul>
              )
            ) : (
              <nav className="glass max-h-[calc(100vh-14rem)] space-y-5 overflow-y-auto p-3 lg:sticky lg:top-20">
                {data.areas.map((a) => (
                  <div key={a.id}>
                    <h3 className="mb-1 flex items-center justify-between px-1 text-[11px] font-semibold uppercase tracking-wider text-ink-mute"><span>{a.name}</span><span className="font-mono normal-case tracking-normal">{a.topics.filter((x) => x.studied).length}/{a.topics.length}</span></h3>
                    <ul>
                      {a.topics.map((t) => (
                        <li key={t.key}>
                          <button onClick={() => choose(t.key)} aria-current={current === t.key ? 'page' : undefined}
                            className={cx('flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm transition-colors', current === t.key ? 'bg-accent-soft text-ink shadow-[inset_2px_0_0_#5B9BFF]' : 'text-ink-soft hover:bg-surface-2 hover:text-ink')}>
                            <span className={cx('flex h-4 w-4 shrink-0 items-center justify-center rounded-full border', t.studied ? 'border-emerald bg-emerald-soft text-emerald-strong' : 'border-line-strong')}>{t.studied && <Check className="h-3 w-3" aria-label="studied" />}</span>
                            <span className="min-w-0 flex-1 truncate">{t.title}</span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </nav>
            )}
          </aside>
          <main className="min-w-0">
            {current ? <TopicView key={current} k={current} onChanged={refetch} /> : (
              <EmptyState title="Pick a topic" hint="Choose a topic on the left, or search. Start with Time and Space Complexity if you are unsure."
                action={first && <Button variant="primary" onClick={() => choose(first)}><BookOpen className="h-4 w-4" aria-hidden />Open first topic</Button>} />
            )}
          </main>
        </div>
      )}
    </div>
  )
}

function hitTitle(d: Index, key: string) { return d.areas.flatMap((a) => a.topics).find((t) => t.key === key)?.title }


