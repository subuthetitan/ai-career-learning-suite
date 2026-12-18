import { useEffect, useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import { Controls, Narration, useStepper } from "../components/diagram";
import { ErrorBox, useAsync } from "../components/ui";
import { Toggle } from "./Sequences";
import { Bits3D, Window3D } from "../components/Scenes";
import { Safe3D, useCan3D } from "../lib3d";
import { useApp } from "../store";

export function Sliding() {
  const [proto, setProto] = useState("gbn");
  const [win, setWin] = useState(4);
  const [frames, setFrames] = useState(8);
  const [lost, setLost] = useState<number[]>([2]);
  const [r, setR] = useState<any>(null);
  const { err, run } = useAsync();
  const can3dW = useCan3D(); const { theme } = useApp(); const [w3, setW3] = useState(false);
  useEffect(() => { run(async () => setR((await api("/solve", { body: { kind: "sliding_window", params: { protocol: proto, frames, window: win, lost } } })).result)); }, [proto, win, frames, lost]);
  const rounds = r?.rounds ?? [];
  const s = useStepper(rounds.length || 1);
  const cur = rounds[s.i];
  const col = (f: number) => {
    const e = cur?.events.find((x: any) => x.frame === f);
    if (e) return e.event === "sent-ok" ? "rgb(var(--good))" : e.event === "sent-lost" ? "rgb(var(--bad))" : "rgb(var(--warn))";
    return f < (cur?.base_before ?? 0) ? "rgb(var(--teal))" : "rgb(var(--line))";
  };
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <Toggle v={proto} set={setProto} opts={[["gbn", "Go-Back-N"], ["sr", "Selective Repeat"]]} />
        <label className="text-sm">Window <input type="number" min={1} max={8} className="input !w-20" value={win} onChange={e => setWin(Math.max(1, Math.min(8, +e.target.value)))} /></label>
        <label className="text-sm">Frames <input type="number" min={4} max={16} className="input !w-20" value={frames} onChange={e => setFrames(Math.max(4, Math.min(16, +e.target.value)))} /></label>
      </div>
      <div><span className="label">Frames lost on first transmission (toggle)</span>
        <div className="flex flex-wrap gap-1">{Array.from({ length: frames }, (_, f) => <button key={f} className={`btn !min-h-0 !px-2 !py-1 ${lost.includes(f) ? "btn-primary" : ""}`} aria-pressed={lost.includes(f)} onClick={() => setLost(lost.includes(f) ? lost.filter(x => x !== f) : [...lost, f])}>{f}</button>)}</div></div>
      <ErrorBox msg={err} />
      {r && <>
        <Controls s={s} count={rounds.length} />
        {can3dW && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={w3} onChange={e => setW3(e.target.checked)} data-testid="win-3d" />Show 3D window view</label>}
        {w3 && can3dW && <Safe3D fallback={null} height={260}><Window3D theme={theme} window={cur ? [cur.window[0], cur.window[cur.window.length - 1]] : null} states={Array.from({ length: frames }, (_, f) => { const e = cur?.events.find((x: any) => x.frame === f); return e ? (e.event === "sent-ok" ? "ok" : e.event === "sent-lost" ? "lost" : "discarded") : f < (cur?.base_before ?? 0) ? "acked" : "idle"; })} /></Safe3D>}
        <div className="overflow-x-auto rounded-2xl border border-line bg-surface p-3">
          <svg viewBox={`0 0 ${frames * 54 + 20} 110`} className="w-full" style={{ minWidth: frames * 40 }} role="img" aria-label="Frames and sender window">
            {Array.from({ length: frames }, (_, f) => <g key={f}><rect x={10 + f * 54} y={30} width={46} height={36} rx={6} fill={col(f)} opacity={0.9} /><text x={33 + f * 54} y={53} textAnchor="middle" fontSize="13" fill="#fff" fontWeight={600}>{f}</text></g>)}
            {cur && <rect x={8 + cur.window[0] * 54} y={24} width={cur.window.length * 54 - 2} height={48} rx={8} fill="none" stroke="rgb(var(--ink))" strokeWidth={2.5} />}
            <text x={10} y={95} fontSize="11" fill="rgb(var(--muted))">outlined = sender window; teal = acknowledged; green = delivered; red = lost; amber = discarded (out of order)</text>
          </svg>
        </div>
        {cur && <Narration title={`Round ${cur.round}.`} text={`Window [${cur.window[0]}..${cur.window[cur.window.length - 1]}]. ${cur.events.map((e: any) => `frame ${e.frame}: ${e.event.replace(/-/g, " ")}`).join("; ")}. ${cur.timeout ? "A loss causes a timeout; " + (proto === "gbn" ? "everything from the base is resent." : "only the missing frame is resent.") : "The window slides forward."} Base moves ${cur.base_before} to ${cur.base_after}.`} />}
        <p className="text-sm text-muted">Total transmissions: {r.total_transmissions} for {frames} frames (efficiency {(r.efficiency * 100).toFixed(0)}%). Computed by the deterministic simulator.</p>
      </>}
    </div>
  );
}

