import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CalendarCheck, Compass } from "lucide-react";
import { api, pct } from "../api";
import { useApp } from "../store";
import { CountUp, Empty, ErrorBox, MasteryBar, Ring, Spinner } from "../components/ui";
import { Galaxy, Hero3D } from "../components/Scenes";
import { Safe3D } from "../lib3d";

export default function Today() {
  const { subject, profile, tick, theme } = useApp();
  const [p, setP] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [g, setG] = useState<any>(null);
  const [sel, setSel] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setP(null); setErr(null);
    Promise.all([api(`/progress?profile_id=${profile}&subject_id=${subject}`), api(`/plan?profile_id=${profile}&subject_id=${subject}`)])
      .then(([a, b]) => { setP(a); setPlan(b); }).catch(e => setErr(e.message));
    api(`/subjects/${subject}/graph?profile_id=${profile}`).then(setG).catch(() => setG(null));
  }, [subject, profile, tick]);
  if (err) return <ErrorBox msg={err} />;
  if (!p) return <div className="space-y-4"><div className="shimmer h-24 rounded-2xl" /><div className="shimmer h-72 rounded-3xl" /><Spinner label="Loading your workspace" /></div>;
  const rec = p.recommendation;
  const today = new Date().toISOString().slice(0, 10);
  const due = (plan?.sessions ?? []).filter((s: any) => s.status === "planned" && s.day <= today).slice(0, 4);
  const node = g?.nodes?.find((n: any) => n.id === sel);
  const galaxyFallback = <Link to="/map" className="stage flex h-full min-h-[200px] items-center justify-center p-6 text-center text-sm text-muted">3D view unavailable here. Open the concept map for the 2D version.</Link>;
  const hr = new Date().getHours(); const greet = hr < 12 ? "Good morning" : hr < 18 ? "Good afternoon" : "Good evening";
  return (
    <div className="space-y-6">
      <section className="relative isolate overflow-hidden rounded-[28px] p-7 text-white md:p-10" style={{ background: "linear-gradient(125deg, #0a1f2e 0%, #0c4651 52%, #0d6a6c 100%)", boxShadow: "0 30px 60px -30px rgba(8,40,50,.65)" }}>
        <div className="absolute inset-y-0 right-0 -z-10 hidden w-[58%] sm:block" aria-hidden><Safe3D fallback={null} height="100%"><Hero3D /></Safe3D></div>
        <div className="absolute -left-20 -top-24 -z-10 h-72 w-72 rounded-full bg-[#ff8a65] opacity-20 blur-3xl" aria-hidden />
        <div className="max-w-xl">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#8fe9dc]">{new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}</p>
          <h1 className="mt-2 font-serif text-5xl font-semibold leading-none md:text-7xl">Today</h1>
          <p className="mt-4 text-lg text-white/80">{greet}, {p.profile.name.split(" ")[0]}. <span className="text-white">Average mastery {pct(p.average_mastery)}</span> across {p.topic_count} topics; {p.topics_with_evidence} have evidence.</p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            {[["Mastery", Math.round(p.average_mastery * 100), "%"], ["With evidence", p.topics_with_evidence, `/${p.topic_count}`], ["Answers", p.total_attempts, ""]].map(([k, v, suf]) => (
              <div key={k as string} className="rounded-2xl border border-white/15 bg-white/10 px-4 py-2.5 backdrop-blur"><div className="text-[10px] uppercase tracking-wider text-white/70">{k}</div><div className="font-serif text-3xl font-semibold leading-tight"><CountUp value={v as number} />{suf}</div></div>))}
          </div>
        </div>
      </section>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
        <section className="card relative flex flex-col justify-between overflow-hidden p-7" style={{ background: "linear-gradient(160deg, rgb(var(--coral-soft)) 0%, rgb(var(--surface)) 55%)" }} aria-labelledby="next">
          <div>
            <div className="flex items-center gap-2 text-coral"><Compass className="h-4 w-4" aria-hidden /><h2 id="next" className="!font-sans text-xs font-semibold uppercase tracking-[0.14em]">What to do next</h2></div>
            {rec.topic_id ? (<>
              <p className="mt-3 font-serif text-3xl font-semibold leading-tight md:text-4xl">{rec.action === "learn" ? "Learn" : rec.action === "practice" ? "Practise" : "Revise"}: <span className="text-coral">{rec.topic_name}</span></p>
              <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-muted" data-testid="why">{rec.why.map((w: string, i: number) => <li key={i}>{w}</li>)}</ul>
            </>) : <Empty title="No topics yet" hint={rec.why?.[0]} action={<Link className="btn btn-primary" to="/library">Open library</Link>} />}
          </div>
          {rec.topic_id && <div className="mt-6 flex flex-wrap gap-2">
            <Link className="btn btn-primary" to={`/ask?topic=${rec.topic_id}`}>Study with tutor <ArrowRight className="h-4 w-4" /></Link>
            <Link className="btn" to={`/practice?topic=${rec.topic_id}`}>Practise this topic</Link></div>}
        </section>
        <section aria-label="Knowledge galaxy" className="relative flex min-h-[300px] flex-col gap-2">
          {g && <Safe3D fallback={galaxyFallback} height={400}>
            <Galaxy nodes={g.nodes} edges={g.edges} selected={sel} onSelect={setSel} height={400} theme={theme} compact />
          </Safe3D>}
          <div className="pointer-events-none absolute left-5 top-4 text-xs font-semibold uppercase tracking-[0.14em] text-muted">Knowledge galaxy</div>
          <div className="card flex items-center gap-2 !rounded-xl px-3 py-2 text-sm">
            {node ? <><span className="min-w-0 flex-1 truncate font-medium">{node.name} <span className="text-muted">{node.attempts ? pct(node.mastery) : "no evidence"}</span></span>
              <Link className="btn btn-primary !min-h-0 !px-3 !py-1" to={`/ask?topic=${node.id}`}>Study</Link><Link className="btn !min-h-0 !px-3 !py-1" to={`/practice?topic=${node.id}`}>Practise</Link></>
              : <><span className="flex-1 text-muted">Click a sphere: size and colour show mastery.</span><Link className="btn btn-quiet !min-h-0 !px-3 !py-1" to="/map">Full map</Link></>}
          </div>
        </section>
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        <section className="card p-6"><h2 className="flex items-center gap-2 text-xl"><CalendarCheck className="h-4 w-4 text-teal" aria-hidden />Today's study sessions</h2>
          {due.length ? <ul className="mt-3 space-y-2">{due.map((s: any) => <li key={s.id} className="flex items-center justify-between rounded-xl bg-sunk p-3 text-sm"><span>{s.topic_name} <span className="chip ml-1">{s.kind}</span></span><span className="text-muted">{s.minutes} min</span></li>)}</ul>
            : <div className="mt-4 flex flex-col items-center gap-3 rounded-2xl bg-sunk/60 p-6 text-center"><svg width="64" height="64" viewBox="0 0 64 64" aria-hidden><rect x="8" y="12" width="48" height="44" rx="10" fill="rgb(var(--teal-soft))" stroke="rgb(var(--teal))" strokeWidth="2" /><path d="M8 26 H56" stroke="rgb(var(--teal))" strokeWidth="2" /><circle cx="22" cy="40" r="4" fill="rgb(var(--coral))" /><circle cx="34" cy="40" r="4" fill="rgb(var(--teal))" opacity=".6" /><circle cx="46" cy="40" r="4" fill="rgb(var(--teal))" opacity=".3" /></svg><p className="text-sm text-muted">Nothing scheduled for today.</p><Link className="btn btn-primary" to="/plan">Generate a study plan</Link></div>}
        </section>
        <section className="card p-6"><h2 className="text-xl">Weakest areas</h2>
          {p.weak.length ? <ul className="mt-3 space-y-3">{p.weak.map((w: any) => <li key={w.topic_id} className="text-sm"><div className="mb-1 flex justify-between"><span>{w.name}</span><span className="mono text-muted">{pct(w.mastery)}</span></div><MasteryBar m={w.mastery} /></li>)}</ul>
            : <p className="mt-2 text-sm text-muted">No weak topics yet. Take a quiz to create evidence.</p>}
        </section>
      </div>
      <section className="card p-6"><h2 className="text-xl">Suggested path through the app</h2>
        <ol className="mt-3 grid list-none gap-2 text-sm sm:grid-cols-2 lg:grid-cols-3">
          {[["/library", "Upload a study document"], ["/ask", "Ask a grounded question"], ["/practice", "Take an adaptive quiz"], ["/progress", "See weak topics"], ["/plan", "Watch the study plan update"], ["/agents", "Inspect agent activity"]].map(([to, l], i) => (
            <li key={to}><Link className="tilt flex items-center gap-3 rounded-xl border border-line bg-sunk/60 p-3 hover:border-teal" to={to}><span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal font-semibold text-paper">{i + 1}</span>{l}</Link></li>))}
        </ol></section>
    </div>
  );
}
