import { useEffect, useState } from "react";
import { api } from "../api";
import { Box } from "lucide-react";
import { Controls, Msg, Narration, Sequence, useStepper } from "../components/diagram";
import { Protocol3D } from "../components/Scenes";
import { Safe3D, useCan3D } from "../lib3d";
import { useApp } from "../store";

type NM = Msg & { note: string };

function Seq({ actors, msgs }: { actors: string[]; msgs: NM[] }) {
  const s = useStepper(msgs.length);
  const can3d = useCan3D();
  const { theme } = useApp();
  const [view, setView] = useState<"2d" | "3d">("2d");
  const flat = <div className="overflow-x-auto rounded-2xl border border-line bg-surface p-2"><Sequence actors={actors} msgs={msgs} upto={s.i} /></div>;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex-1"><Controls s={s} count={msgs.length} /></div>
        {can3d && <div className="flex gap-1 rounded-full bg-sunk p-1" role="group" aria-label="Diagram view">
          <button className={`tabbtn !min-h-0 !py-1 ${view === "2d" ? "!bg-ink !text-paper" : ""}`} aria-pressed={view === "2d"} onClick={() => setView("2d")}>Sequence</button>
          <button className={`tabbtn !min-h-0 !py-1 ${view === "3d" ? "!bg-ink !text-paper" : ""}`} aria-pressed={view === "3d"} onClick={() => setView("3d")} data-testid="view-3d"><Box className="mr-1 inline h-3.5 w-3.5" />3D network</button>
        </div>}
      </div>
      {view === "3d" ? <>
        <Safe3D fallback={flat} height={340}><Protocol3D actors={actors} msgs={msgs} step={s.i} theme={theme} /></Safe3D>
        <p className="text-xs text-muted">Drag to orbit. The packet follows the current step of the same message list as the sequence view.</p></> : flat}
      <Narration title={`${msgs[s.i].label}.`} text={msgs[s.i].note} />
    </div>
  );
}
export const Toggle = ({ v, set, opts }: { v: string; set: (s: string) => void; opts: string[][] }) => (
  <div className="flex gap-2" role="group">{opts.map(([k, l]) => <button key={k} className={`btn ${v === k ? "btn-primary" : ""}`} aria-pressed={v === k} onClick={() => set(k)}>{l}</button>)}</div>
);

export function Handshake() {
  const [mode, setMode] = useState("open");
  const [isn, setIsn] = useState({ c: 1000, s: 5000 });
  const [segs, setSegs] = useState<any[]>([]);
  useEffect(() => { api("/solve", { body: { kind: "handshake", params: { client_isn: isn.c, server_isn: isn.s } } }).then(r => setSegs(r.result.segments)).catch(() => {}); }, [isn]);
  const open: NM[] = segs.map((s, i) => ({
    from: s.from === "client" ? 0 : 1, to: s.to === "client" ? 0 : 1,
    label: `${s.flags}  seq=${s.seq}${s.ack !== null ? `  ack=${s.ack}` : ""}`,
    note: s.note + (i === 2 ? " The client is now ESTABLISHED; the server becomes ESTABLISHED when it receives this ACK." : ""),
  }));
  const u = isn.c + 501, v = isn.s + 301;
  const close: NM[] = [
    { from: 0, to: 1, label: `FIN  seq=${u}`, note: "The client has no more data: active close. FIN consumes one sequence number." },
    { from: 1, to: 0, label: `ACK  ack=${u + 1}`, note: "Server acknowledges the FIN. The client-to-server direction is closed (half-close); the server may still send data." },
    { from: 1, to: 0, label: `FIN  seq=${v}`, note: "Server finishes sending and closes its direction." },
    { from: 0, to: 1, label: `ACK  ack=${v + 1}`, note: "Client acknowledges and waits in TIME_WAIT for 2 x MSL so a lost final ACK can be resent and old segments die out." },
  ];
  const msgs = mode === "open" ? open : close;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <Toggle v={mode} set={setMode} opts={[["open", "Three-way handshake"], ["close", "Four-way teardown"]]} />
        {mode === "open" && <>
          <label className="text-sm">Client ISN <input type="number" className="input !w-28" value={isn.c} onChange={e => setIsn({ ...isn, c: +e.target.value })} /></label>
          <label className="text-sm">Server ISN <input type="number" className="input !w-28" value={isn.s} onChange={e => setIsn({ ...isn, s: +e.target.value })} /></label></>}
      </div>
      {msgs.length > 0 && <Seq key={mode + isn.c + isn.s} actors={["Client", "Server"]} msgs={msgs} />}
    </div>
  );
}

