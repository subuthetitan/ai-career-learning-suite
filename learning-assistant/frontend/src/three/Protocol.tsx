import { Html, OrbitControls, Line } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import { Stage, cssColor } from "./common";
import { useReduced } from "../lib3d";

type M = { from: number; to: number; label: string; dashed?: boolean };

function arc(a: THREE.Vector3, b: THREE.Vector3, lift: number) {
  const mid = a.clone().add(b).multiplyScalar(0.5); mid.y += lift;
  return new THREE.QuadraticBezierCurve3(a, mid, b);
}

function Packet({ curve, step, color, label, reduced }: { curve: THREE.QuadraticBezierCurve3; step: number; color: THREE.Color; label: string; reduced: boolean }) {
  const ref = useRef<THREE.Group>(null);
  const t = useRef(reduced ? 1 : 0);
  const key = useRef(step);
  if (key.current !== step) { key.current = step; t.current = reduced ? 1 : 0; }
  useFrame((_, dt) => {
    t.current = Math.min(1, t.current + dt / 0.9);
    const e = 1 - Math.pow(1 - t.current, 3);
    ref.current?.position.copy(curve.getPoint(e));
  });
  return (
    <group ref={ref} position={curve.getPoint(reduced ? 1 : 0)}>
      <mesh><boxGeometry args={[0.34, 0.22, 0.26]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} roughness={0.3} /></mesh>
      <mesh><sphereGeometry args={[0.38, 16, 12]} /><meshBasicMaterial color={color} transparent opacity={0.16} depthWrite={false} /></mesh>
      <Html center distanceFactor={9} position={[0, 0.5, 0]} style={{ pointerEvents: "none" }}>
        <div className="mono whitespace-nowrap rounded-md bg-coral px-2 py-0.5 text-[11px] font-semibold text-white shadow">{label}</div>
      </Html>
    </group>
  );
}

function Scene({ actors, msgs, step, theme }: { actors: string[]; msgs: M[]; step: number; theme: string }) {
  const reduced = useReduced();
  const col = useMemo(() => ({ teal: cssColor("--teal"), coral: cssColor("--coral"), ink: cssColor("--ink"), blue: cssColor("--blue"), muted: cssColor("--muted") }), [theme]); // eslint-disable-line
  const n = actors.length, span = n === 2 ? 5.5 : Math.min(9, 2.6 * (n - 1));
  const posOf = (i: number) => new THREE.Vector3(n === 1 ? 0 : -span / 2 + (i * span) / (n - 1), 0, n > 2 ? (i % 2 ? 0.9 : -0.6) : 0);
  const pts = useMemo(() => actors.map((_, i) => posOf(i)), [actors.length]); // eslint-disable-line
  const used = useMemo(() => { const s = new Set<string>(); msgs.forEach(m => { if (m.from !== m.to) s.add([Math.min(m.from, m.to), Math.max(m.from, m.to)].join("-")); }); return [...s].map(k => k.split("-").map(Number)); }, [msgs]);
  const cur = msgs[Math.min(step, msgs.length - 1)];
  const curve = useMemo(() => {
    if (!cur) return arc(pts[0], pts[0], 0);
    const a = pts[cur.from], b = pts[cur.to];
    if (cur.from === cur.to) return new THREE.QuadraticBezierCurve3(a.clone().add(new THREE.Vector3(0, 0.5, 0)), a.clone().add(new THREE.Vector3(0.9, 1.5, 0)), a.clone().add(new THREE.Vector3(0, 0.5, 0)));
    const lift = 0.6 + Math.abs(cur.from - cur.to) * 0.25;
    return arc(a.clone().add(new THREE.Vector3(0, 0.45, 0)), b.clone().add(new THREE.Vector3(0, 0.45, 0)), lift * (cur.to > cur.from ? 1 : 0.55));
  }, [cur, pts]);
  const server = (i: number) => i > 0;
  return (
    <>
      <ambientLight intensity={0.85} /><directionalLight position={[4, 7, 5]} intensity={1.2} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}><planeGeometry args={[span + 4, 5]} /><meshBasicMaterial color={col.teal} transparent opacity={0.06} depthWrite={false} /></mesh>
      {used.map(([a, b], i) => <Line key={i} points={arc(pts[a].clone().add(new THREE.Vector3(0, 0.45, 0)), pts[b].clone().add(new THREE.Vector3(0, 0.45, 0)), 0.45).getPoints(24)} color={col.muted} lineWidth={1} transparent opacity={0.4} dashed dashSize={0.15} gapSize={0.12} />)}
      {actors.map((a, i) => {
        const active = cur && (cur.from === i || cur.to === i);
        const h = server(i) ? 0.9 : 0.55;
        return (
          <group key={i} position={pts[i]}>
            <mesh position={[0, h / 2, 0]}><boxGeometry args={[0.9, h, 0.7]} /><meshStandardMaterial color={active ? col.teal : col.blue} roughness={0.45} emissive={active ? col.teal : col.blue} emissiveIntensity={active ? 0.35 : 0.08} /></mesh>
            {server(i) && [0.25, 0.5, 0.75].map(y => <mesh key={y} position={[0, y * h + 0.02, 0.36]}><boxGeometry args={[0.7, 0.05, 0.02]} /><meshBasicMaterial color={col.coral} /></mesh>)}
            {!server(i) && <mesh position={[0, h + 0.3, -0.1]} rotation={[-0.15, 0, 0]}><boxGeometry args={[0.95, 0.6, 0.06]} /><meshStandardMaterial color={col.ink} /></mesh>}
            <Html center distanceFactor={10} position={[0, -0.28, 0.5]} style={{ pointerEvents: "none" }}>
              <span className="whitespace-nowrap text-[11px] font-semibold text-ink">{a}</span>
            </Html>
          </group>
        );
      })}
      {cur && <Packet curve={curve} step={step} color={col.coral} label={cur.label.split(/\s{2,}/)[0].slice(0, 28)} reduced={reduced} />}
      <OrbitControls enablePan={false} enableDamping minDistance={5} maxDistance={16} maxPolarAngle={Math.PI / 2.1} />
    </>
  );
}

export default function Protocol({ actors, msgs, step, theme }: { actors: string[]; msgs: M[]; step: number; theme: string }) {
  return (
    <Stage height={320} camera={{ position: [0, 3.0, 6.4], fov: 42 }} label="3D protocol view: a packet travels between hosts. The step list and narration below carry the same information.">
      <Scene actors={actors} msgs={msgs} step={step} theme={theme} />
    </Stage>
  );
}
