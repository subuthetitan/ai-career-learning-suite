import { Html, Line, OrbitControls } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { Stage, cssColor } from "./common";
import { useReduced } from "../lib3d";

export type GNode = { id: string; name: string; layer: string; mastery: number; attempts: number };
export type GEdge = { source: string; target: string };
const ORDER = ["Foundations", "Physical", "Data link", "Network", "Transport", "Application", "Security"];

function masteryCol(m: number, attempts: number, c: Record<string, THREE.Color>) {
  return attempts === 0 ? c.muted : m < 0.45 ? c.bad : m < 0.7 ? c.warn : c.good;
}

function Layout(nodes: GNode[]) {
  const layers = [...ORDER.filter(l => nodes.some(n => n.layer === l)), ...Array.from(new Set(nodes.map(n => n.layer))).filter(l => !ORDER.includes(l))];
  const gap = 0.95, R = 3.1;
  const pos = new Map<string, THREE.Vector3>();
  layers.forEach((l, li) => {
    const ns = nodes.filter(n => n.layer === l);
    ns.forEach((n, i) => {
      const a = (i / ns.length) * Math.PI * 2 + li * 0.7;
      const r = ns.length === 1 ? 0 : R * (0.55 + 0.45 * ((i % 2) ? 1 : 0.8));
      pos.set(n.id, new THREE.Vector3(Math.cos(a) * r, (li - (layers.length - 1) / 2) * gap, Math.sin(a) * r));
    });
  });
  return { layers, pos, gap, R };
}

function Orb({ n, p, color, selected, hovered, onHover, onSelect, pulse }: any) {
  const ref = useRef<THREE.Mesh>(null);
  const halo = useRef<THREE.Mesh>(null);
  const r = 0.13 + n.mastery * 0.2;
  useFrame(({ clock }) => {
    if (halo.current && selected) { const s = 1 + Math.sin(clock.elapsedTime * 3) * 0.12; halo.current.scale.setScalar(s * 1.9); }
  });
  return (
    <group position={p}>
      <mesh ref={ref} onClick={e => { e.stopPropagation(); onSelect(n.id); }} onPointerOver={e => { e.stopPropagation(); onHover(n.id); document.body.style.cursor = "pointer"; }}
        onPointerOut={() => { onHover(null); document.body.style.cursor = ""; }} scale={hovered || selected ? 1.25 : 1}>
        <sphereGeometry args={[r, 28, 20]} />
        <meshStandardMaterial color={color} roughness={0.35} metalness={0.1} emissive={color} emissiveIntensity={n.attempts ? 0.25 : 0.05} transparent opacity={n.attempts ? 1 : 0.65} />
      </mesh>
      {(selected || hovered) && <mesh ref={halo} scale={1.9}><sphereGeometry args={[r, 20, 14]} /><meshBasicMaterial color={color} transparent opacity={0.18} depthWrite={false} /></mesh>}
      {(selected || hovered) && (
        <Html center distanceFactor={9} position={[0, r + 0.34, 0]} style={{ pointerEvents: "none" }} zIndexRange={[5, 0]}>
          <div className="whitespace-nowrap rounded-lg bg-ink px-2 py-1 text-[11px] font-semibold text-paper shadow-lg">{n.name} · {n.attempts ? Math.round(n.mastery * 100) + "%" : "no evidence"}</div>
        </Html>
      )}
    </group>
  );
}

function Scene({ nodes, edges, selected, onSelect, autoRotate, theme }: any) {
  const [hover, setHover] = useState<string | null>(null);
  const [rotating, setRotating] = useState(autoRotate);
  const reduced = useReduced();
  const col = useMemo(() => ({ bad: cssColor("--bad"), warn: cssColor("--warn"), good: cssColor("--good"), muted: cssColor("--muted"), teal: cssColor("--teal"), ink: cssColor("--ink"), coral: cssColor("--coral") }),
    [theme]); // eslint-disable-line
  const { layers, pos, gap, R } = useMemo(() => Layout(nodes), [nodes]);
  const group = useRef<THREE.Group>(null);
  const dark = theme === "dark";
  return (
    <>
      <ambientLight intensity={dark ? 0.7 : 0.95} />
      <directionalLight position={[5, 8, 5]} intensity={dark ? 1.1 : 1.3} />
      <pointLight position={[-6, -2, -4]} intensity={0.5} color={col.coral} />
      <group ref={group}>
        {layers.map((l, i) => {
          const y = (i - (layers.length - 1) / 2) * gap;
          return (
            <group key={l} position={[0, y, 0]}>
              <mesh rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[R + 0.9, 64]} /><meshBasicMaterial color={col.teal} transparent opacity={dark ? 0.07 : 0.06} side={THREE.DoubleSide} depthWrite={false} /></mesh>
              <mesh rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[R + 0.86, R + 0.9, 96]} /><meshBasicMaterial color={col.teal} transparent opacity={0.45} side={THREE.DoubleSide} depthWrite={false} /></mesh>
              <Html position={[R + 1.0, 0, 0]} style={{ pointerEvents: "none" }} zIndexRange={[3, 0]}>
                <span className="whitespace-nowrap text-[10px] font-semibold uppercase tracking-widest text-teal">{l}</span>
              </Html>
            </group>
          );
        })}
        {edges.map((e: GEdge, i: number) => {
          const a = pos.get(e.source), b = pos.get(e.target); if (!a || !b) return null;
          const mid = a.clone().add(b).multiplyScalar(0.5); mid.x *= 1.12; mid.z *= 1.12;
          const curve = new THREE.QuadraticBezierCurve3(a, mid, b);
          const hot = selected && (e.source === selected || e.target === selected);
          return <Line key={i} points={curve.getPoints(18)} color={hot ? col.coral : col.ink} lineWidth={hot ? 2 : 0.8} transparent opacity={hot ? 0.95 : 0.22} />;
        })}
        {nodes.map((n: GNode) => (
          <Orb key={n.id} n={n} p={pos.get(n.id)} color={masteryCol(n.mastery, n.attempts, col)} selected={selected === n.id} hovered={hover === n.id} onHover={setHover} onSelect={onSelect} />
        ))}
      </group>
      <OrbitControls enablePan={false} enableDamping minDistance={5} maxDistance={20} autoRotate={rotating && !reduced} autoRotateSpeed={0.7} onStart={() => setRotating(false)} />
    </>
  );
}

export default function Galaxy({ nodes, edges, selected, onSelect, height = 520, autoRotate = true, theme, compact = false }: { nodes: GNode[]; edges: GEdge[]; selected: string | null; onSelect: (id: string) => void; height?: number; autoRotate?: boolean; theme: string; compact?: boolean }) {
  return (
    <Stage height={height} camera={{ position: compact ? [7.2, 3.4, 8.2] : [9.5, 4.2, 10.5], fov: 42 }} label="Interactive 3D knowledge galaxy: topics as spheres on stacked layer planes. Use the topic list for keyboard access.">
      <Scene nodes={nodes} edges={edges} selected={selected} onSelect={onSelect} autoRotate={autoRotate} theme={theme} />
    </Stage>
  );
}
