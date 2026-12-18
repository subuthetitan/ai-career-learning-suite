import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Timer, Layers, Sparkles } from "lucide-react";
import { api, pct } from "../api";
import { useApp } from "../store";
import { Empty, ErrorBox, Note, Spinner, Tabs, useAsync, PageHead } from "../components/ui";
import { Events } from "../components/Events";

function Builder({ onStart }: { onStart: (quiz: any) => void }) {
  const { subject, profile } = useApp();
  const [params] = useSearchParams();
  const [topics, setTopics] = useState<any[]>([]);
  const [sel, setSel] = useState<string[]>(params.get("topic") ? [params.get("topic")!] : []);
  const [n, setN] = useState(8); const [diff, setDiff] = useState("any"); const [types, setTypes] = useState<string[]>(["mcq", "short"]);
  const [marks, setMarks] = useState<number[]>([]); const [kind, setKind] = useState("quiz"); const [adaptive, setAdaptive] = useState(true);
  const [stats, setStats] = useState<any>(null);
  const { busy, err, run } = useAsync();
  useEffect(() => { api(`/subjects/${subject}/topics`).then(setTopics); api(`/subjects/${subject}/questions/stats`).then(setStats); }, [subject]);
  const tog = <T,>(arr: T[], v: T, set: (a: T[]) => void) => set(arr.includes(v) ? arr.filter(x => x !== v) : [...arr, v]);
  const go = () => run(async () => onStart(await api("/quiz", { body: { profile_id: profile, subject_id: subject, n, topics: sel.length ? sel : null, difficulty: diff === "any" ? null : diff, types: types.length ? types : null, marks: marks.length ? marks : null, kind, adaptive } })));
  return (
    <div className="space-y-4">
      {stats && <p className="text-sm text-muted" data-testid="bank-stats">Question bank: <b>{stats.total}</b> questions ({Object.entries(stats.by_type).map(([k, v]) => `${v} ${k}`).join(", ")}). {stats.disclaimer}</p>}
      <div className="card grid gap-4 p-5 md:grid-cols-2">
        <div><span className="label">Format</span><div className="flex gap-2">{[["quiz", "Practice quiz"], ["test", "Timed test"]].map(([k, l]) => <button key={k} className={`btn ${kind === k ? "btn-primary" : ""}`} onClick={() => setKind(k)} aria-pressed={kind === k}>{l}</button>)}</div></div>
        <div><label className="label" htmlFor="n">Number of questions: {n}</label><input id="n" type="range" min={3} max={20} value={n} onChange={e => setN(+e.target.value)} className="w-full" /></div>
        <div><span className="label">Question type</span><div className="flex flex-wrap gap-2">{[["mcq", "MCQ"], ["short", "Short answer"], ["long", "Long answer"]].map(([k, l]) => <button key={k} className={`btn ${types.includes(k) ? "btn-primary" : ""}`} aria-pressed={types.includes(k)} onClick={() => tog(types, k, setTypes)}>{l}</button>)}</div></div>
        <div><span className="label">Marks</span><div className="flex gap-2">{[2, 5, 10].map(m => <button key={m} className={`btn ${marks.includes(m) ? "btn-primary" : ""}`} aria-pressed={marks.includes(m)} onClick={() => tog(marks, m, setMarks)}>{m} marks</button>)}</div></div>
        <div><label className="label" htmlFor="df">Difficulty</label><select id="df" className="input" value={diff} onChange={e => setDiff(e.target.value)}>{["any", "easy", "medium", "hard"].map(d => <option key={d}>{d}</option>)}</select></div>
        <div className="flex items-end"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={adaptive} onChange={e => setAdaptive(e.target.checked)} />Adaptive: favour my weak topics</label></div>
        <div className="md:col-span-2"><span className="label">Topics (none selected = all)</span><div className="flex flex-wrap gap-1.5">{topics.map(t => <button key={t.id} className={`chip ${sel.includes(t.id) ? "!border-teal !bg-teal-soft !text-teal" : ""}`} aria-pressed={sel.includes(t.id)} onClick={() => tog(sel, t.id, setSel)}>{t.name}</button>)}</div></div>
      </div>
      <ErrorBox msg={err} />
      <button className="btn btn-primary" onClick={go} disabled={busy} data-testid="start-quiz">{busy ? "Preparing..." : "Generate"}</button>
    </div>
  );
}

