import { ReactNode, useState } from "react";
import { Loader2, AlertTriangle, Info } from "lucide-react";

export const Spinner = ({ label = "Working" }: { label?: string }) => (
  <span role="status" className="inline-flex items-center gap-2 text-sm text-muted"><Loader2 className="h-4 w-4 animate-spin" aria-hidden />{label}...</span>
);
export const ErrorBox = ({ msg }: { msg: string | null }) => msg ? (
  <div role="alert" className="flex items-start gap-2 rounded-lg border border-bad/40 bg-bad/10 p-3 text-sm text-bad"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /><span>{msg}</span></div>
) : null;
export const Note = ({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "warn" }) => (
  <div className={`flex items-start gap-2 rounded-lg border p-3 text-sm ${tone === "warn" ? "border-warn/40 bg-warn/10 text-ink" : "border-line bg-sunk text-muted"}`}>
    <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /><div>{children}</div>
  </div>
);
export const Empty = ({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) => (
  <div className="rounded-2xl border border-dashed border-line p-8 text-center"><svg width="48" height="48" viewBox="0 0 48 48" className="mx-auto mb-2" aria-hidden><circle cx="12" cy="34" r="5" fill="rgb(var(--teal))" opacity=".8"/><circle cx="36" cy="34" r="5" fill="rgb(var(--blue))" opacity=".8"/><circle cx="24" cy="12" r="6" fill="rgb(var(--coral))"/><path d="M12 34 L24 12 L36 34 Z" fill="none" stroke="rgb(var(--muted))" strokeDasharray="3 3"/></svg><p className="font-serif text-xl">{title}</p>{hint && <p className="mx-auto mt-1 max-w-md text-sm text-muted">{hint}</p>}{action && <div className="mt-4">{action}</div>}</div>
);
export function Tabs({ tabs, value, onChange }: { tabs: { id: string; label: string }[]; value: string; onChange: (v: string) => void }) {
  return (
    <div role="tablist" className="flex flex-wrap gap-1">
      {tabs.map(t => <button key={t.id} role="tab" aria-selected={value === t.id} className="tabbtn" onClick={() => onChange(t.id)}>{t.label}</button>)}
    </div>
  );
}
export const masteryColor = (m: number, attempts = 1) => attempts === 0 ? "rgb(var(--muted))" : m < 0.45 ? "rgb(var(--bad))" : m < 0.7 ? "rgb(var(--warn))" : "rgb(var(--good))";
export const MasteryBar = ({ m, attempts = 1 }: { m: number; attempts?: number }) => (
  <div className="h-2.5 w-full overflow-hidden rounded-full bg-sunk" role="img" aria-label={`mastery ${Math.round(m * 100)} percent${attempts === 0 ? ", no evidence yet" : ""}`}>
    <div className="h-full rounded-full transition-[width] duration-700" style={{ width: `${Math.max(3, m * 100)}%`, background: attempts === 0 ? "rgb(var(--muted))" : m < 0.45 ? "linear-gradient(90deg, rgb(var(--coral)), rgb(var(--bad)))" : m < 0.7 ? "linear-gradient(90deg, rgb(var(--warn)), rgb(var(--coral)))" : "linear-gradient(90deg, rgb(var(--teal)), rgb(var(--good)))", opacity: attempts === 0 ? 0.5 : 1 }} />
  </div>
);
export function useAsync() {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const run = async <T,>(fn: () => Promise<T>): Promise<T | undefined> => {
    setBusy(true); setErr(null);
    try { return await fn(); } catch (e: any) { setErr(e.message || "Something went wrong"); } finally { setBusy(false); }
  };
  return { busy, err, run, setErr };
}
export const ModeTag = ({ offline }: { offline: boolean }) => (
  <span className={`chip ${offline ? "" : "border-teal/50 text-teal"}`}>{offline ? "offline / simulated" : "live AI"}</span>
);
export function Ring({ value, size = 132, label, sub }: { value: number; size?: number; label: string; sub?: string }) {
  const r = size / 2 - 11, c = 2 * Math.PI * r, v = Math.max(0, Math.min(1, value));
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${Math.round(v * 100)} percent`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <defs><linearGradient id="ringg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="rgb(var(--teal))" /><stop offset="1" stopColor="rgb(var(--coral))" /></linearGradient></defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgb(var(--sunk))" strokeWidth="11" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="url(#ringg)" strokeWidth="11" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v)} style={{ transition: "stroke-dashoffset 1s cubic-bezier(.3,.7,.2,1)" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center"><span className="font-serif text-3xl font-semibold leading-none">{Math.round(v * 100)}<span className="text-base">%</span></span>{sub && <span className="mt-1 text-[10px] uppercase tracking-wider text-muted">{sub}</span>}</div>
    </div>
  );
}

/* ---------- second-pass visual primitives ---------- */
import { useEffect as useEff, useRef as useRf } from "react";
import { animate } from "framer-motion";

export function CountUp({ value, suffix = "", className }: { value: number; suffix?: string; className?: string }) {
  const ref = useRf<HTMLSpanElement>(null);
  useEff(() => {
    const el = ref.current; if (!el) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = Math.round(value) + suffix; return; }
    const c = animate(0, value, { duration: 0.9, ease: "easeOut", onUpdate: v => { el.textContent = Math.round(v) + suffix; } });
    return () => c.stop();
  }, [value, suffix]);
  return <span ref={ref} className={className}>{Math.round(value)}{suffix}</span>;
}

export function Spark({ data, w = 96, h = 32, color = "var(--teal)" }: { data: number[]; w?: number; h?: number; color?: string }) {
  if (data.length < 2) return <svg width={w} height={h} aria-hidden><line x1="0" x2={w} y1={h - 3} y2={h - 3} stroke={`rgb(${color} / .35)`} strokeDasharray="3 4" strokeWidth="2" /></svg>;
  const mn = Math.min(...data), mx = Math.max(...data), rg = mx - mn || 1;
  const pts = data.map((d, i) => [(i / (data.length - 1)) * (w - 4) + 2, h - 4 - ((d - mn) / rg) * (h - 8)]);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
  return (
    <svg width={w} height={h} aria-hidden>
      <defs><linearGradient id="spk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={`rgb(${color})`} stopOpacity=".35" /><stop offset="1" stopColor={`rgb(${color})`} stopOpacity="0" /></linearGradient></defs>
      <path d={`${path} L${w - 2},${h} L2,${h} Z`} fill="url(#spk)" />
      <path d={path} fill="none" stroke={`rgb(${color})`} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={pts[pts.length - 1][0]} cy={pts[pts.length - 1][1]} r="3" fill={`rgb(${color})`} />
    </svg>
  );
}

const TONES: Record<string, string> = {
  teal: "from-teal-soft via-surface to-surface", coral: "from-coral-soft via-surface to-surface", blue: "from-[rgb(var(--blue)/0.14)] via-surface to-surface", ink: "from-sunk via-surface to-surface",
};
/** Editorial page header: eyebrow, big serif title, subtitle, tinted gradient, constellation motif. */
export function PageHead({ eyebrow, title, sub, tone = "teal", seed = 1, children }: { eyebrow: string; title: string; sub?: ReactNode; tone?: string; seed?: number; children?: ReactNode }) {
  const pts = Array.from({ length: 7 }, (_, i) => { const a = Math.sin(seed * 12.9 + i * 4.1) * 43758.5; const b = Math.sin(seed * 78.2 + i * 1.7) * 24634.6; return [20 + (a - Math.floor(a)) * 260, 14 + (b - Math.floor(b)) * 120]; });
  return (
    <header className={`relative overflow-hidden rounded-3xl border border-line bg-gradient-to-br ${TONES[tone] ?? TONES.teal} p-7 md:p-9`}>
      <svg className="pointer-events-none absolute -right-4 top-0 hidden h-full w-[340px] opacity-70 lg:block" viewBox="0 0 300 150" preserveAspectRatio="xMaxYMid meet" aria-hidden>
        {pts.slice(1).map((p, i) => <line key={i} x1={pts[i][0]} y1={pts[i][1]} x2={p[0]} y2={p[1]} stroke="rgb(var(--teal))" strokeOpacity=".25" strokeWidth="1.2" />)}
        {pts.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={i % 3 === 0 ? 7 : 4} fill={i % 3 === 0 ? "rgb(var(--coral))" : "rgb(var(--teal))"} fillOpacity={i % 3 === 0 ? 0.85 : 0.5} />)}
      </svg>
      <div className="relative max-w-2xl"><p className="eyebrow">{eyebrow}</p><h1 className="mt-1.5 font-serif text-4xl font-semibold leading-[1.05] md:text-5xl">{title}</h1>{sub && <div className="mt-3 text-[15px] text-muted md:text-base">{sub}</div>}</div>
      {children && <div className="relative mt-5">{children}</div>}
    </header>
  );
}
