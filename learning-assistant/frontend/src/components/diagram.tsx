import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from "lucide-react";

export function useStepper(count: number) {
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(false);
  useEffect(() => { setI(0); setPlaying(false); }, [count]);
  useEffect(() => {
    if (!playing) return;
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const t = setTimeout(() => { if (i >= count - 1) setPlaying(false); else setI(i + 1); }, reduce ? 1600 : 1100);
    return () => clearTimeout(t);
  }, [playing, i, count]);
  return { i, setI, playing, setPlaying };
}

export function Controls({ s, count }: { s: ReturnType<typeof useStepper>; count: number }) {
  return (
    <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Step controls">
      <button className="btn" onClick={() => s.setI(Math.max(0, s.i - 1))} disabled={s.i === 0} aria-label="Previous step"><ChevronLeft className="h-4 w-4" /></button>
      <button className="btn btn-primary" onClick={() => { if (s.i >= count - 1) s.setI(0); s.setPlaying(!s.playing); }} aria-label={s.playing ? "Pause" : "Play"} data-testid="play">{s.playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}{s.playing ? "Pause" : "Play"}</button>
      <button className="btn" onClick={() => s.setI(Math.min(count - 1, s.i + 1))} disabled={s.i >= count - 1} aria-label="Next step" data-testid="next"><ChevronRight className="h-4 w-4" /></button>
      <button className="btn btn-quiet" onClick={() => { s.setI(0); s.setPlaying(false); }} aria-label="Restart"><RotateCcw className="h-4 w-4" /></button>
      <input type="range" min={0} max={Math.max(0, count - 1)} value={s.i} onChange={e => s.setI(+e.target.value)} className="min-w-[120px] flex-1" aria-label="Step slider" />
      <span className="text-sm text-muted" data-testid="step-count">Step {Math.min(s.i + 1, count)} / {count}</span>
    </div>
  );
}

export type Msg = { from: number; to: number; label: string; note?: string; dashed?: boolean; side?: string };

/** Generic sequence diagram: reveals messages up to `upto` (inclusive). */
export function Sequence({ actors, msgs, upto }: { actors: string[]; msgs: Msg[]; upto: number }) {
  const W = 760, top = 50, gap = 54, x = (a: number) => 70 + a * ((W - 140) / Math.max(1, actors.length - 1));
  const H = top + msgs.length * gap + 30;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[560px]" role="img" aria-label={`Sequence diagram, ${msgs.length} messages`}>
      <defs>
        <marker id="sq" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="rgb(var(--teal))" /></marker>
        <marker id="sqm" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="rgb(var(--muted))" /></marker>
      </defs>
      {actors.map((a, i) => (
        <g key={i}>
          <rect x={x(i) - 55} y={8} width={110} height={26} rx={6} fill="rgb(var(--sunk))" stroke="rgb(var(--line))" />
          <text x={x(i)} y={26} textAnchor="middle" fontSize="12" fill="rgb(var(--ink))">{a}</text>
          <line x1={x(i)} y1={36} x2={x(i)} y2={H - 10} stroke="rgb(var(--line))" strokeDasharray="4 4" />
        </g>
      ))}
      {msgs.map((m, k) => {
        if (k > upto) return null;
        const y = top + k * gap + 14, cur = k === upto, x1 = x(m.from), x2 = x(m.to), self = m.from === m.to;
        const col = cur ? "rgb(var(--teal))" : "rgb(var(--muted))";
        return (
          <g key={k} opacity={cur ? 1 : 0.65}>
            {self
              ? <path d={`M${x1},${y} h28 v18 h-28`} fill="none" stroke={col} strokeWidth={cur ? 2 : 1.2} markerEnd={`url(#${cur ? "sq" : "sqm"})`} />
              : <line x1={x1} y1={y} x2={x2} y2={y} stroke={col} strokeWidth={cur ? 2.2 : 1.2} strokeDasharray={m.dashed ? "6 4" : undefined} markerEnd={`url(#${cur ? "sq" : "sqm"})`} />}
            <text x={self ? x1 + 34 : (x1 + x2) / 2} y={self ? y + 4 : y - 6} textAnchor={self ? "start" : "middle"} fontSize="12" fontWeight={cur ? 600 : 400} fill="rgb(var(--ink))">{m.label}</text>
            {m.side && <text x={self ? x1 + 34 : (x1 + x2) / 2} y={y + 16} textAnchor={self ? "start" : "middle"} fontSize="10" fill="rgb(var(--muted))">{m.side}</text>}
          </g>
        );
      })}
    </svg>
  );
}

export function Narration({ title, text }: { title?: string; text: string }) {
  return <div className="rounded-lg border border-line bg-sunk p-3 text-sm" aria-live="polite" data-testid="narration">{title && <b className="mr-1">{title}</b>}{text}</div>;
}
