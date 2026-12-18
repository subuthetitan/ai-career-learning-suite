import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, Send, Quote } from "lucide-react";
import { api } from "../api";
import { useApp } from "../store";
import { ErrorBox, Note, Spinner, Tabs, useAsync, ModeTag, PageHead } from "../components/ui";
import { Events } from "../components/Events";
import { MiniQuestion } from "../components/MiniQuestion";
import Solver from "../components/Solver";
import Socratic from "../components/Socratic";
import { Link } from "react-router-dom";

const MODES = [
  { id: "explain", label: "Explain from the beginning" }, { id: "analogy", label: "Analogy" }, { id: "diagram", label: "Explain with a diagram" },
  { id: "exam", label: "Exam-oriented answer" }, { id: "socratic", label: "Interactive questioning (Socratic)" },
  { id: "revision", label: "Quick revision" }, { id: "compare", label: "Compare two concepts" },
];

function Sections({ t }: { t: any }) {
  return (
    <div className="space-y-4">
      {t.sections.map((s: any, i: number) => (
        <div key={i}><h3 className="text-base font-semibold">{s.heading}</h3>
          {s.body && <p className="prose-read mt-1 whitespace-pre-line">{s.body}</p>}
          {s.bullets && <ul className="prose-read mt-1 list-disc space-y-1 pl-5">{s.bullets.map((b: string, j: number) => <li key={j}>{b}</li>)}</ul>}
        </div>))}
      {t.diagram && <Link className="btn" to={`/diagrams?d=${t.diagram}`}>Open the interactive diagram</Link>}
      {t.source && <p className="text-xs text-muted">{t.source}</p>}
    </div>
  );
}