export function Crc() {
  const [data, setData] = useState("1101011011");
  const [gen, setGen] = useState("10011");
  const [r, setR] = useState<any>(null);
  const { err, run } = useAsync();
  useEffect(() => {
    if (/^[01]+$/.test(data) && /^1[01]+$/.test(gen)) run(async () => setR(await api("/solve", { body: { kind: "crc", params: { data, generator: gen } } })));
    else setR(null);
  }, [data, gen]);
  const steps = r?.steps ?? [];
  const s = useStepper(steps.length || 1);
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-3">
        <label className="text-sm">Data bits <input className="input mono !w-56" value={data} onChange={e => setData(e.target.value.trim())} /></label>
        <label className="text-sm">Generator <input className="input mono !w-40" value={gen} onChange={e => setGen(e.target.value.trim())} /></label>
      </div>
      {!r && !err && <p className="text-sm text-warn">Enter binary data and a binary generator that starts with 1.</p>}
      <ErrorBox msg={err} />
      {r && <>
        <Controls s={s} count={steps.length} />
        <div className="rounded-lg border border-line bg-surface p-3"><div className="mono overflow-x-auto text-sm leading-7" data-testid="crc-lines">
          {steps.slice(0, s.i + 1).map((l: string, i: number) => <div key={i} className={i === s.i ? "font-semibold text-teal" : "text-muted"}>{i + 1}. {l}</div>)}</div></div>
        {s.i === steps.length - 1 && <Narration title="Result." text={`Remainder ${r.result.remainder}; transmit ${r.result.codeword}. The receiver divides the received codeword by ${gen}; a zero remainder means no error was detected.`} />}
      </>}
    </div>
  );
}

export function Subnet() {
  const [cidr, setCidr] = useState("192.168.10.77/26");
  const [parts, setParts] = useState(4);
  const [r, setR] = useState<any>(null);
  const [sp, setSp] = useState<any>(null);
  const { err, run } = useAsync();
  const can3d = useCan3D(); const { theme } = useApp();
  useEffect(() => {
    run(async () => {
      setR(await api("/solve", { body: { kind: "subnet", params: { cidr } } }));
      setSp(await api("/solve", { body: { kind: "subnet_split", params: { cidr, parts } } }).catch(() => null));
    });
  }, [cidr, parts]);
  const res = r?.result;
  const pre = res?.prefix ?? 0;
  const bits = (b: string) => b.replace(/\./g, "").split("");
  const row = (label: string, b: string) => (
    <div className="flex items-center gap-2"><span className="w-24 shrink-0 text-xs text-muted">{label}</span>
      <div className="flex flex-wrap">{bits(b).map((c, i) => <span key={i} className={`mono flex h-7 w-5 items-center justify-center border text-xs ${i < pre ? "border-teal/60 bg-teal-soft text-teal" : "border-line bg-sunk text-muted"} ${i % 8 === 7 ? "mr-2" : ""}`}>{c}</span>)}</div></div>);
  const and = res ? res.binary_address.split("").map((c: string, i: number) => c === "." ? "." : (c === "1" && res.binary_mask[i] === "1" ? "1" : "0")).join("") : "";
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-3">
        <label className="text-sm">Address/prefix <input className="input mono !w-56" value={cidr} onChange={e => setCidr(e.target.value)} /></label>
        <label className="text-sm">Split into <input type="number" min={2} max={64} className="input !w-24" value={parts} onChange={e => setParts(Math.max(2, +e.target.value))} /> subnets</label>
      </div>
      <ErrorBox msg={err} />
      {res && <div className="space-y-3">
        <div className="space-y-1 overflow-x-auto rounded-lg border border-line bg-surface p-3" data-testid="bits">
          {row("Address", res.binary_address)}{row("Mask", res.binary_mask)}{row("AND = network", and)}
          <p className="pt-1 text-xs text-muted">Teal = the {pre} network bits kept by the mask; grey = the {32 - pre} host bits.</p></div>
        {can3d && <details className="card p-3" open><summary className="cursor-pointer text-sm font-semibold">3D bit blocks (address, mask, network)</summary>
          <div className="mt-2"><Safe3D fallback={null} height={340}><Bits3D address={res.binary_address} mask={res.binary_mask} network={and} prefix={pre} theme={theme} /></Safe3D></div></details>}
        <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm sm:grid-cols-4">{[["Network", res.network], ["Broadcast", res.broadcast], ["First host", res.first_host], ["Last host", res.last_host], ["Mask", res.mask], ["Wildcard", res.wildcard], ["Usable hosts", res.usable_hosts], ["Class", res.class]].map(([k, v]) => <div key={k as string}><dt className="text-xs text-muted">{k}</dt><dd className="mono">{String(v)}</dd></div>)}</dl>
        <ol className="list-decimal space-y-1 pl-5 text-sm text-muted">{r.steps.map((x: string, i: number) => <li key={i}>{x}</li>)}</ol>
        {sp && <div><h3 className="mb-1 text-base font-semibold">Split into {sp.result.subnet_count} subnets of /{sp.result.new_prefix}</h3><p className="mb-1 text-xs text-muted">{sp.steps.join(" ")}</p>
          <div className="max-h-56 overflow-auto"><table className="w-full text-xs"><thead><tr className="text-left text-muted"><th>#</th><th>Network</th><th>Usable range</th><th>Broadcast</th></tr></thead>
            <tbody>{sp.result.subnets.map((x: any) => <tr key={x.index} className="mono"><td>{x.index}</td><td>{x.network}</td><td>{x.first_host} - {x.last_host}</td><td>{x.broadcast}</td></tr>)}</tbody></table></div></div>}
      </div>}
    </div>
  );
}

