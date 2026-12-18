import { useEffect, useMemo, useState } from "react";
import ReactFlow, { Background, Controls, Handle, MarkerType, Position, Node, Edge } from "reactflow";
import { Link } from "react-router-dom";
import { api, pct } from "../api";
import { useApp } from "../store";
import { ErrorBox, MasteryBar, Spinner, masteryColor } from "../components/ui";
import { Galaxy } from "../components/Scenes";
import { Safe3D, useCan3D } from "../lib3d";

const LAYERS = ["Foundations", "Physical", "Data link", "Network", "Transport", "Application", "Security"];

function TopicNode({ data }: any) {
  const c = masteryColor(data.mastery, data.attempts);
  const w = 120 + data.mastery * 50;
  return (
    <div style={{ width: w, borderColor: c, borderWidth: 2, background: data.attempts ? `color-mix(in srgb, ${c} 14%, rgb(var(--surface)))` : "rgb(var(--surface))" }}
      className={`rounded-xl px-2 py-2 text-center text-[13px] leading-tight ${data.selected ? "ring-2 ring-teal" : ""}`}>
      <Handle type="target" position={Position.Top} style={{ opacity: 0 }} />
      <div className="font-medium">{data.label}</div><div className="mt-0.5 text-[10px] text-muted">{data.attempts ? pct(data.mastery) : "no evidence"}</div>
      <Handle type="source" position={Position.Bottom} style={{ opacity: 0 }} />
    </div>
  );
}
const nodeTypes = { topic: TopicNode };

export default function ConceptMap() {
  const { subject, profile, tick, theme } = useApp();
  const can3d = useCan3D(); const [view, setView] = useState<"3d" | "2d">("3d");
  const [g, setG] = useState<any>(null); const [sel, setSel] = useState<string | null>(null); const [t, setT] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  useEffect(() => { setG(null); api(`/subjects/${subject}/graph?profile_id=${profile}`).then(setG).catch(e => setErr(e.message)); }, [subject, profile, tick]);
  useEffect(() => { if (sel) api(`/subjects/${subject}/topics/${sel}`).then(setT); else setT(null); }, [sel, subject]);
  const { nodes, edges } = useMemo(() => {
    if (!g) return { nodes: [] as Node[], edges: [] as Edge[] };
    const layers = [...LAYERS.filter(l => g.nodes.some((n: any) => n.layer === l)), ...Array.from(new Set<string>(g.nodes.map((n: any) => n.layer))).filter(l => !LAYERS.includes(l))];
    const custom = !g.nodes.some((n: any) => LAYERS.includes(n.layer));
    const PER = 5, DX = 178, DY = 92;
    const counters: Record<string, number> = {};
    const rowStart: Record<string, number> = {};
    let rows = 0;
    layers.forEach(l => { rowStart[l] = rows; rows += Math.ceil(g.nodes.filter((n: any) => n.layer === l).length / PER); });
    const ns: Node[] = g.nodes.map((n: any, i: number) => {
      const k = counters[n.layer] = (counters[n.layer] ?? -1) + 1;
      const pos = custom ? { x: (i % 4) * 200, y: Math.floor(i / 4) * 100 } : { x: (k % PER) * DX, y: (rowStart[n.layer] + Math.floor(k / PER)) * DY };
      return { id: n.id, type: "topic", position: pos, data: { label: n.name, mastery: n.mastery, attempts: n.attempts, selected: n.id === sel } };
    });
    const es: Edge[] = g.edges.map((e: any) => ({ id: `${e.source}-${e.target}`, source: e.source, target: e.target, markerEnd: { type: MarkerType.ArrowClosed, color: "#8a8f8c" }, style: { stroke: "#8a8f8c", strokeWidth: 1.2 } }));
    return { nodes: ns, edges: es };
  }, [g, sel]);
  if (err) return <ErrorBox msg={err} />;
  if (!g) return <Spinner />;
  const nm = g.nodes.find((n: any) => n.id === sel);
  const map2d = (
        <div className="card h-[640px] overflow-hidden" data-testid="concept-map">
          <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.08 }} minZoom={0.3} onNodeClick={(_, n) => setSel(n.id)} nodesDraggable={false} proOptions={{ hideAttribution: true }} aria-label="Concept map of topics">
            <Background gap={24} color="rgb(var(--line))" /><Controls showInteractive={false} /></ReactFlow></div>
  );
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-4"><div className="flex-1"><p className="eyebrow">Prerequisites and mastery</p><h1 className="h-page">Concept map</h1><p className="mt-1 max-w-2xl text-muted">Arrows (2D) and arcs (3D) point from a prerequisite to the topic that builds on it. Colour and size show your mastery (grey: no evidence yet). In 3D, each plane is a layer of the stack.</p></div>
        {can3d && <div className="flex gap-1 rounded-full bg-sunk p-1" role="group" aria-label="Map view"><button className={`tabbtn !min-h-0 !py-1 ${view === "3d" ? "!bg-ink !text-paper" : ""}`} aria-pressed={view === "3d"} onClick={() => setView("3d")}>3D galaxy</button><button className={`tabbtn !min-h-0 !py-1 ${view === "2d" ? "!bg-ink !text-paper" : ""}`} aria-pressed={view === "2d"} onClick={() => setView("2d")} data-testid="view-2d">2D map</button></div>}</div>
      <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
        {view === "3d" && can3d ? <Safe3D fallback={map2d} height={640}>
          <div data-testid="concept-3d"><Galaxy nodes={g.nodes} edges={g.edges} selected={sel} onSelect={setSel} height={640} theme={theme} /></div></Safe3D> : map2d}
        <aside className="card space-y-3 p-4" aria-live="polite">
          {!t ? <p className="text-sm text-muted">Select a topic to see notes, prerequisites and actions. Keyboard: Tab to the map, then use the topic list below.</p> : <>
            <h2 className="text-xl">{t.name}</h2><div className="text-xs text-muted">{t.layer}</div>{nm && <><MasteryBar m={nm.mastery} attempts={nm.attempts} /><p className="text-xs text-muted">Mastery {pct(nm.mastery)} - {nm.attempts} attempts - {nm.status}</p></>}
            {t.prerequisite_names?.length > 0 && <p className="text-sm"><b>Builds on:</b> {t.prerequisite_names.join(", ")}</p>}
            {t.body?.explanation && <p className="prose-read !text-[15px] line-clamp-6">{t.body.explanation}</p>}
            <div className="flex flex-wrap gap-2"><Link className="btn btn-primary" to={`/ask?topic=${t.id}`}>Study</Link><Link className="btn" to={`/practice?topic=${t.id}`}>Practise</Link></div></>}
        </aside>
      </div>
      <details className="card p-3"><summary className="cursor-pointer text-sm font-medium">Topic list (keyboard accessible)</summary>
        <ul className="mt-2 grid gap-1 sm:grid-cols-3">{g.nodes.map((n: any) => <li key={n.id}><button className="btn btn-quiet w-full !justify-start text-left" onClick={() => setSel(n.id)}>{n.name}<span className="ml-auto text-xs text-muted">{n.attempts ? pct(n.mastery) : "-"}</span></button></li>)}</ul></details>
    </div>
  );
}