function Take({ quiz, onDone }: { quiz: any; onDone: (r: any) => void }) {
  const { bump } = useApp();
  const [ans, setAns] = useState<Record<string, any>>({});
  const [left, setLeft] = useState<number | null>(quiz.timed_seconds);
  const start = useRef(Date.now());
  const { busy, err, run } = useAsync();
  const submit = () => run(async () => { const r = await api(`/quiz/${quiz.id}/submit`, { body: { answers: ans, elapsed_seconds: (Date.now() - start.current) / 1000 } }); bump(); onDone(r); });
  const sub = useRef(submit); sub.current = submit;
  useEffect(() => { if (left === null) return; if (left <= 0) { sub.current(); return; } const t = setTimeout(() => setLeft(left - 1), 1000); return () => clearTimeout(t); }, [left]);
  const answered = Object.keys(ans).filter(k => ans[k] !== "" && ans[k] !== undefined).length;
  return (
    <div className="space-y-4">
      <div className="card sticky top-0 z-10 flex flex-wrap items-center gap-3 p-3"><span className="text-sm">{answered}/{quiz.questions.length} answered - {quiz.total_marks} marks</span>
        {left !== null && <span className="chip mono" role="timer"><Timer className="mr-1 h-3 w-3" />{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span>}
        <button className="btn btn-primary ml-auto" onClick={submit} disabled={busy} data-testid="submit-quiz">Submit</button></div>
      <ErrorBox msg={err} />
      {quiz.questions.map((q: any, i: number) => (
        <fieldset key={q.id} className="card p-4" data-testid="q-card"><legend className="sr-only">Question {i + 1}</legend>
          <div className="mb-2 flex flex-wrap gap-2 text-xs text-muted"><span>Q{i + 1}</span><span className="chip">{q.type}</span><span className="chip">{q.marks} marks</span><span className="chip">{q.difficulty}</span></div>
          <p className="font-medium">{q.question}</p>
          {q.type === "mcq" ? <div className="mt-2 space-y-2">{q.options.map((o: string, j: number) => (
            <label key={j} className={`flex cursor-pointer items-start gap-2 rounded-lg border p-2 text-sm ${ans[q.id] === j ? "border-teal bg-teal-soft" : "border-line hover:bg-sunk"}`}><input type="radio" name={q.id} className="mt-1" checked={ans[q.id] === j} onChange={() => setAns({ ...ans, [q.id]: j })} />{o}</label>))}</div>
            : <textarea className="input mt-2 min-h-[120px]" placeholder="Write your answer" aria-label={`Answer for question ${i + 1}`} value={ans[q.id] ?? ""} onChange={e => setAns({ ...ans, [q.id]: e.target.value })} />}
        </fieldset>))}
    </div>
  );
}

function Results({ r, onAgain }: { r: any; onAgain: () => void }) {
  return (
    <div className="space-y-4" data-testid="results">
      <div className="card p-5"><h2 className="text-2xl">Score: {r.result.score} / {r.result.total} ({r.result.percent}%)</h2>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">{r.result.by_topic.map((t: any) => <div key={t.topic_id} className="flex justify-between rounded-lg bg-sunk p-2 text-sm"><span>{t.name}</span><span className={t.accuracy < 0.6 ? "text-bad" : "text-good"}>{pct(t.accuracy)}</span></div>)}</div></div>
      {r.weak_in_this_quiz.length > 0 && <div className="card border-warn/40 p-4" data-testid="weak"><h3 className="text-lg">Weak topics identified</h3><ul className="mt-1 list-disc pl-5 text-sm">{r.weak_in_this_quiz.map((w: any) => <li key={w.topic_id}>{w.name} ({pct(w.accuracy)})</li>)}</ul></div>}
      {r.remediation && <div className="card p-4"><h3 className="text-lg">Re-explanation: {r.remediation.topic_name}</h3><p className="text-sm text-muted">{r.remediation.advice}</p>
        {r.remediation.tutor.sections.slice(0, 2).map((s: any, i: number) => <div key={i} className="mt-2"><b className="text-sm">{s.heading}</b>{s.body && <p className="prose-read !text-[15px]">{s.body}</p>}{s.bullets && <ul className="list-disc pl-5 text-sm">{s.bullets.map((b: string, j: number) => <li key={j}>{b}</li>)}</ul>}</div>)}</div>}
      <div className="card p-4" data-testid="what-changed"><h3 className="text-lg">What changed</h3>
        <ul className="mt-1 space-y-1 text-sm">{r.deltas?.map((d: any) => <li key={d.topic_id}>{d.name}: mastery {pct(d.before)} to <b>{pct(d.after)}</b> ({d.status})</li>)}</ul>
        {r.recommendation?.topic_name && <p className="mt-2 text-sm"><b>Next:</b> {r.recommendation.action} {r.recommendation.topic_name}. {r.recommendation.why?.[0]}</p>}
        {r.plan_summary && <p className="mt-1 text-sm text-muted">Study plan rebuilt: {r.plan_summary.planned_minutes} min over {r.plan_summary.days} days. {r.plan_summary.added?.length ? `Added: ${r.plan_summary.added.slice(0, 3).join("; ")}.` : ""}</p>}
        {r.revision && <p className="mt-1 text-sm text-muted">{r.revision.flashcards_added} flashcard(s) added from missed questions.</p>}</div>
      <h3 className="text-lg">Review</h3>
      {r.grades.map((g: any, i: number) => (
        <div key={i} className="card p-4 text-sm"><div className="mb-1 flex items-center gap-2"><span className={`chip ${g.correct ? "!border-good !text-good" : "!border-bad !text-bad"}`}>{g.type === "mcq" ? (g.correct ? "correct" : "wrong") : `${Math.round(g.score * 100)}%`}</span><span className="chip">{g.grader}</span></div>
          {g.type === "mcq" ? <p>Correct answer: <b>{g.correct_text}</b>. {g.explanation}</p> : <><p>{g.feedback}</p><details className="mt-1"><summary className="cursor-pointer text-teal">Model answer</summary><p className="prose-read mt-1 !text-[15px]">{g.model_answer}</p></details></>}</div>))}
      <Events events={r.events} />
      <div className="flex gap-2"><button className="btn btn-primary" onClick={onAgain}>New quiz</button><Link className="btn" to="/progress">Open progress</Link><Link className="btn" to="/plan">Open study plan</Link></div>
    </div>
  );
}

function Flashcards() {
  const { subject, profile, bump } = useApp();
  const [d, setD] = useState<any>(null); const [flip, setFlip] = useState(false); const { busy, err, run } = useAsync();
  const load = () => api(`/flashcards/due?profile_id=${profile}&subject_id=${subject}`).then(setD);
  useEffect(() => { load(); }, [subject, profile]);
  const build = () => run(async () => { await api("/flashcards/build", { body: { profile_id: profile, subject_id: subject } }); load(); });
  const rate = (r: number) => run(async () => { await api(`/flashcards/${d.cards[0].id}/review`, { body: { profile_id: profile, rating: r } }); setFlip(false); bump(); load(); });
  if (!d) return <Spinner />;
  const c = d.cards[0];
  return (
    <div className="space-y-3"><p className="text-sm text-muted">{d.total} cards in your deck, {d.due} due. Spaced repetition (SM-2 style): ratings reschedule each card. Weak topics are used first when building the deck.</p>
      <ErrorBox msg={err} /><button className="btn" onClick={build} disabled={busy}><Layers className="h-4 w-4" />Add cards for my weakest topics</button>
      {c ? <div className="flip" data-testid="flashcard"><div className={`flip-inner ${flip ? "is-flipped" : ""}`}>
          <div className="flip-face card min-h-[240px] p-7" style={{ visibility: flip ? "hidden" : "visible", transition: "visibility 0s .3s" }} aria-hidden={flip}>
            <p className="eyebrow">Question</p><p className="prose-read mt-2 whitespace-pre-line">{c.front}</p>
            <button className="btn btn-primary mt-4" onClick={() => setFlip(true)} tabIndex={flip ? -1 : 0}>Show answer</button></div>
          <div className="flip-face flip-back card min-h-[240px] p-7" style={{ visibility: flip ? "visible" : "hidden", transition: "visibility 0s .3s", background: "rgb(var(--teal-soft))" }} aria-hidden={!flip}>
            <p className="eyebrow">Answer</p><p className="prose-read mt-2 whitespace-pre-line">{c.back}</p>
            <div className="mt-4 flex flex-wrap gap-2">{[["Again", 0], ["Hard", 1], ["Good", 2], ["Easy", 3]].map(([l, v]) => <button key={l as string} tabIndex={flip ? 0 : -1} className="btn" onClick={() => rate(v as number)}>{l}</button>)}</div></div>
        </div></div>
        : <Empty title={d.total ? "All caught up" : "No flashcards yet"} hint="Cards are created from topic key points and from questions you miss." />}
    </div>
  );
}

function Bank() {
  const { subject } = useApp();
  const [topic, setTopic] = useState(""); const [type, setType] = useState(""); const [diff, setDiff] = useState(""); const [marks, setMarks] = useState("");
  const [topics, setTopics] = useState<any[]>([]); const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/subjects/${subject}/topics`).then(setTopics); }, [subject]);
  useEffect(() => { const q = new URLSearchParams(); if (topic) q.set("topic", topic); if (type) q.set("type", type); if (diff) q.set("difficulty", diff); if (marks) q.set("marks", marks); q.set("limit", "40"); api(`/subjects/${subject}/questions?${q}`).then(setData); }, [subject, topic, type, diff, marks]);
  const sel = (v: string, set: (s: string) => void, opts: string[][], label: string) => <label className="text-xs"><span className="label">{label}</span><select className="input" value={v} onChange={e => set(e.target.value)}><option value="">all</option>{opts.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>;
  return (<div className="space-y-3"><div className="grid gap-2 sm:grid-cols-4">{sel(topic, setTopic, topics.map(t => [t.id, t.name]), "Topic")}{sel(type, setType, [["mcq", "MCQ"], ["short", "Short"], ["long", "Long"]], "Type")}{sel(diff, setDiff, [["easy", "easy"], ["medium", "medium"], ["hard", "hard"]], "Difficulty")}{sel(marks, setMarks, [["2", "2"], ["5", "5"], ["10", "10"]], "Marks")}</div>
    {data && <><p className="text-sm text-muted">{data.total} match. {data.disclaimer}</p><ul className="space-y-2">{data.questions.map((q: any) => <li key={q.id} className="card p-3 text-sm"><div className="mb-1 flex gap-2"><span className="chip">{q.type}</span><span className="chip">{q.marks}m</span><span className="chip">{q.difficulty}</span><span className="chip">{q.topic_id}</span></div>{q.question}</li>)}</ul></>}</div>);
}

export default function Practice() {
  const [tab, setTab] = useState("quiz"); const [quiz, setQuiz] = useState<any>(null); const [res, setRes] = useState<any>(null);
  return (
    <div className="space-y-4">
      <PageHead eyebrow="Test yourself" title="Practice" tone="blue" seed={4} sub={<>Adaptive quizzes, timed tests, flashcards and the question bank.</>} />
      <Tabs tabs={[{ id: "quiz", label: "Quiz & tests" }, { id: "cards", label: "Flashcards" }, { id: "bank", label: "Question bank" }]} value={tab} onChange={setTab} />
      {tab === "quiz" && (res ? <Results r={res} onAgain={() => { setRes(null); setQuiz(null); }} /> : quiz ? <Take quiz={quiz} onDone={setRes} /> : <Builder onStart={setQuiz} />)}
      {tab === "cards" && <Flashcards />}{tab === "bank" && <Bank />}
    </div>
  );
}
