import { useEffect, useState } from "react";
import { Check, CalendarClock, RefreshCw } from "lucide-react";
import { api } from "../api";
import { useApp } from "../store";
import { Empty, ErrorBox, Note, Spinner, useAsync, PageHead } from "../components/ui";

export default function Plan() {
  const { subject, profile, bump, tick } = useApp();
  const [plan, setPlan] = useState<any>(null);
  const [exam, setExam] = useState(""); const [mins, setMins] = useState(60);
  const [summary, setSummary] = useState<any>(null);
  const { busy, err, run } = useAsync();
  const load = () => api(`/plan?profile_id=${profile}&subject_id=${subject}`).then(p => { setPlan(p); setExam(p.profile.exam_date || ""); setMins(p.profile.daily_minutes); });
  useEffect(() => { setPlan(null); load(); }, [subject, profile, tick]);
  const gen = () => run(async () => {
    await api(`/profiles/${profile}`, { method: "PUT", body: { exam_date: exam || null, daily_minutes: mins } });
    const r = await api(`/plan/generate?profile_id=${profile}&subject_id=${subject}`, { method: "POST" });
    setSummary(r.summary); await load(); bump();
  });
  const done = (id: number) => run(async () => { const r = await api(`/plan/sessions/${id}/complete?profile_id=${profile}`, { method: "POST" }); setSummary(r.plan_summary); await load(); bump(); });
  const move = (id: number) => run(async () => { await api(`/plan/sessions/${id}/reschedule?profile_id=${profile}`, { method: "POST" }); await load(); });
  if (!plan) return <Spinner />;
  const days: Record<string, any[]> = {};
  plan.sessions.forEach((s: any) => (days[s.day] ||= []).push(s));
  return (
    <div className="space-y-5">
      <PageHead eyebrow="Roadmap to exam day" title="Study plan" tone="teal" seed={5} sub={<>A roadmap from your exam date, daily time, weak topics and prerequisite order. It rebuilds itself after every quiz or completed session.</>} />
      <div className="card flex flex-wrap items-end gap-4 p-5">
        <div><label className="label" htmlFor="ed">Exam date</label><input id="ed" type="date" className="input" value={exam} onChange={e => setExam(e.target.value)} data-testid="exam-date" /></div>
        <div><label className="label" htmlFor="dm">Minutes per day</label><input id="dm" type="number" min={15} max={600} step={5} className="input !w-32" value={mins} onChange={e => setMins(+e.target.value)} /></div>
        <button className="btn btn-primary" onClick={gen} disabled={busy} data-testid="gen-plan"><RefreshCw className="h-4 w-4" />Generate / rebuild</button>
        <div className="min-w-[180px] flex-1"><div className="mb-1 flex justify-between text-xs text-muted"><span>{plan.done}/{plan.total} sessions done</span><span>{plan.total ? Math.round(plan.done / plan.total * 100) : 0}%</span></div><div className="h-2.5 overflow-hidden rounded-full bg-sunk"><div className="h-full rounded-full" style={{ width: `${plan.total ? plan.done / plan.total * 100 : 0}%`, background: "linear-gradient(90deg, rgb(var(--teal)), rgb(var(--coral)))" }} /></div></div></div>
      <ErrorBox msg={err} />
      {summary && <Note><b>Plan updated.</b> {summary.planned_minutes} planned minutes over {summary.days} day(s){summary.time_constrained ? "; time is tight, so session lengths were scaled to prioritise weaker topics" : ""}.{summary.added?.length ? ` New: ${summary.added.slice(0, 4).join("; ")}.` : ""}{summary.removed?.length ? ` Dropped: ${summary.removed.slice(0, 4).join("; ")}.` : ""}</Note>}
      {plan.sessions.length === 0 ? <Empty title="No plan yet" hint="Choose an exam date and daily time, then generate." /> :
        <div className="space-y-3" data-testid="plan-list">{Object.entries(days).map(([day, ss]) => (
          <section key={day} className="card border-l-4 !border-l-teal p-5"><h2 className="flex items-center gap-2 text-base"><CalendarClock className="h-4 w-4 text-teal" aria-hidden />{new Date(day + "T00:00").toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}<span className="chip">{ss.reduce((a, s) => a + s.minutes, 0)} min</span></h2>
            <ul className="mt-2 space-y-2">{ss.map(s => (
              <li key={s.id} className={`flex flex-wrap items-center gap-2 rounded-lg bg-sunk p-2 text-sm ${s.status === "done" ? "opacity-60" : ""}`}>
                <span className="chip">{s.kind}</span><span className="font-medium">{s.topic_name}</span><span className="text-muted">{s.minutes} min</span>
                <span className="basis-full text-xs text-muted sm:basis-auto sm:flex-1">{s.reason}</span>
                {s.status === "planned" ? <><button className="btn !min-h-0 !py-1" onClick={() => done(s.id)} aria-label={`Mark ${s.topic_name} done`}><Check className="h-3 w-3" />Done</button><button className="btn !min-h-0 !py-1" onClick={() => move(s.id)}>Move to next day</button></> : <span className="chip">done</span>}</li>))}</ul></section>))}</div>}
    </div>
  );
}
