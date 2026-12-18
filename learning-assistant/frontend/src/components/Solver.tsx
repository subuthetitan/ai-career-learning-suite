import { useState } from "react";
import { api } from "../api";
import { ErrorBox, Note, useAsync } from "./ui";

const SOLVERS: Record<string, { label: string; fields: { k: string; label: string; def: string; type?: string }[] }> = {
  subnet: { label: "Subnet details (network, broadcast, hosts)", fields: [{ k: "cidr", label: "Address/prefix", def: "192.168.10.77/26" }] },
  subnet_split: { label: "Divide a network into subnets", fields: [{ k: "cidr", label: "Network", def: "192.168.10.0/24" }, { k: "parts", label: "Number of subnets", def: "4", type: "number" }] },
  vlsm: { label: "VLSM allocation", fields: [{ k: "cidr", label: "Block", def: "172.16.0.0/22" }, { k: "hosts", label: "Hosts needed (comma separated)", def: "400,200,100,50" }] },
  crc: { label: "CRC remainder and codeword", fields: [{ k: "data", label: "Data bits", def: "1101011011" }, { k: "generator", label: "Generator", def: "10011" }] },
  checksum: { label: "Internet checksum", fields: [{ k: "words", label: "16-bit hex words", def: "4500,003C,1C46,4000,4006,0000,AC10,0A63,AC10,0A0C" }] },
  delay: { label: "Transmission and propagation delay", fields: [{ k: "length_bits", label: "Packet length (bits)", def: "8000", type: "number" }, { k: "rate_bps", label: "Rate (bps)", def: "1000000", type: "number" }, { k: "distance_m", label: "Distance (m)", def: "2000000", type: "number" }] },
  window: { label: "Sliding-window utilisation", fields: [{ k: "frame_bits", label: "Frame (bits)", def: "1000", type: "number" }, { k: "rate_bps", label: "Rate (bps)", def: "1000000", type: "number" }, { k: "rtt_s", label: "RTT (s)", def: "0.049", type: "number" }, { k: "window", label: "Window size", def: "1", type: "number" }] },
};

export default function Solver() {
  const [kind, setKind] = useState("subnet");
  const [vals, setVals] = useState<Record<string, string>>({});
  const [free, setFree] = useState("");
  const [res, setRes] = useState<any>(null);
  const { busy, err, run } = useAsync();
  const sv = SOLVERS[kind];
  const val = (k: string, d: string) => vals[kind + k] ?? d;
  const go = () => run(async () => {
    const params: any = {};
    sv.fields.forEach(f => { const v = val(f.k, f.def); params[f.k] = f.type === "number" ? Number(v) : f.k === "hosts" ? v.split(",").map(Number) : f.k === "words" ? v.split(",").map(x => x.trim()) : v; });
    setRes(await api("/solve", { body: { kind, params } }));
  });
  const goFree = () => run(async () => setRes(await api("/solve", { body: { question: free } })));
  const r = res?.result;
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="space-y-4">
        <div className="card space-y-3 p-4">
          <div><label className="label" htmlFor="sk">Problem type</label><select id="sk" className="input" value={kind} onChange={e => { setKind(e.target.value); setRes(null); }}>{Object.entries(SOLVERS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}</select></div>
          {sv.fields.map(f => <div key={f.k}><label className="label" htmlFor={"f" + f.k}>{f.label}</label><input id={"f" + f.k} className="input mono" value={val(f.k, f.def)} onChange={e => setVals({ ...vals, [kind + f.k]: e.target.value })} /></div>)}
          <button className="btn btn-primary" onClick={go} disabled={busy} data-testid="solve-btn">Solve step by step</button>
        </div>
        <div className="card space-y-2 p-4"><label className="label" htmlFor="ff">Or describe it in words</label>
          <input id="ff" className="input" value={free} placeholder="Divide 192.168.10.0/24 into 4 subnets" onChange={e => setFree(e.target.value)} />
          <button className="btn" onClick={goFree} disabled={busy || free.length < 5}>Detect and solve</button></div>
      </div>
      <div className="space-y-3">
        <ErrorBox msg={err} />
        {res ? <div className="card space-y-3 p-4" data-testid="solver-out"><h3 className="text-base font-semibold">Answer</h3>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">{Object.entries(r).filter(([, v]) => typeof v !== "object").map(([k, v]) => <><dt className="text-muted">{k.replace(/_/g, " ")}</dt><dd className="mono break-all">{String(v)}</dd></>)}</dl>
          {Array.isArray(r.subnets) && <div className="overflow-x-auto"><table className="w-full text-xs"><thead><tr className="text-left text-muted"><th>#</th><th>Network</th><th>Hosts</th><th>Broadcast</th></tr></thead><tbody>{r.subnets.map((s: any) => <tr key={s.index} className="mono"><td>{s.index}</td><td>{s.network}</td><td>{s.first_host} - {s.last_host}</td><td>{s.broadcast}</td></tr>)}</tbody></table></div>}
          {Array.isArray(r.allocations) && <div className="overflow-x-auto"><table className="w-full text-xs"><thead><tr className="text-left text-muted"><th>Need</th><th>Network</th><th>Range</th></tr></thead><tbody>{r.allocations.map((s: any, i: number) => <tr key={i} className="mono"><td>{s.requested_hosts}</td><td>{s.network}</td><td>{s.first_host} - {s.last_host}</td></tr>)}</tbody></table></div>}
          <h3 className="text-base font-semibold">Steps</h3><ol className="list-decimal space-y-1 pl-5 text-sm">{res.steps.map((s: string, i: number) => <li key={i}>{s}</li>)}</ol>
          <p className="text-xs text-muted">{res.computed_by}</p></div> : <Note>Every number here is computed by Python solvers that are unit-tested against independent computations. A language model never does the arithmetic.</Note>}
      </div>
    </div>
  );
}
