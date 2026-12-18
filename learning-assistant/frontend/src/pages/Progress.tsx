import { useEffect, useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Activity, Clock, Layers, Target } from "lucide-react";
import { api, pct } from "../api";
import { useApp } from "../store";
import { CountUp, ErrorBox, MasteryBar, Note, Spinner, Spark, useAsync, PageHead, Ring } from "../components/ui";
import { Tower3D } from "../components/Scenes";
import { Safe3D, useCan3D } from "../lib3d";

export default function Progress() {
  const { subject, profile, bump, tick, theme } = useApp();
  const can3d = useCan3D();
  const [p, setP] = useState<any>(null);
  const { busy, err, run } = useAsync();
  const load = () => api(`/progress?profile_id=${profile}&subject_id=${subject}`).then(setP);
  useEffect(() => { setP(null); load(); }, [subject, profile, tick]);
  if (!p) return <Spinner />;
  const data = p.topics.map((t: any) => { const m = p.mastery[t.id]; return { name: t.name, id: t.id, mastery: Math.round(m.mastery * 100), attempts: m.attempts, status: m.status, minutes: m.study_minutes, conf: m.confidence }; });
  const narrow = typeof window !== "undefined" && window.innerWidth < 640;
  const clip = (n: string) => { const m = narrow ? 17 : 36; return n.length > m ? n.slice(0, m - 1) + "\u2026" : n; };
  const col = (d: any) => d.attempts === 0 ? "#8a8f8c" : d.mastery < 45 ? "#b5463d" : d.mastery < 70 ? "#c08a24" : "#2f8a5b";
  const setConf = (tid: string, v: number) => run(async () => { await api("/confidence", { body: { profile_id: profile, subject_id: subject, topic_id: tid, level: v } }); bump(); });
  const reset = () => run(async () => { if (confirm(profile === "demo" ? "Reset the demo learner to its synthetic starting data?" : "Clear ALL progress for this profile?")) { await api(`/profiles/${profile}/reset`, { method: "POST" }); bump(); } });
  return (
    <div className="space-y-5">
      <PageHead eyebrow="Evidence, not guesses" title="Learning progress" tone="coral" seed={6} sub="Mastery is evidence-weighted (difficulty) and decays toward a neutral prior with a 21-day half-life.">
        <button className="btn" onClick={reset} disabled={busy}>{profile === "demo" ? "Reset demo data" : "Clear my progress"}</button></PageHead>
      <ErrorBox msg={err} />
      {p.profile.demo ? <Note tone="warn">This is the synthetic demo learner. Its history is generated sample data, not real activity.</Note> : null}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="kpis">{[
        ["Average mastery", Math.round(p.average_mastery * 100), "%", Target, "teal", p.history.map((h: any) => h.accuracy)],
        ["Topics with evidence", p.topics_with_evidence, `/${p.topic_count}`, Layers, "blue", []],
        ["Answers recorded", p.total_attempts, "", Activity, "coral", p.history.map((h: any) => h.attempts ?? h.n ?? h.accuracy)],
        ["Study minutes", Math.round(p.study_minutes), "", Clock, "teal", []]].map(([k, v, suf, Ic, tone, sp]: any) => (
        <div key={k} className="card tilt relative overflow-hidden p-5">
          <div className="flex items-center justify-between"><span className="flex h-9 w-9 items-center justify-center rounded-xl" style={{ background: `rgb(var(--${tone === "coral" ? "coral" : tone === "blue" ? "blue" : "teal"}) / .14)`, color: `rgb(var(--${tone === "coral" ? "coral" : tone === "blue" ? "blue" : "teal"}))` }}><Ic className="h-5 w-5" aria-hidden /></span><Spark data={sp} color={tone === "coral" ? "var(--coral)" : "var(--teal)"} /></div>
          <div className="mt-3 text-[11px] font-semibold uppercase tracking-wider text-muted">{k}</div>
          <div className="font-serif text-4xl font-semibold leading-tight"><CountUp value={v} /><span className="text-xl text-muted">{suf}</span></div></div>))}</div>
      <section className="card overflow-hidden p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 p-6 pb-2"><div><h2 className="text-2xl">Mastery towers</h2><p className="text-sm text-muted">One column per topic; height is mastery. Drag to orbit.</p></div><Ring value={p.average_mastery} size={92} label="Average mastery" /></div>
        {can3d && <div className="px-3 pb-3"><Safe3D fallback={null} height={360}><Tower3D nodes={data.map((d: any) => ({ id: d.id, name: d.name, mastery: d.mastery / 100, attempts: d.attempts }))} theme={theme} /></Safe3D></div>}
      </section>
      <section className="card p-6"><h2 className="text-2xl">Mastery by topic</h2>
        <ul className="mt-4 grid gap-x-8 gap-y-3 md:grid-cols-2" role="list" aria-label="Mastery per topic">{data.map((d: any) => (
          <li key={d.id} className="group"><div className="mb-1 flex items-baseline justify-between gap-3 text-sm"><span className="truncate font-medium">{d.name}</span><span className="mono text-xs text-muted">{d.attempts ? `${d.mastery}%` : "no evidence"}</span></div>
            <div className="h-3 overflow-hidden rounded-full bg-sunk" title={`${d.attempts} attempts, ${d.status}`}><div className="h-full rounded-full transition-[width] duration-700" style={{ width: `${Math.max(4, d.mastery)}%`, opacity: d.attempts ? 1 : 0.4, background: d.attempts === 0 ? "rgb(var(--muted))" : d.mastery < 45 ? "linear-gradient(90deg, rgb(var(--coral)), rgb(var(--bad)))" : d.mastery < 70 ? "linear-gradient(90deg, rgb(var(--warn)), rgb(var(--coral)))" : "linear-gradient(90deg, rgb(var(--teal)), rgb(var(--good)))" }} /></div></li>))}</ul>
        <p className="mt-4 text-xs text-muted">Faded: no evidence yet (only the 30% prior). Coral below 45%, amber below 70%, teal-green above.</p></section>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="card p-4"><h2 className="mb-2 text-lg">Accuracy over time</h2>{p.history.length > 1 ? <div className="h-56"><ResponsiveContainer><AreaChart data={p.history} margin={{ left: -12, right: 8, top: 8 }}><defs><linearGradient id="acc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="rgb(var(--teal))" stopOpacity={0.45} /><stop offset="1" stopColor="rgb(var(--teal))" stopOpacity={0} /></linearGradient></defs><CartesianGrid vertical={false} stroke="rgb(var(--line))" strokeOpacity={0.6} /><XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fill: "rgb(var(--muted))", fontSize: 11 }} /><YAxis domain={[0, 1]} tickLine={false} axisLine={false} tickFormatter={(v: number) => `${v * 100}%`} tick={{ fill: "rgb(var(--muted))", fontSize: 11 }} /><Tooltip contentStyle={{ background: "rgb(var(--surface))", border: "1px solid rgb(var(--line))", borderRadius: 12, boxShadow: "0 10px 30px -10px rgba(0,0,0,.3)" }} /><Area type="monotone" dataKey="accuracy" stroke="rgb(var(--teal))" strokeWidth={3} fill="url(#acc)" dot={{ r: 3, fill: "rgb(var(--teal))" }} /></AreaChart></ResponsiveContainer></div> : <p className="text-sm text-muted">Answer questions on at least two different days to see a trend.</p>}</section>
        <section className="card p-4"><h2 className="mb-2 text-lg">Weak topics and repeated errors</h2>
          {p.weak.length ? <ul className="space-y-3">{p.weak.map((w: any) => <li key={w.topic_id} className="text-sm"><div className="flex justify-between"><span>{w.name}</span><span className="text-muted">{pct(w.mastery)}</span></div><MasteryBar m={w.mastery} /></li>)}</ul> : <p className="text-sm text-muted">None yet.</p>}
          {p.error_tags.length > 0 && <><h3 className="mt-4 text-sm font-semibold">Repeated error patterns</h3><ul className="mt-1 flex flex-wrap gap-1.5">{p.error_tags.map((e: any, i: number) => <li key={i} className="chip !text-ink">{e.error_tag} x{e.n}</li>)}</ul></>}</section></div>
      <section className="card p-4"><h2 className="text-lg">Recommended next step</h2><p className="font-serif text-xl">{p.recommendation.action} {p.recommendation.topic_name}</p><ul className="mt-1 list-disc pl-5 text-sm text-muted">{p.recommendation.why?.map((w: string, i: number) => <li key={i}>{w}</li>)}</ul></section>
      <section className="card p-4"><h2 className="text-lg">Confidence self-assessment</h2><p className="mb-2 text-sm text-muted">How sure do you feel? Your confidence counts as a small amount of evidence (it never outweighs real answers).</p>
        <div className="grid gap-2 sm:grid-cols-2">{data.slice(0, 40).map((d: any) => <label key={d.id} className="flex items-center gap-2 text-sm"><span className="w-40 shrink-0 truncate">{d.name}</span><input type="range" min={0} max={4} defaultValue={d.conf == null ? 2 : Math.round(d.conf * 4)} onMouseUp={e => setConf(d.id, +(e.target as HTMLInputElement).value / 4)} onKeyUp={e => setConf(d.id, +(e.target as HTMLInputElement).value / 4)} className="w-full" aria-label={`Confidence in ${d.name}`} /></label>)}</div></section>
    </div>
  );
}