export function Dns() {
  const [m, setM] = useState("rec");
  const rec: NM[] = [
    { from: 0, to: 1, label: "Query www.example.com A?", note: "The host's stub resolver asks its configured recursive resolver and waits for a final answer." },
    { from: 1, to: 2, label: "Query (root)", note: "No cached answer, so the resolver asks a root server." },
    { from: 2, to: 1, label: "Referral: .com TLD servers", note: "Root servers do not know the address, only who handles .com." },
    { from: 1, to: 3, label: "Query (.com TLD)", note: "Ask a .com TLD server." },
    { from: 3, to: 1, label: "Referral: ns1.example.com", note: "The TLD returns the authoritative name server for example.com." },
    { from: 1, to: 4, label: "Query (authoritative)", note: "Ask the authoritative server." },
    { from: 4, to: 1, label: "A 93.184.216.34  TTL 3600", note: "The authoritative server answers. The resolver caches this for the TTL." },
    { from: 1, to: 0, label: "A 93.184.216.34", note: "The resolver returns the final answer to the client. Later lookups are served from cache until the TTL expires." },
  ];
  const iter: NM[] = [
    { from: 0, to: 2, label: "Query (root)", note: "Iterative from the client: the client itself asks the root server." },
    { from: 2, to: 0, label: "Referral: .com TLD", note: "The server does not recurse; it only refers the client onward." },
    { from: 0, to: 3, label: "Query (.com TLD)", note: "The client asks the TLD server." },
    { from: 3, to: 0, label: "Referral: ns1.example.com", note: "Another referral." },
    { from: 0, to: 4, label: "Query (authoritative)", note: "The client asks the authoritative server." },
    { from: 4, to: 0, label: "A 93.184.216.34", note: "Final answer. The client did the work of walking the hierarchy." },
  ];
  return (
    <div className="space-y-3">
      <Toggle v={m} set={setM} opts={[["rec", "Recursive resolver (typical)"], ["iter", "Fully iterative from client"]]} />
      <Seq key={m} actors={["Client", "Local resolver", "Root", ".com TLD", "example.com NS"]} msgs={m === "rec" ? rec : iter} />
    </div>
  );
}

export function Ftp() {
  const [m, setM] = useState("passive");
  const common: NM[] = [
    { from: 0, to: 1, label: "TCP connect to server:21", note: "The control connection opens on port 21 and stays up for the whole session.", side: "control" },
    { from: 1, to: 0, label: "220 Service ready", note: "Server greeting over the control connection." },
    { from: 0, to: 1, label: "USER / PASS", note: "Login. Credentials travel in clear text, which is why SFTP and FTPS exist." },
  ];
  const act: NM[] = [...common,
    { from: 0, to: 1, label: "PORT 192,168,1,5,195,80", note: "The client announces its own address and port 50000 (195*256+80) for the server to connect to.", side: "control" },
    { from: 1, to: 0, label: "200 PORT ok", note: "Acknowledged." },
    { from: 0, to: 1, label: "RETR file.txt", note: "Request the file." },
    { from: 1, to: 0, label: "SYN from server:20 to client:50000", note: "ACTIVE mode: the SERVER initiates the data connection from port 20. A client firewall or NAT usually blocks this incoming connection.", side: "data", dashed: true },
    { from: 1, to: 0, label: "file contents", note: "File bytes flow on the data connection, which closes afterwards.", side: "data", dashed: true },
    { from: 1, to: 0, label: "226 Transfer complete", note: "The result is reported on the control connection." }];
  const pas: NM[] = [...common,
    { from: 0, to: 1, label: "PASV", note: "The client asks the server to listen on a new port.", side: "control" },
    { from: 1, to: 0, label: "227 (10,0,0,9,200,10)", note: "The server listens on port 51210 (200*256+10) and tells the client." },
    { from: 0, to: 1, label: "RETR file.txt", note: "Request the file." },
    { from: 0, to: 1, label: "SYN client to server:51210", note: "PASSIVE mode: the CLIENT initiates the data connection. Both connections are outbound from the client, so it passes firewalls and NAT.", side: "data", dashed: true },
    { from: 1, to: 0, label: "file contents", note: "File bytes flow on the data connection.", side: "data", dashed: true },
    { from: 1, to: 0, label: "226 Transfer complete", note: "The result goes on the control connection." }];
  return (
    <div className="space-y-3">
      <Toggle v={m} set={setM} opts={[["passive", "Passive mode"], ["active", "Active mode"]]} />
      <Seq key={m} actors={["Client", "Server"]} msgs={m === "active" ? act : pas} />
    </div>
  );
}

