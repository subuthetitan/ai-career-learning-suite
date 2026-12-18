import { Html, OrbitControls } from "@react-three/drei";
import { useMemo, useState } from "react";
import { Stage, cssColor } from "./common";
import { useReduced } from "../lib3d";

export type TNode = { id: string; name: string; mastery: number; attempts: number };
function Scene({ nodes, theme }: { nodes: TNode[]; theme: string }) {
  const [hov, setHov] = useState<string | null>(null);
  const reduced = useReduced();
  const col = useMemo(() => ({ bad: cssColor("--bad"), warn: cssColor("--warn"), good: cssColor("--good"), muted: cssColor("--muted"), teal: cssColor("--teal") }), [theme]); // eslint-disable-line
  const cols = Math.ceil(Math.sqrt(nodes.length * 1.6)), rows = Math.ceil(nodes.length / cols), gap = 0.78;
  return (
    <>
      <ambientLight intensity={0.85} /><directionalLight position={[4, 8, 5]} intensity={1.3} />
      <group position={[0, -0.6, 0]}>
        <mesh position={[0, -0.04, 0]}><boxGeometry args={[cols * gap + 0.5, 0.08, rows * gap + 0.5]} /><meshStandardMaterial color={col.teal} transparent opacity={0.18} /></mesh>
        {nodes.map((n, i) => {
          const x = ((i % cols) - (cols - 1) / 2) * gap, z = (Math.floor(i / cols) - (rows - 1) / 2) * gap;
          const h = Math.max(0.12, n.mastery * 3), c = n.attempts === 0 ? col.muted : n.mastery < 0.45 ? col.bad : n.mastery < 0.7 ? col.warn : col.good;
          return (
            <group key={n.id} position={[x, 0, z]}>
              <mesh position={[0, h / 2, 0]} scale={hov === n.id ? 1.12 : 1} onPointerOver={e => { e.stopPropagation(); setHov(n.id); }} onPointerOut={() => setHov(null)}>
                <cylinderGeometry args={[0.28, 0.3, h, 24]} /><meshStandardMaterial color={c} roughness={0.35} emissive={c} emissiveIntensity={n.attempts ? 0.18 : 0.02} transparent opacity={n.attempts ? 1 : 0.55} />
              </mesh>
              <mesh position={[0, h + 0.03, 0]}><cylinderGeometry args={[0.31, 0.31, 0.05, 24]} /><meshStandardMaterial color="#fff" emissive="#fff" emissiveIntensity={0.3} transparent opacity={0.55} /></mesh>
              {hov === n.id && <Html center distanceFactor={9} position={[0, h + 0.5, 0]} style={{ pointerEvents: "none" }}><div className="whitespace-nowrap rounded-lg bg-ink px-2 py-1 text-[11px] font-semibold text-paper shadow-lg">{n.name} · {n.attempts ? Math.round(n.mastery * 100) + "%" : "no evidence"}</div></Html>}
            </group>
          );
        })}
      </group>
      <OrbitControls enablePan={false} enableDamping autoRotate={!reduced} autoRotateSpeed={0.6} minDistance={5} maxDistance={14} maxPolarAngle={Math.PI / 2.05} />
    </>
  );
}
export default function Tower({ nodes, theme }: { nodes: TNode[]; theme: string }) {
  return <Stage height={360} camera={{ position: [3.6, 3.6, 4.6], fov: 40 }} label="3D mastery towers: one column per topic, height equals mastery. The list below carries the same values as text."><Scene nodes={nodes} theme={theme} /></Stage>;
}