function AskMaterial() {
  const { subject, profile, bump } = useApp();
  const [q, setQ] = useState("");
  const [res, setRes] = useState<any>(null);
  const { busy, err, run } = useAsync();
  const ask = (text = q) => run(async () => { setRes(null); const r = await api("/ask", { body: { profile_id: profile, subject_id: subject, question: text } }); setRes(r); bump(); });
  const a = res?.answer;
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
      <div className="space-y-4">
        <form className="card flex gap-2 p-3" onSubmit={e => { e.preventDefault(); if (q.trim().length > 1) ask(); }}>
          <label className="sr-only" htmlFor="q">Your question</label>
          <input id="q" className="input" placeholder="Ask something about your material, e.g. How does the TCP three-way handshake work?" value={q} onChange={e => setQ(e.target.value)} maxLength={1000} data-testid="question" />
          <button className="btn btn-primary" disabled={busy || q.trim().length < 2} data-testid="ask-btn"><Send className="h-4 w-4" />Ask</button>
        </form>
        <div className="flex flex-wrap gap-2 text-xs">{["How does the TCP three-way handshake work?", "What is the network address of 192.168.10.77/26?", "Explain active and passive FTP", "What is quantum entanglement?"].map(s =>
          <button key={s} className="chip hover:bg-teal-soft" onClick={() => { setQ(s); ask(s); }}>{s}</button>)}</div>
        <ErrorBox msg={err} />
        {busy && <Spinner label="Retrieving and answering" />}
        {!res && !busy && <div className="grid gap-4 sm:grid-cols-3">{[["1", "Retrieve", "Your uploaded notes are chunked and searched (semantic plus keyword)."], ["2", "Ground", "The answer is built only from the passages that were found."], ["3", "Cite", "Every claim links back to a document and page, or the tutor says it found nothing."]].map(([n, t, d], i) => (
          <div key={n} className="card tilt p-5" style={{ background: i === 1 ? "linear-gradient(160deg, rgb(var(--coral-soft)), rgb(var(--surface)) 70%)" : i === 0 ? "linear-gradient(160deg, rgb(var(--teal-soft)), rgb(var(--surface)) 70%)" : undefined }}>
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ink font-serif text-lg font-semibold text-paper">{n}</span><h3 className="mt-3 text-xl">{t}</h3><p className="mt-1 text-sm text-muted">{d}</p></div>))}</div>}
        {a && (
          <article className="card space-y-3 p-5" data-testid="answer">
            <div className="flex flex-wrap items-center gap-2"><ModeTag offline={res.ai === "offline"} />
              <span className={`chip ${a.grounded ? "border-teal/50 text-teal" : "border-warn/50 text-warn"}`}>{a.grounded ? "grounded in retrieved text" : a.kind === "general-knowledge" ? "Not from your material" : "no supporting material"}</span>
              {a.source_scope === "builtin" && a.grounded && <span className="chip">from built-in notes, not your uploads</span>}</div>
            <p className="prose-read">{a.text}</p>
            {a.numeric && <div className="rounded-lg bg-sunk p-3 text-sm"><b>Computed by the solver</b> ({a.numeric.solver})<ul className="mt-1 list-disc pl-5">{a.numeric.steps.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul></div>}
            <p className="text-xs text-muted">{a.label}</p>
            {a.citations?.length > 0 && <div><h3 className="mb-2 flex items-center gap-1 text-sm font-semibold"><Quote className="h-4 w-4" aria-hidden />Sources</h3>
              <ol className="space-y-2" data-testid="citations">{a.citations.map((c: any) => (
                <li key={c.n} className="rounded-lg border border-line bg-sunk p-3 text-sm"><div className="flex flex-wrap gap-2"><b>[{c.n}] {c.doc_name}</b>{c.page && <span className="chip">page {c.page}</span>}{c.heading && <span className="chip">{c.heading}</span>}<span className="chip">score {c.score}</span></div>
                  <p className="mt-1 text-muted">"{c.snippet}"</p></li>))}</ol></div>}
          </article>)}
        {res?.check_question && <div><h3 className="mb-2 text-base font-semibold">Check your understanding</h3><MiniQuestion q={res.check_question} /></div>}
      </div>
      <aside className="space-y-3">
        {res?.retrieval && <div className="card p-3 text-sm"><h3 className="mb-1 font-semibold">Retrieval</h3><p className="text-muted">{res.retrieval.method}; scope: {res.retrieval.scope === "user" ? "your uploads" : "built-in notes"}; {res.retrieval.relevant ? "relevant" : "nothing relevant"}</p>
          <ul className="mt-2 space-y-1">{res.retrieval.hits.map((h: any, i: number) => <li key={i} className="flex justify-between gap-2 text-xs"><span className="truncate">{h.doc_name}{h.page ? ` p.${h.page}` : ""}</span><span className="mono text-muted">{h.score}</span></li>)}</ul></div>}
        <Events events={res?.events} />
      </aside>
    </div>
  );
}

function Tutor() {
  const { subject, profile, bump } = useApp();
  const [params] = useSearchParams();
  const [topics, setTopics] = useState<any[]>([]);
  const [topic, setTopic] = useState(params.get("topic") || "");
  const [other, setOther] = useState("");
  const [mode, setMode] = useState("explain");
  const [res, setRes] = useState<any>(null);
  const { busy, err, run } = useAsync();
  useEffect(() => { api(`/subjects/${subject}/topics`).then((t: any[]) => { setTopics(t); if (!topic || !t.find(x => x.id === topic)) setTopic(t[0]?.id || ""); }); }, [subject]);
  const go = () => run(async () => { setRes(null); const r = await api("/tutor", { body: { profile_id: profile, subject_id: subject, topic_id: topic, mode, compare_with: mode === "compare" ? other || topics.find(t => t.id !== topic)?.id : null } }); setRes(r); bump(); });
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
      <div className="space-y-4">
        <div className="card grid gap-3 p-4 sm:grid-cols-2">
          <div><label className="label" htmlFor="tt">Topic</label><select id="tt" className="input" value={topic} onChange={e => setTopic(e.target.value)}>{topics.map(t => <option key={t.id} value={t.id}>{t.layer}: {t.name}</option>)}</select></div>
          <div><label className="label" htmlFor="tm">Tutor mode</label><select id="tm" className="input" value={mode} onChange={e => { setMode(e.target.value); setRes(null); }}>{MODES.map(m => <option key={m.id} value={m.id}>{m.label}</option>)}</select></div>
          {mode === "compare" && <div><label className="label" htmlFor="to">Compare with</label><select id="to" className="input" value={other} onChange={e => setOther(e.target.value)}><option value="">(pick)</option>{topics.filter(t => t.id !== topic).map(t => <option key={t.id} value={t.id}>{t.name}</option>)}</select></div>}
          {mode !== "socratic" && <div className="flex items-end"><button className="btn btn-primary" onClick={go} disabled={busy || !topic || (mode === "compare" && !other)} data-testid="tutor-go"><Search className="h-4 w-4" />Teach me</button></div>}
        </div>
        <ErrorBox msg={err} />
        {busy && <Spinner />}
        {mode === "socratic" ? <Socratic topic={topic} /> : res?.tutor && (
          <article className="card space-y-3 p-5" data-testid="tutor-out"><div className="flex items-center gap-2"><h2 className="text-xl">{res.tutor.topic_name}</h2><span className="chip">{res.tutor.mode_label}</span><ModeTag offline={res.tutor.offline} /></div><Sections t={res.tutor} /></article>)}
        {mode !== "socratic" && res?.check_question && <div><h3 className="mb-2 text-base font-semibold">Quick check</h3><MiniQuestion q={res.check_question} /></div>}
      </div>
      <aside><Events events={res?.events} /></aside>
    </div>
  );
}

export default function Ask() {
  const [params, setParams] = useSearchParams();
  const [tab, setTab] = useState(params.get("topic") ? "tutor" : params.get("tab") || "ask");
  return (
    <div className="space-y-4">
      <PageHead eyebrow="Grounded tutoring" title="Ask & Tutor" tone="coral" seed={3} sub={<>Grounded answers with citations, eight tutor modes, and deterministic numerical solvers.</>} />
      <Tabs tabs={[{ id: "ask", label: "Ask my material" }, { id: "tutor", label: "Tutor modes" }, { id: "solve", label: "Numerical solver" }]} value={tab} onChange={t => { setTab(t); setParams({}); }} />
      {tab === "ask" && <AskMaterial />}{tab === "tutor" && <Tutor />}{tab === "solve" && <Solver />}
    </div>
  );
}