const NODES: Record<string, [number, number]> = { A: [60, 100], B: [200, 30], C: [200, 170], D: [380, 30], E: [380, 170], F: [520, 100] };
const EDGES: [string, string, number][] = [["A", "B", 4], ["A", "C", 2], ["B", "C", 1], ["B", "D", 5], ["C", "D", 8], ["C", "E", 10], ["D", "E", 2], ["D", "F", 6], ["E", "F", 3]];

export function Routing() {
  const [algo, setAlgo] = useState("dijkstra");
  const [src, setSrc] = useState("A");
  const [r, setR] = useState<any>(null);
  const { err, run } = useAsync();
  const graph = useMemo(() => { const g: any = {}; Object.keys(NODES).forEach(n => g[n] = {}); EDGES.forEach(([a, b, w]) => { g[a][b] = w; g[b][a] = w; }); return g; }, []);
  useEffect(() => { run(async () => setR(await api("/solve", { body: { kind: algo, params: { graph, source: src } } }))); }, [algo, src]);
  const rounds = r?.result.rounds ?? [];
  const s = useStepper(rounds.length || 1);
  const cur = rounds[s.i];
  const visited = new Set<string>(algo === "dijkstra" ? rounds.slice(0, s.i + 1).map((x: any) => x.visit) : []);
  const dist = cur?.dist ?? {};
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <Toggle v={algo} set={setAlgo} opts={[["dijkstra", "Dijkstra (link state)"], ["bellman_ford", "Bellman-Ford (distance vector)"]]} />
        <label className="text-sm">Source <select className="input !w-20" value={src} onChange={e => setSrc(e.target.value)}>{Object.keys(NODES).map(n => <option key={n}>{n}</option>)}</select></label>
      </div>
      <ErrorBox msg={err} />
      {r && <>
        <Controls s={s} count={rounds.length} />
        <div className="grid gap-3 lg:grid-cols-[600px_1fr]">
          <div className="overflow-x-auto rounded-lg border border-line bg-surface">
            <svg viewBox="0 0 600 210" className="w-full min-w-[420px]" role="img" aria-label="Network graph with link costs">
              {EDGES.map(([a, b, w]) => { const A = NODES[a], B = NODES[b]; return <g key={a + b}><line x1={A[0]} y1={A[1]} x2={B[0]} y2={B[1]} stroke="rgb(var(--line))" strokeWidth={2} /><text x={(A[0] + B[0]) / 2} y={(A[1] + B[1]) / 2 - 4} fontSize="12" fill="rgb(var(--muted))" textAnchor="middle">{w}</text></g>; })}
              {Object.entries(NODES).map(([n, [x, y]]) => (
                <g key={n}><circle cx={x} cy={y} r={20} fill={visited.has(n) || n === src ? "rgb(var(--teal-soft))" : "rgb(var(--surface))"} stroke={cur?.visit === n ? "rgb(var(--teal))" : "rgb(var(--muted))"} strokeWidth={cur?.visit === n ? 3.5 : 1.5} />
                  <text x={x} y={y + 4} textAnchor="middle" fontSize="13" fontWeight={600} fill="rgb(var(--ink))">{n}</text>
                  <text x={x} y={y + 36} textAnchor="middle" fontSize="11" className="mono" fill="rgb(var(--teal))">{dist[n] == null ? "inf" : dist[n]}</text></g>))}
            </svg>
          </div>
          <div className="space-y-2">
            {cur && <Narration title={algo === "dijkstra" ? `Visit ${cur.visit}.` : `Iteration ${cur.iteration}.`} text={algo === "dijkstra" ? `Settle ${cur.visit} (smallest tentative distance). Relaxed: ${cur.relaxed.join(", ") || "nothing"}.` : `Relax every edge once. Changed: ${cur.changed.join(", ") || "nothing, converged"}.`} />}
            <table className="w-full text-xs"><thead><tr className="text-left text-muted"><th>Node</th><th>Distance</th><th>Final path</th></tr></thead>
              <tbody>{Object.keys(NODES).map(n => <tr key={n} className="mono"><td>{n}</td><td>{dist[n] == null ? "inf" : dist[n]}</td><td>{s.i === rounds.length - 1 && r.result.paths ? r.result.paths[n]?.join(" > ") : ""}</td></tr>)}</tbody></table>
          </div>
        </div>
      </>}
    </div>
  );
}

