import { useSearchParams } from "react-router-dom";
import { PageHead } from "../components/ui";
import { Handshake, Dns, Ftp, Http, Layers } from "../diagrams/Sequences";
import { Sliding, Crc, Subnet, Routing, Congestion } from "../diagrams/Algorithmic";

const LIST: [string, string, () => JSX.Element][] = [
  ["handshake", "TCP handshake and teardown", Handshake], ["dns", "DNS lookup", Dns], ["ftp", "FTP control and data", Ftp], ["http", "HTTP request/response", Http],
  ["sliding", "Sliding window (GBN / SR)", Sliding], ["crc", "CRC computation", Crc], ["subnet", "Subnetting bits", Subnet],
  ["routing", "Routing: Dijkstra / Bellman-Ford", Routing], ["congestion", "TCP congestion control", Congestion], ["layers", "OSI vs TCP/IP encapsulation", Layers],
];

export default function Diagrams() {
  const [p, setP] = useSearchParams();
  const want = p.get("d");
  const cur = LIST.find(x => x[0] === want) ?? LIST[0];
  const V = cur[2];
  return (
    <div className="space-y-4">
      <PageHead eyebrow="Watch it happen" title="Interactive diagrams" tone="teal" seed={9} sub="Step through each protocol in 2D or as a 3D packet journey. Algorithmic states (CRC, subnetting, windows, routing, congestion) come from the backend solvers, not from canned pictures." />
      <div className="flex flex-wrap gap-1" role="tablist" aria-label="Diagram">
        {LIST.map(([k, l]) => <button key={k} role="tab" aria-selected={cur[0] === k} className="tabbtn" onClick={() => setP({ d: k })}>{l}</button>)}
      </div>
      <section className="card p-5 md:p-6" data-testid="diagram"><V /></section>
    </div>
  );
}
