import { useEffect, useState } from "react";
import { api } from "../api";
import { useApp } from "../store";
import { ErrorBox, Note, useAsync } from "./ui";
import { Events } from "./Events";

export default function Socratic({ topic }: { topic: string }) {
  const { subject, profile, bump } = useApp();
  const [log, setLog] = useState<{ role: "tutor" | "you" | "note"; text: string }[]>([]);
  const [turn, setTurn] = useState(0);
  const [reply, setReply] = useState("");
  const [done, setDone] = useState(false);
  const [events, setEvents] = useState<any[]>([]);
  const [reex, setReex] = useState<any>(null);
  const { busy, err, run } = useAsync();
  const start = () => run(async () => {
    setDone(false); setTurn(0); setReex(null);
    const r = await api("/tutor/socratic", { body: { profile_id: profile, subject_id: subject, topic_id: topic, turn: 0 } });
    setLog([{ role: "tutor", text: r.socratic.question }]); setEvents(r.events);
  });
  useEffect(() => { setLog([]); setDone(false); }, [topic]);
  const send = () => run(async () => {
    const mine = reply; setReply("");
    setLog(l => [...l, { role: "you", text: mine }]);
    const r = await api("/tutor/socratic", { body: { profile_id: profile, subject_id: subject, topic_id: topic, reply: mine, turn } });
    const s = r.socratic; setTurn(s.turn); setEvents(r.events); setReex(r.remediation); bump();
    const ev = s.evaluation;
    setLog(l => [...l, { role: "note", text: `${r.understood ? "Understood" : "Not yet"}: you covered ${ev.matched.length} of ${ev.matched.length + ev.missed.length} key points (deterministic key-point check). ${s.feedback}` },
      ...(s.next ? [{ role: "tutor" as const, text: s.next.question }] : [])]);
    if (s.finished) setDone(true);
  });
  return (
    <div className="space-y-3">
      {!log.length && <div className="card p-5"><p className="prose-read">The tutor will ask you questions first and adapt to your answers. Up to four turns.</p><button className="btn btn-primary mt-3" onClick={start} disabled={busy || !topic} data-testid="socratic-start">Start questioning</button></div>}
      <ErrorBox msg={err} />
      <div className="space-y-2" aria-live="polite">{log.map((m, i) => (
        <div key={i} className={`rounded-xl p-3 text-sm ${m.role === "tutor" ? "card" : m.role === "you" ? "ml-8 bg-teal-soft" : "bg-sunk text-muted"}`}>
          <div className="mb-0.5 text-xs font-medium uppercase text-muted">{m.role === "tutor" ? "Tutor" : m.role === "you" ? "You" : "Evaluation"}</div><p className="prose-read !text-[15px]">{m.text}</p></div>))}</div>
      {reex && <div className="card border-warn/40 p-4"><h3 className="text-base font-semibold">Let us look at it another way ({reex.mode})</h3>
        {reex.prerequisite_gap?.length > 0 && <Note tone="warn">Prerequisite check: {reex.advice}</Note>}
        <div className="mt-2 space-y-2">{reex.tutor.sections.slice(0, 2).map((s: any, i: number) => <div key={i}><b className="text-sm">{s.heading}</b>{s.body && <p className="prose-read !text-[15px]">{s.body}</p>}{s.bullets && <ul className="list-disc pl-5 text-sm">{s.bullets.map((b: string, j: number) => <li key={j}>{b}</li>)}</ul>}</div>)}</div></div>}
      {log.length > 0 && !done && (
        <form className="flex gap-2" onSubmit={e => { e.preventDefault(); if (reply.trim()) send(); }}>
          <label className="sr-only" htmlFor="sr">Your answer</label>
          <textarea id="sr" className="input min-h-[80px]" value={reply} onChange={e => setReply(e.target.value)} placeholder="Answer in your own words" data-testid="socratic-reply" />
          <button className="btn btn-primary self-end" disabled={busy || !reply.trim()}>Reply</button></form>)}
      {done && <Note>Dialogue complete (bounded at 4 turns). Your mastery for this topic was updated each turn.<button className="btn ml-3" onClick={start}>Restart</button></Note>}
      <Events events={events} />
    </div>
  );
}