export function Congestion() {
  const [variant, setVariant] = useState("reno");
  const [ss, setSs] = useState(16);
  const [ev, setEv] = useState<Record<number, string>>({ 9: "dupack", 16: "timeout" });
  const [r, setR] = useState<any>(null);
  const { err, run } = useAsync();
  useEffect(() => { run(async () => setR(await api("/solve", { body: { kind: "congestion", params: { variant, rounds: 22, ssthresh: ss, loss_events: ev } } }))); }, [variant, ss, ev]);
  const series = r?.result.series ?? [];
  const s = useStepper(series.length || 1);
  const cur = series[s.i];
  const cycle = (n: number) => {
    const order: Record<string, string | undefined> = { undefined: "dupack", dupack: "timeout", timeout: undefined };
    const v = order[String(ev[n])];
    const c = { ...ev };
    if (v) c[n] = v; else delete c[n];
    setEv(c);
  };
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <Toggle v={variant} set={setVariant} opts={[["tahoe", "Tahoe"], ["reno", "Reno"]]} />
        <label className="text-sm">Initial ssthresh <input type="number" min={2} max={40} className="input !w-24" value={ss} onChange={e => setSs(Math.max(2, +e.target.value))} /></label>
      </div>
      <div><span className="label">Loss events: click a round to cycle none, D (3 duplicate ACKs), T (timeout)</span>
        <div className="flex flex-wrap gap-1">{Array.from({ length: 22 }, (_, i) => i + 1).map(n => <button key={n} className={`btn !min-h-0 !px-2 !py-1 text-xs ${ev[n] === "timeout" ? "!border-bad !text-bad" : ev[n] ? "!border-warn !text-warn" : ""}`} aria-label={`Round ${n}: ${ev[n] ?? "no loss"}`} onClick={() => cycle(n)}>{n}{ev[n] === "timeout" ? " T" : ev[n] ? " D" : ""}</button>)}</div></div>
      <ErrorBox msg={err} />
      {r && <>
        <Controls s={s} count={series.length} />
        <div className="h-64 rounded-lg border border-line bg-surface p-2" role="img" aria-label="Congestion window over time">
          <ResponsiveContainer><LineChart data={series.slice(0, s.i + 1)} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--line))" />
            <XAxis dataKey="round" type="number" domain={[1, 22]} tick={{ fill: "rgb(var(--muted))", fontSize: 11 }} />
            <YAxis tick={{ fill: "rgb(var(--muted))", fontSize: 11 }} />
            <Tooltip contentStyle={{ background: "rgb(var(--surface))", border: "1px solid rgb(var(--line))", borderRadius: 8 }} />
            <Line dataKey="cwnd" stroke="rgb(var(--teal))" strokeWidth={2.5} dot isAnimationActive={false} />
            <Line dataKey="ssthresh" stroke="rgb(var(--warn))" strokeDasharray="5 4" dot={false} isAnimationActive={false} />
            {cur && <ReferenceDot x={cur.round} y={cur.cwnd} r={6} fill="rgb(var(--teal))" stroke="none" />}
          </LineChart></ResponsiveContainer>
        </div>
        {cur && <Narration title={`Round ${cur.round}: cwnd ${cur.cwnd}, ssthresh ${cur.ssthresh}, ${cur.phase}.`}
          text={cur.event ? (cur.event === "timeout" ? "Timeout: ssthresh = cwnd/2 and cwnd resets to 1 (slow start)." : variant === "tahoe" ? "Triple duplicate ACK: Tahoe behaves like a timeout (cwnd = 1)." : "Triple duplicate ACK: Reno fast recovery, cwnd = ssthresh = cwnd/2.") + " The values shown are for the round in which loss was detected; the reaction takes effect in the next round."
            : cur.phase === "slow-start" ? "Slow start: cwnd doubles each RTT until it reaches ssthresh." : "Congestion avoidance: cwnd grows by 1 MSS per RTT."} />}
        <p className="text-xs text-muted">Teal line: cwnd. Dashed amber: ssthresh. Computed per RTT by the solver (simplified model, units of MSS).</p>
      </>}
    </div>
  );
}
