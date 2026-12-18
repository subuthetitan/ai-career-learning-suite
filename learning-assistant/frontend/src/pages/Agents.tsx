import { useEffect, useState } from "react";
import { api } from "../api";
import { useApp } from "../store";
import { Empty, Note, Spinner, PageHead } from "../components/ui";
import { Events } from "../components/Events";

const POS: Record<string, [number, number]> = {
  profile: [20, 60], retrieval: [190, 20], no_material: [190, 100], tutor: [360, 20], assessment: [530, 60], mastery: [700, 60], remediation: [700, 150], curriculum: [870, 60], revision: [1040, 60],
};

export default function Agents() {
  const { profile, tick } = useApp();
  const [g, setG] = useState<any>(null); const [runs, setRuns] = useState<any[] | null>(null); const [sel, setSel] = useState(0);
  useEffect(() => { api("/agents/graph").then(setG); api(`/agents/runs?profile_id=${profile}`).then(r => { setRuns(r); setSel(0); }); }, [profile, tick]);
  if (!g || !runs) return <Spinner />;
  const run = runs[sel];
  const ran = new Set<string>();
  const map: Record<string, string> = { "Learner Profile Agent": "profile", "Retrieval Agent": "retrieval", "Tutor Agent": "tutor", "Assessment Agent": "assessment", "Mastery Update Agent": "mastery", "Curriculum Planning Agent": "curriculum", "Revision Agent": "revision" };
  run?.events.forEach((e: any) => { ran.add(map[e.agent]); if (e.agent === "Retrieval Agent" && /NOTHING RELEVANT|refused/.test(e.summary)) ran.add("no_material"); });
  if (run?.events.some((e: any) => e.agent === "Tutor Agent" && /re-explaining/.test(e.summary))) ran.add("remediation");
  return (
    <div className="space-y-5">
      <PageHead eyebrow="Transparent workflow" title="Agent activity" tone="blue" seed={7} sub={<>The LangGraph workflow and the real events from each run. Nothing here is scripted: each row is emitted by the node that executed.</>} />
      <section className="card overflow-x-auto p-4"><h2 className="mb-2 text-lg">Workflow graph {run && <span className="text-sm font-normal text-muted">(highlighted: nodes that ran in the selected run)</span>}</h2>
        <svg viewBox="0 0 1200 210" className="min-w-[900px]" role="img" aria-label="Agent workflow graph"><defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="rgb(var(--muted))" /></marker></defs>
          {g.edges.filter((e: any) => e.from !== "START" && e.to !== "END").map((e: any, i: number) => { const a = POS[e.from], b = POS[e.to]; if (!a || !b) return null; const on = ran.has(e.from) && ran.has(e.to);
            return <line key={i} x1={a[0] + 140} y1={a[1] + 20} x2={b[0]} y2={b[1] + 20} stroke={on ? "rgb(var(--teal))" : "rgb(var(--line))"} strokeWidth={on ? 2.5 : 1.5} markerEnd="url(#ar)" />; })}
          {g.nodes.map((n: any) => { const p = POS[n.id]; const on = ran.has(n.id); return (
            <g key={n.id} transform={`translate(${p[0]},${p[1]})`}><rect width="140" height="40" rx="14" fill={on ? "rgb(var(--coral-soft))" : "rgb(var(--surface))"} stroke={on ? "rgb(var(--teal))" : "rgb(var(--line))"} strokeWidth={on ? 2 : 1} />
              <text x="70" y="24" textAnchor="middle" fontSize="12" fill="rgb(var(--ink))">{n.label.replace(" Agent", "")}</text></g>); })}</svg>
        <p className="mt-2 text-xs text-muted">Conditional edges: after Profile (question, topic/mode, or answers), after Retrieval (relevant or not), after Mastery (understood goes on; not understood triggers remediation, at most {g.limits.max_remediation_rounds} rounds). Socratic dialogue is capped at {g.limits.max_socratic_turns} turns; graph recursion limit {g.limits.recursion_limit}.</p></section>
      <section className="grid gap-4 lg:grid-cols-[260px_1fr]">
        <div className="card p-3"><h2 className="mb-2 text-base">Recent runs</h2>{runs.length === 0 ? <p className="text-sm text-muted">No runs yet. Ask a question or take a quiz.</p> :
          <ul className="space-y-1">{runs.map((r, i) => <li key={r.id}><button className={`w-full rounded-lg p-2 text-left text-sm ${i === sel ? "bg-teal-soft text-teal" : "hover:bg-sunk"}`} onClick={() => setSel(i)}>{r.kind}<span className="block text-xs text-muted">{new Date(r.ts * 1000).toLocaleTimeString()} - {r.events.length} events</span></button></li>)}</ul>}</div>
        <div>{run ? <Events events={run.events} title={`Events of run "${run.kind}"`} /> : <Empty title="Nothing to show" hint="Run something first." />}</div></section>
      <Note>Deterministic nodes (profile, retrieval, mastery, curriculum, revision, MCQ grading) never call an LLM. In live mode only the Tutor's prose, grounded-answer composition and written-answer grading use the model.</Note>
    </div>
  );
}
