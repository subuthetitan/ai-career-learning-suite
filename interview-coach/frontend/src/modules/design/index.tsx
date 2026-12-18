import { DragEvent, lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import ReactFlow, { Background, ConnectionMode, Controls, Edge, MarkerType, MiniMap, Node, ReactFlowInstance, ReactFlowProvider, addEdge, useEdgesState, useNodesState, Connection } from 'reactflow'
import 'reactflow/dist/style.css'
import { toPng } from 'html-to-image'
import { Box, LayoutGrid, BookOpen, Download, FileJson, FolderOpen, Loader2, Play, Plus, Save, Trash2, Upload } from 'lucide-react'
import { Badge, Button, EmptyState, ErrorState, PageHeader, Panel, Skeleton, Tabs, cx } from '@/ui'
import { api, get, post, ApiError } from '@/lib/api'
import { useApi } from '@/lib/useApi'
import { CompData, CompNode, FIELDS, GROUP_STYLE, ICONS, TYPE_GROUP } from './nodes'
import { Evaluation, Results } from './Results'
import { webglOk, prefersReducedMotion } from '@/lib/Stage3D'
import './design.css'
const Arch3D = lazy(() => import('./Arch3D').then((m) => ({ default: m.Arch3D })))

interface ScenarioBrief { id: string; title: string; summary: string; difficulty: number; tier: string; peak_qps: number }
interface Scenario extends ScenarioBrief {
  functional: string[]; non_functional: string[]; constraints: string[]; prompts: string[]; latency_target_ms: number
  scale: { dau: number; actions_per_user_per_day: number; read_write_ratio: number; peak_factor: number; avg_object_kb: number; retention_years: number }
  estimates: { steps: string[]; avg_qps: number; peak_qps: number; storage_gb: number }
}
interface Comp { type: string; label: string; group: string }
interface SavedBrief { id: string; name: string; scenario_id: string | null; updated_at: string; score: number | null }
interface GraphDto { nodes: { id: string; type: string; label: string; x: number; y: number; config: Record<string, any> }[]; edges: { source: string; target: string; label: string }[] }
interface RefDto { nodes: GraphDto['nodes']; edges: GraphDto['edges']; notes: string }

const nodeTypes = { comp: CompNode }
const MAX_NODES = 60
const edgeStyle = { stroke: '#5C6B80', strokeWidth: 1.6 }
const marker = { type: MarkerType.ArrowClosed, color: '#5C6B80', width: 16, height: 16 }
const uid = () => Math.random().toString(36).slice(2, 9)
const tierTone = { small: 'green', medium: 'blue', large: 'amber' } as const

function toFlow(g: GraphDto): { nodes: Node<CompData>[]; edges: Edge[] } {
  return {
    nodes: g.nodes.map((n) => ({ id: n.id, type: 'comp', position: { x: n.x, y: n.y }, data: { ctype: n.type, label: n.label, config: n.config || {} } })),
    edges: g.edges.map((e, i) => ({ id: `e${i}-${e.source}-${e.target}`, source: e.source, target: e.target, label: e.label || undefined, markerEnd: marker, style: edgeStyle,
      sourceHandle: 'right', targetHandle: 'left', labelStyle: { fill: '#AAB4C3', fontSize: 11 }, labelBgStyle: { fill: '#141922' } })),
  }
}

function Studio() {
  const [params, setParams] = useSearchParams()
  const scenarios = useApi<ScenarioBrief[]>('/design/scenarios')
  const comps = useApi<Comp[]>('/design/components')
  const saved = useApi<SavedBrief[]>('/design/designs')
  const [sid, setSid] = useState<string>(params.get('scenario') || 'url-shortener')
  const scenario = useApi<Scenario>(`/design/scenarios/${sid}`)
  const [nodes, setNodes, onNodesChange] = useNodesState<CompData>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])
  const [rf, setRf] = useState<ReactFlowInstance | null>(null)
  const wrap = useRef<HTMLDivElement>(null)
  const [selNode, setSelNode] = useState<string | null>(null)
  const [selEdge, setSelEdge] = useState<string | null>(null)
  const [rationale, setRationale] = useState('')
  const [name, setName] = useState('My design')
  const [designId, setDesignId] = useState<string | null>(null)
  const [ev, setEv] = useState<Evaluation | null>(null)
  const [busy, setBusy] = useState<'eval' | 'save' | 'png' | null>(null)
  const [msg, setMsg] = useState<{ tone: 'ok' | 'err'; text: string } | null>(null)
  const [tab, setTab] = useState('scenario')
  const fileRef = useRef<HTMLInputElement>(null)
  const lastSel = useRef('')
  const canGl = useMemo(() => webglOk(), [])
  const [view, setView] = useState<'2d' | '3d'>('2d')
  const [glFailed, setGlFailed] = useState(false)
  const onSelection = useCallback(({ nodes: ns, edges: es }: { nodes: Node[]; edges: Edge[] }) => {
    const key = `${ns[0]?.id ?? ''}|${es[0]?.id ?? ''}`
    if (key === lastSel.current) return
    lastSel.current = key
    setSelNode(ns[0]?.id ?? null); setSelEdge(ns.length ? null : es[0]?.id ?? null)
    if (ns[0] || es[0]) setTab('inspector')
  }, [])
  const draftKey = `forge.design.draft.${sid}`

  // restore a draft when the scenario changes (survives navigation inside the session)
  useEffect(() => {
    setEv(null); setDesignId(null); setSelNode(null); setSelEdge(null); setMsg(null)
    try {
      const d = JSON.parse(sessionStorage.getItem(draftKey) || 'null')
      if (d) { const f = toFlow(d.graph); setNodes(f.nodes); setEdges(f.edges); setRationale(d.rationale || ''); setName(d.name || 'My design'); return }
    } catch { /* ignore corrupt draft */ }
    setNodes([]); setEdges([]); setRationale(''); setName('My design')
  }, [sid]) // eslint-disable-line react-hooks/exhaustive-deps

  const real = useMemo(() => nodes.filter((n) => !n.data.ghost), [nodes])
  const toGraph = useCallback((): GraphDto => ({
    nodes: nodes.filter((n) => !n.data.ghost).map((n) => ({ id: n.id, type: n.data.ctype, label: n.data.label, x: Math.round(n.position.x), y: Math.round(n.position.y), config: n.data.config })),
    edges: edges.filter((e) => !e.id.startsWith('ghost')).map((e) => ({ source: e.source, target: e.target, label: typeof e.label === 'string' ? e.label : '' })),
  }), [nodes, edges])

  useEffect(() => {
    const t = setTimeout(() => { try { sessionStorage.setItem(draftKey, JSON.stringify({ graph: toGraph(), rationale, name })) } catch { /* quota */ } }, 400)
    return () => clearTimeout(t)
  }, [nodes, edges, rationale, name, draftKey, toGraph])

  const compMeta = useMemo(() => Object.fromEntries((comps.data || []).map((c) => [c.type, c])), [comps.data])

  const addNode = useCallback((type: string, pos?: { x: number; y: number }) => {
    if (real.length >= MAX_NODES) { setMsg({ tone: 'err', text: `Limit of ${MAX_NODES} components reached` }); return }
    const n = real.length
    const r = wrap.current?.getBoundingClientRect()
    const vp = rf?.getViewport()
    // canvas-local placement converted with the viewport transform (independent of page scroll)
    const position = pos || (vp && r ? { x: (50 + (n % 4) * 175 - vp.x) / vp.zoom, y: (40 + (Math.floor(n / 4) % 5) * 95 - vp.y) / vp.zoom } : { x: 60 + (n % 4) * 210, y: 40 + Math.floor(n / 4) * 120 })
    const id = `${type}-${uid()}`
    setNodes((ns) => [...ns.map((x) => ({ ...x, selected: false })), { id, type: 'comp', position, selected: true, data: { ctype: type, label: compMeta[type]?.label || type, config: type === 'app_server' || type === 'worker' ? { replicas: 1 } : {} } }])
    setSelNode(id); setSelEdge(null); setTab('inspector')
  }, [real.length, compMeta, setNodes, rf])

  const onConnect = useCallback((c: Connection) => setEdges((es) => addEdge({ ...c, id: `e-${uid()}`, markerEnd: marker, style: edgeStyle, labelStyle: { fill: '#AAB4C3', fontSize: 11 }, labelBgStyle: { fill: '#141922' } }, es)), [setEdges])
  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    const t = e.dataTransfer.getData('application/forge-comp')
    if (t && rf) addNode(t, rf.screenToFlowPosition({ x: e.clientX, y: e.clientY }))
  }

  const selected = nodes.find((n) => n.id === selNode)
  const selectedEdge = edges.find((e) => e.id === selEdge)
  const patchNode = (id: string, patch: Partial<CompData>) => setNodes((ns) => ns.map((n) => (n.id === id ? { ...n, data: { ...n.data, ...patch } } : n)))
  const setCfg = (id: string, k: string, v: any) => setNodes((ns) => ns.map((n) => (n.id === id ? { ...n, data: { ...n.data, config: { ...n.data.config, [k]: v } } } : n)))
  const removeSel = () => {
    if (selNode) { setNodes((ns) => ns.filter((n) => n.id !== selNode)); setEdges((es) => es.filter((e) => e.source !== selNode && e.target !== selNode)); setSelNode(null) }
    if (selEdge) { setEdges((es) => es.filter((e) => e.id !== selEdge)); setSelEdge(null) }
  }

  const loadGraph = (g: GraphDto) => { const f = toFlow(g); setNodes(f.nodes); setEdges(f.edges); setEv(null); setTimeout(() => rf?.fitView({ padding: 0.2 }), 50) }

  const evaluate = async () => {
    setBusy('eval'); setMsg(null)
    try {
      const r = await post<Evaluation>('/design/evaluate', { scenario_id: sid, graph: toGraph(), rationale, design_id: designId })
      setEv(r); setTab('results')
      saved.refetch()
    } catch (e) { setMsg({ tone: 'err', text: e instanceof ApiError ? e.message : 'Evaluation failed' }) } finally { setBusy(null) }
  }
  const save = async () => {
    setBusy('save'); setMsg(null)
    try {
      const r = await post('/design/designs', { id: designId, name: name || 'Untitled', scenario_id: sid, graph: toGraph(), rationale })
      setDesignId(r.id); setMsg({ tone: 'ok', text: 'Saved' }); saved.refetch()
    } catch (e) { setMsg({ tone: 'err', text: e instanceof ApiError ? e.message : 'Save failed' }) } finally { setBusy(null) }
  }
  const open = async (id: string) => {
    try {
      const d = await get<{ id: string; name: string; scenario_id: string | null; graph: GraphDto; rationale: string; last_eval: Evaluation | null }>(`/design/designs/${id}`)
      if (d.scenario_id && d.scenario_id !== sid) { sessionStorage.removeItem(`forge.design.draft.${d.scenario_id}`); setSid(d.scenario_id); setParams({ scenario: d.scenario_id }) ; await new Promise((r) => setTimeout(r, 60)) }
      loadGraph(d.graph); setRationale(d.rationale); setName(d.name); setDesignId(d.id); setEv(d.last_eval)
      setMsg({ tone: 'ok', text: `Loaded "${d.name}"` })
    } catch (e) { setMsg({ tone: 'err', text: e instanceof ApiError ? e.message : 'Could not load' }) }
  }
  const del = async () => {
    if (!designId) return
    try { await api(`/design/designs/${designId}`, { method: 'DELETE' }); setDesignId(null); setMsg({ tone: 'ok', text: 'Deleted saved copy' }); saved.refetch() } catch (e) { setMsg({ tone: 'err', text: e instanceof ApiError ? e.message : 'Delete failed' }) }
  }
  const download = (href: string, file: string) => { const a = document.createElement('a'); a.href = href; a.download = file; a.click() }
  const exportJson = () => {
    const blob = new Blob([JSON.stringify({ forge: 'design/1', scenario_id: sid, name, graph: toGraph(), rationale }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob); download(url, `${name.replace(/[^\w-]+/g, '_') || 'design'}.json`); setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  const exportPng = async () => {
    const el = wrap.current?.querySelector('.react-flow') as HTMLElement | null
    if (!el) return
    setBusy('png')
    try {
      const url = await toPng(el, { backgroundColor: '#0B0E14', pixelRatio: 2, filter: (n) => !(n as HTMLElement).classList?.contains('react-flow__minimap') && !(n as HTMLElement).classList?.contains('react-flow__controls') })
      download(url, `${name.replace(/[^\w-]+/g, '_') || 'design'}.png`)
    } catch { setMsg({ tone: 'err', text: 'PNG export failed in this browser' }) } finally { setBusy(null) }
  }
  const importJson = async (f: File) => {
    try {
      if (f.size > 500_000) throw new Error('File too large')
      const j = JSON.parse(await f.text())
      if (!j?.graph?.nodes || !Array.isArray(j.graph.nodes) || j.graph.nodes.length > MAX_NODES) throw new Error('Not a FORGE design file')
      const g: GraphDto = { nodes: j.graph.nodes.filter((n: any) => compMeta[n.type]).map((n: any) => ({ id: String(n.id), type: n.type, label: String(n.label || ''), x: Number(n.x) || 0, y: Number(n.y) || 0, config: n.config && typeof n.config === 'object' ? n.config : {} })), edges: [] }
      const ids = new Set(g.nodes.map((n) => n.id))
      g.edges = (j.graph.edges || []).filter((e: any) => ids.has(e.source) && ids.has(e.target)).map((e: any) => ({ source: e.source, target: e.target, label: String(e.label || '') }))
      loadGraph(g); setRationale(String(j.rationale || '')); setName(String(j.name || 'Imported')); setMsg({ tone: 'ok', text: 'Imported' })
    } catch (e: any) { setMsg({ tone: 'err', text: e.message || 'Import failed' }) }
    if (fileRef.current) fileRef.current.value = ''
  }
  const loadReference = async () => {
    if (real.length && !window.confirm('Replace the canvas with the reference architecture? Your current canvas is kept only if you saved it.')) return
    const r = await get<RefDto>(`/design/scenarios/${sid}/reference`)
    loadGraph({ nodes: r.nodes, edges: r.edges }); setMsg({ tone: 'ok', text: 'Reference loaded. Study it, then rebuild it from memory.' })
  }
  const showMissing = async () => {
    if (!ev) return
    const r = await get<RefDto>(`/design/scenarios/${sid}/reference`)
    const have = new Set(real.map((n) => n.data.ctype))
    const maxY = real.reduce((m, n) => Math.max(m, n.position.y), 0)
    const ghosts: Node<CompData>[] = r.nodes.filter((n) => !have.has(n.type)).map((n, i) => ({
      id: `ghost-${n.id}`, type: 'comp', position: { x: 40 + i * 200, y: maxY + 140 }, draggable: false, selectable: true,
      data: { ctype: n.type, label: n.label, config: n.config, ghost: true } }))
    setNodes((ns) => [...ns.filter((n) => !n.data.ghost), ...ghosts])
    setMsg({ tone: 'ok', text: ghosts.length ? 'Dashed ghost nodes show components the reference uses. Select one and press "Adopt" to add it.' : 'Nothing missing by type.' })
    setTimeout(() => rf?.fitView({ padding: 0.2 }), 50)
  }
  const adoptGhost = (id: string) => { setNodes((ns) => ns.map((n) => (n.id === id ? { ...n, id: n.id.replace('ghost-', 'n-') + uid(), draggable: true, data: { ...n.data, ghost: false } } : n))); setSelNode(null) }

  const sc = scenario.data
  return (
    <div>
      <PageHeader title="System Design Studio" eyebrow="Architect" subtitle="Draw an architecture for a realistic scenario, then get deterministic checks scaled to its size, plus written feedback."
        actions={<Badge tone="amber">Deterministic scoring; AI text only in live mode</Badge>} />
      {(scenarios.error || comps.error) && <ErrorState message={(scenarios.error || comps.error)!} onRetry={() => { scenarios.refetch(); comps.refetch() }} />}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <label className="sr-only" htmlFor="scn">Scenario</label>
        <select id="scn" value={sid} onChange={(e) => { setSid(e.target.value); setParams({ scenario: e.target.value }) }} className="rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm focus:border-accent focus:outline-none">
          {(scenarios.data || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
        </select>
        {sc && <Badge tone={tierTone[sc.tier as 'small'] || 'blue'}>{sc.tier} scale</Badge>}
        <label className="sr-only" htmlFor="dname">Design name</label>
        <input id="dname" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} className="w-40 rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm focus:border-accent focus:outline-none" />
        <Button onClick={save} loading={busy === 'save'}><Save className="h-4 w-4" aria-hidden />Save</Button>
        <div className="relative">
          <label className="sr-only" htmlFor="mydesigns">My saved designs</label>
          <select id="mydesigns" value="" onChange={(e) => e.target.value && open(e.target.value)} className="rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm focus:border-accent focus:outline-none">
            <option value="">Open saved ({saved.data?.length ?? 0})</option>
            {(saved.data || []).map((d) => <option key={d.id} value={d.id}>{d.name}{d.score !== null ? ` (${Math.round(d.score)})` : ''}</option>)}
          </select>
        </div>
        {designId && <Button variant="ghost" onClick={del} aria-label="Delete saved copy"><Trash2 className="h-4 w-4" aria-hidden /></Button>}
        <span className="mx-1 hidden h-5 w-px bg-line sm:block" />
        <Button onClick={exportPng} loading={busy === 'png'} disabled={!real.length}><Download className="h-4 w-4" aria-hidden />PNG</Button>
        <Button onClick={exportJson} disabled={!real.length}><FileJson className="h-4 w-4" aria-hidden />JSON</Button>
        <input ref={fileRef} type="file" accept="application/json,.json" className="sr-only" id="impjson" onChange={(e) => e.target.files?.[0] && importJson(e.target.files[0])} />
        <label htmlFor="impjson" className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-surface-3 px-3.5 py-2 text-sm hover:bg-line-strong"><Upload className="h-4 w-4" aria-hidden />Import</label>
        <Button onClick={loadReference}><BookOpen className="h-4 w-4" aria-hidden />Reference</Button>
        <div role="group" aria-label="Canvas view" className="ml-auto inline-flex rounded-lg border border-line bg-surface-1/90 p-0.5 text-xs">
              <button type="button" aria-pressed={view === '2d'} onClick={() => setView('2d')} className={cx('inline-flex items-center gap-1 rounded-md px-2.5 py-1', view === '2d' ? 'bg-accent-soft text-accent-strong' : 'text-ink-soft hover:text-ink')}><LayoutGrid className="h-3 w-3" aria-hidden />2D editor</button>
              <button type="button" aria-pressed={view === '3d'} disabled={!canGl || glFailed || prefersReducedMotion()} title={!canGl || glFailed ? '3D needs WebGL' : prefersReducedMotion() ? '3D view is off while reduced motion is requested' : 'Layered 3D view of your design'} onClick={() => setView('3d')} className={cx('inline-flex items-center gap-1 rounded-md px-2.5 py-1 disabled:opacity-40', view === '3d' ? 'bg-accent-soft text-accent-strong' : 'text-ink-soft hover:text-ink')}><Box className="h-3 w-3" aria-hidden />3D architecture</button>
            </div>
        <Button variant="primary" onClick={evaluate} loading={busy === 'eval'} disabled={!real.length}><Play className="h-4 w-4" aria-hidden />Evaluate design</Button>
      </div>
      {msg && <p role="status" className={cx('mb-2 text-xs', msg.tone === 'ok' ? 'text-emerald-strong' : 'text-danger')}>{msg.text}</p>}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-3">
          <div className="grid gap-3 lg:grid-cols-[172px_minmax(0,1fr)]">
          <div className="min-w-0 rounded-xl border border-line bg-surface-1 shadow-panel lg:max-h-[calc(100vh-15rem)] lg:overflow-y-auto" role="toolbar" aria-label="Component palette">
            <div className="hidden border-b border-line px-3 py-2 text-xs font-semibold tracking-wide text-ink lg:block">Components</div>
            <p className="px-3 pt-2 text-[11px] text-ink-mute">Drag onto the canvas or press to add. Drag between handles to connect.</p>
            <div className="flex flex-wrap gap-1.5 p-2.5 lg:flex-col lg:flex-nowrap">
              {(comps.data || []).map((c) => { const Icon = ICONS[c.type]; return (
                <button key={c.type} draggable onDragStart={(e) => { e.dataTransfer.setData('application/forge-comp', c.type); e.dataTransfer.effectAllowed = 'move' }}
                  onClick={() => addNode(c.type)} aria-label={`Add ${c.label}`}
                  className={cx('inline-flex cursor-grab items-center gap-1.5 rounded-md border bg-surface-2 px-2 py-1.5 text-left text-xs hover:bg-surface-3 active:cursor-grabbing', GROUP_STYLE[TYPE_GROUP[c.type]].split(' ')[0])}>
                  {Icon && <Icon className={cx('h-3.5 w-3.5 shrink-0', GROUP_STYLE[TYPE_GROUP[c.type]].split(' ')[1])} />}{c.label}
                </button>) })}
              {comps.loading && <Skeleton className="h-7 w-full" />}
            </div>
          </div>
          <div ref={wrap} className="relative h-[calc(100vh-15rem)] min-h-[380px] min-w-0 overflow-hidden rounded-xl border border-line bg-surface-0" onDrop={onDrop} onDragOver={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'move' }}>
            <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={onConnect}
              onInit={setRf} connectionMode={ConnectionMode.Loose} fitView fitViewOptions={{ padding: 0.25, maxZoom: 1 }} deleteKeyCode={['Backspace', 'Delete']}
              onSelectionChange={onSelection}
              proOptions={{ hideAttribution: true }} aria-label="System design canvas">
              <Background color="#222A36" gap={22} />
              <Controls showInteractive={false} />
              <MiniMap pannable zoomable className="!bg-surface-1" maskColor="rgba(11,14,20,0.7)" nodeColor="#34404F" />
            </ReactFlow>
            {view === '3d' && !glFailed && <div className="absolute inset-0 z-10"><Suspense fallback={<Skeleton className="h-full w-full" />}><Arch3D nodes={real.map((n) => ({ id: n.id, ctype: n.data.ctype, label: n.data.label, config: n.data.config }))} edges={edges.filter((e) => !e.id.startsWith('ghost')).map((e) => ({ source: e.source, target: e.target, label: typeof e.label === 'string' ? e.label : undefined }))} selected={selNode} onSelect={(id) => { setSelNode(id); setSelEdge(null); setTab('inspector') }} onFail={() => { setGlFailed(true); setView('2d') }} /></Suspense><p className="pointer-events-none absolute bottom-2 left-3 rounded bg-black/50 px-2 py-0.5 text-[10px] text-slate-300">Read-only view of your 2D design: layered by tier, glowing tubes show the direction of each connection (animated dots are illustrative, not measured traffic). Drag to orbit.</p></div>}
            {!nodes.length && <div className="pointer-events-none absolute inset-x-0 top-1/3 mx-auto w-fit"><p className="rounded-lg bg-surface-1/90 px-4 py-2 text-center text-sm text-ink-mute">Start with a client, then trace one request through to its data.</p></div>}
          </div>
          </div>
          <Panel title="Design rationale" subtitle="Interviewers grade your reasoning, not just the boxes. Explain key choices, alternatives you rejected, and failure handling.">
            <textarea value={rationale} onChange={(e) => setRationale(e.target.value.slice(0, 4000))} rows={5} aria-label="Design rationale" placeholder="e.g. I chose a relational DB because ... The alternative was ... but ... If the cache fails, ..." className="w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm placeholder:text-ink-mute focus:border-accent focus:outline-none" />
            <div className="mt-1 text-right text-[11px] text-ink-mute">{rationale.length}/4000</div>
          </Panel>
        </div>

        <div className="min-w-0">
          <Tabs value={tab} onChange={setTab} tabs={[{ id: 'scenario', label: 'Scenario' }, { id: 'inspector', label: 'Inspector' }, { id: 'results', label: ev ? `Results (${Math.round(ev.overall)})` : 'Results' }]}>
            {(t) => (
              <div className="max-h-[none] xl:max-h-[calc(100vh-14rem)] xl:overflow-y-auto xl:pr-1">
                {t === 'scenario' && (scenario.loading && !sc ? <Skeleton className="h-60" /> : scenario.error ? <ErrorState message={scenario.error} onRetry={scenario.refetch} /> : sc && <ScenarioPanel sc={sc} />)}
                {t === 'inspector' && (
                  selected?.data.ghost ? <Panel title="Reference component (ghost)"><p className="mb-3 text-sm text-ink-soft">The reference design uses a {selected.data.label}. Adding it is your choice: judge whether this scenario needs it.</p><Button variant="primary" onClick={() => adoptGhost(selected.id)}><Plus className="h-4 w-4" aria-hidden />Adopt into my design</Button></Panel>
                  : selected ? <Inspector node={selected} onLabel={(v) => patchNode(selected.id, { label: v })} onCfg={(k, v) => setCfg(selected.id, k, v)} onDelete={removeSel} />
                  : selectedEdge ? <Panel title="Connection"><label className="block text-xs font-medium text-ink-soft"><span className="mb-1 block">Label (what flows here)</span>
                      <input value={typeof selectedEdge.label === 'string' ? selectedEdge.label : ''} maxLength={60} onChange={(e) => setEdges((es) => es.map((x) => (x.id === selectedEdge.id ? { ...x, label: e.target.value || undefined } : x)))} placeholder="e.g. read miss, HTTPS, publish event" className="w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm focus:border-accent focus:outline-none" /></label>
                      <Button className="mt-3" variant="danger" onClick={removeSel}><Trash2 className="h-4 w-4" aria-hidden />Delete connection</Button></Panel>
                  : <EmptyState title="Nothing selected" hint="Select a component or a connection to configure it. Press Delete to remove the selection." />)}
                {t === 'results' && (busy === 'eval' ? <div className="flex items-center gap-2 text-sm text-ink-mute"><Loader2 className="h-4 w-4 animate-spin" aria-hidden />Evaluating...</div>
                  : ev ? <Results ev={ev} onAddMissing={showMissing} /> : <EmptyState title="Not evaluated yet" hint="Build a design and press Evaluate. Scores come from named graph checks; feedback text is labelled offline or live." />)}
              </div>
            )}
          </Tabs>
        </div>
      </div>
    </div>
  )
}

function ScenarioPanel({ sc }: { sc: Scenario }) {
  const List = ({ t, items }: { t: string; items: string[] }) => <div><h4 className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-ink-mute">{t}</h4><ul className="list-disc space-y-1 pl-5 text-sm text-ink-soft">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
  return (
    <div className="space-y-4">
      <Panel title={sc.title} subtitle={sc.summary}>
        <div className="space-y-4">
          <List t="Functional requirements" items={sc.functional} />
          <List t="Non-functional requirements" items={sc.non_functional} />
          <List t="Constraints" items={sc.constraints} />
          <div className="text-sm text-ink-soft">Latency target: <span className="font-medium text-ink">{sc.latency_target_ms} ms</span></div>
        </div>
      </Panel>
      <Panel title="Scale and estimates" subtitle="Assumptions are round numbers for practice. Check the arithmetic yourself.">
        <ol className="space-y-1.5 font-mono text-xs text-ink-soft">{sc.estimates.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
        <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs"><div className="rounded-md bg-surface-2 p-2"><div className="text-ink-mute">avg QPS</div><div className="text-sm font-semibold tabular-nums">{sc.estimates.avg_qps}</div></div><div className="rounded-md bg-surface-2 p-2"><div className="text-ink-mute">peak QPS</div><div className="text-sm font-semibold tabular-nums">{sc.estimates.peak_qps}</div></div><div className="rounded-md bg-surface-2 p-2"><div className="text-ink-mute">storage GB</div><div className="text-sm font-semibold tabular-nums">{sc.estimates.storage_gb.toLocaleString()}</div></div></div>
      </Panel>
      <Panel title="Discussion prompts" subtitle="Answer these in your rationale"><ul className="list-disc space-y-1.5 pl-5 text-sm text-ink-soft">{sc.prompts.map((p, i) => <li key={i}>{p}</li>)}</ul></Panel>
    </div>
  )
}

function Inspector({ node, onLabel, onCfg, onDelete }: { node: Node<CompData>; onLabel: (v: string) => void; onCfg: (k: string, v: any) => void; onDelete: () => void }) {
  const fields = FIELDS[node.data.ctype] || []
  const inp = 'w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm focus:border-accent focus:outline-none'
  return (
    <Panel title={node.data.ctype.replace('_', ' ')} subtitle="Configure this component" actions={<Button size="sm" variant="danger" onClick={onDelete}><Trash2 className="h-3.5 w-3.5" aria-hidden />Delete</Button>}>
      <div className="space-y-3">
        <label className="block text-xs font-medium text-ink-soft"><span className="mb-1 block">Label</span><input className={inp} value={node.data.label} maxLength={60} onChange={(e) => onLabel(e.target.value)} /></label>
        {fields.length === 0 && <p className="text-xs text-ink-mute">No further settings for this component.</p>}
        {fields.map((f) => {
          const v = node.data.config[f.key]
          return (
            <label key={f.key} className="block text-xs font-medium text-ink-soft">
              {f.kind === 'bool' ? (
                <span className="flex items-center gap-2"><input type="checkbox" checked={v === true} onChange={(e) => onCfg(f.key, e.target.checked)} className="accent-[#5B9BFF]" />{f.label}</span>
              ) : (<>
                <span className="mb-1 block">{f.label}</span>
                {f.kind === 'number' && <input type="number" className={inp} min={f.min} max={f.max} value={v ?? 1} onChange={(e) => onCfg(f.key, Math.max(f.min ?? 1, Math.min(f.max ?? 999, Number(e.target.value) || 1)))} />}
                {f.kind === 'select' && <select className={inp} value={v ?? f.options![0]} onChange={(e) => onCfg(f.key, e.target.value)}>{f.options!.map((o) => <option key={o}>{o}</option>)}</select>}
                {f.kind === 'longtext' && <textarea className={inp} rows={3} maxLength={400} value={v ?? ''} placeholder={f.hint} onChange={(e) => onCfg(f.key, e.target.value)} />}
                {f.kind === 'text' && <input className={inp} value={v ?? ''} onChange={(e) => onCfg(f.key, e.target.value)} />}
                {f.hint && f.kind !== 'longtext' && <span className="mt-1 block text-[11px] font-normal text-ink-mute">{f.hint}</span>}
              </>)}
            </label>
          )
        })}
      </div>
    </Panel>
  )
}

export default function DesignPage() {
  return <ReactFlowProvider><Studio /></ReactFlowProvider>
}


