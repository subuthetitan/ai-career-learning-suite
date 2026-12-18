import { Html, OrbitControls } from "@react-three/drei";
import { useMemo } from "react";
import { Stage, cssColor } from "./common";

/** states: idle | acked | ok | lost | discarded ; window = [first,last] */
export default function Window({ states, window, theme }: { states: string[]; window: [number, number] | null; theme: string }) {
  const col = useMemo(() => ({ idle: cssColor("--line"), acked: cssColor("--teal"), ok: cssColor("--good"), lost: cssColor("--bad"), discarded: cssColor("--warn"), ink: cssColor("--ink") }), [theme]); // eslint-disable-line
  const n = states.length, gap = 0.62, x0 = -((n - 1) * gap) / 2;
  return (
    <Stage height={260} camera={{ position: [0, 3.4, 5.2 + n * 0.18], fov: 40 }} label="3D sliding window: frames as blocks coloured by state with the sender window as a translucent frame. The legend and narration carry the same information.">
      <ambientLight intensity={0.9} /><directionalLight position={[3, 6, 4]} intensity={1.2} />
      {states.map((s, i) => {
        const lifted = s === "ok" || s === "lost" || s === "discarded";
        return (
          <group key={i} position={[x0 + i * gap, 0, 0]}>
            <mesh position={[0, lifted ? 0.45 : 0.2, 0]}><boxGeometry args={[0.5, lifted ? 0.9 : 0.4, 0.5]} /><meshStandardMaterial color={(col as any)[s] ?? col.idle} roughness={0.4} emissive={(col as any)[s] ?? col.idle} emissiveIntensity={lifted ? 0.25 : 0.05} /></mesh>
            <Html center position={[0, -0.25, 0.45]} distanceFactor={9} style={{ pointerEvents: "none" }}><span className="mono text-[11px] font-semibold text-ink">{i}</span></Html>
          </group>);
      })}
      {window && <mesh position={[x0 + ((window[0] + window[1]) / 2) * gap, 0.55, 0]}>
        <boxGeometry args={[(window[1] - window[0] + 1) * gap + 0.1, 1.3, 0.9]} /><meshBasicMaterial color={col.ink} transparent opacity={0.1} depthWrite={false} /></mesh>}
      <OrbitControls enablePan={false} enableDamping minDistance={4} maxDistance={14} maxPolarAngle={Math.PI / 2.1} />
    </Stage>
  );
}