export function Http() {
  const [m, setM] = useState("nonp");
  const hs = (n: number): NM[] => [
    { from: 0, to: 1, label: "SYN", note: `Connection ${n}: the TCP handshake costs one RTT before any HTTP data.` },
    { from: 1, to: 0, label: "SYN+ACK", note: "Server accepts." }];
  const obj = (name: string, first = false): NM[] => [
    { from: 0, to: 1, label: `${first ? "ACK + " : ""}GET ${name}`, note: `Request for ${name}.` },
    { from: 1, to: 0, label: `200 OK ${name}`, note: `Response carrying ${name}. One more RTT.` }];
  const non = [...hs(1), ...obj("/index.html", true), ...hs(2), ...obj("/logo.png", true), ...hs(3), ...obj("/app.css", true)];
  const per = [...hs(1), ...obj("/index.html", true), ...obj("/logo.png"), ...obj("/app.css")];
  return (
    <div className="space-y-3">
      <Toggle v={m} set={setM} opts={[["nonp", "Non-persistent (HTTP/1.0 style)"], ["pers", "Persistent (HTTP/1.1)"]]} />
      <Seq key={m} actors={["Browser", "Server"]} msgs={m === "nonp" ? non : per} />
      <p className="text-sm text-muted">For 3 objects: non-persistent needs 6 RTTs (3 handshakes plus 3 requests) versus 4 RTTs when the connection is reused.</p>
    </div>
  );
}

export function Layers() {
  const steps = [
    ["Application", "The application produces its data, here an HTTP request.", "GET /index.html"],
    ["Transport", "TCP adds a header: source and destination port, sequence and acknowledgement numbers, flags, checksum.", "segment"],
    ["Internet / Network", "IP adds a header: source and destination IP address, TTL, protocol.", "packet"],
    ["Link / Data link", "Ethernet adds a header (destination and source MAC, type) and a CRC trailer.", "frame"],
    ["Physical", "The frame is sent as bits (signals) over the medium.", "bits"],
  ];
  const s = useStepper(steps.length);
  const osi = ["Application", "Presentation", "Session", "Transport", "Network", "Data link", "Physical"];
  const tcp = ["Application", "", "", "Transport", "Internet", "Link", ""];
  const hdr = ["TCP", "IP", "Eth"];
  return (
    <div className="space-y-3">
      <Controls s={s} count={steps.length} />
      <div className="grid gap-4 md:grid-cols-[1fr_260px]">
        <div className="space-y-1 rounded-lg border border-line bg-surface p-3" data-testid="encap">
          {steps.map((st, i) => (
            <div key={i} className={`flex items-center gap-1 rounded-lg p-1 transition-opacity ${i <= s.i ? "opacity-100" : "opacity-25"}`}>
              <span className="w-32 shrink-0 text-xs font-medium">{st[0]}</span>
              <div className="flex flex-1 items-center overflow-hidden rounded border border-line text-[11px]">
                {hdr.slice(0, Math.min(i, 3)).reverse().map((h, k) => <span key={k} className="whitespace-nowrap border-r border-line bg-teal-soft px-1.5 py-1 text-teal">{h}</span>)}
                <span className="flex-1 truncate bg-sunk px-1.5 py-1">{i === 0 ? st[2] : "data"}</span>
                {i >= 3 && <span className="border-l border-line bg-teal-soft px-1.5 py-1 text-teal">CRC</span>}
              </div>
              <span className="w-16 shrink-0 text-right text-xs text-muted">{i > 0 ? st[2] : ""}</span>
            </div>
          ))}
        </div>
        <table className="text-xs" aria-label="OSI versus TCP/IP">
          <thead><tr className="text-left text-muted"><th>OSI</th><th>TCP/IP</th></tr></thead>
          <tbody>{osi.map((o, i) => <tr key={o}><td className="border-b border-line py-1">{7 - i}. {o}</td><td className="border-b border-line py-1 text-muted">{tcp[i]}</td></tr>)}</tbody>
        </table>
      </div>
      <Narration title={steps[s.i][0] + "."} text={steps[s.i][1] + (s.i === 4 ? " The receiver reverses the process, removing the frame, packet and segment headers layer by layer." : "")} />
    </div>
  );
}
