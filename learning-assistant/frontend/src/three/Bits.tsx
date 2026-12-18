import { Html, OrbitControls } from "@react-three/drei";
import { useMemo } from "react";
import { Stage, cssColor } from "./common";

function Row({ label, bits, pre, z, col }: any) {
  return (
    <group position={[0, 0, z]}>
      {bits.map((c: string, i: number) => {
        const net = i < pre, one = c === "1", x = (i - 15.5) * 0.3 + Math.floor(i / 8) * 0.18 - 0.27, h = one ? 0.7 : 0.16;
        return <mesh key={i} position={[x, h / 2, 0]}><boxGeometry args={[0.24, h, 0.24]} /><meshStandardMaterial color={net ? col.teal : col.muted} roughness={0.4} emissive={net ? col.teal : col.muted} emissiveIntensity={one ? 0.18 : 0.02} transparent opacity={net ? 1 : 0.75} /></mesh>;
      })}
      <Html position={[-5.7, 0.3, 0.4]} center style={{ pointerEvents: "none" }}><span className="whitespace-nowrap text-[11px] font-semibold text-ink">{label}</span></Html>
    </group>
  );
}

export default function Bits({ address, mask, network, prefix, theme }: { address: string; mask: string; network: string; prefix: number; theme: string }) {
  const col = useMemo(() => ({ teal: cssColor("--teal"), muted: cssColor("--muted"), coral: cssColor("--coral") }), [theme]); // eslint-disable-line
  const s = (b: string) => b.replace(/\./g, "").split("");
  return (
    <Stage height={340} camera={{ position: [0, 5.6, 6.2], fov: 42 }} label={`3D bit blocks: tall blocks are 1 bits, teal blocks are the ${prefix} network bits of the mask. The table above carries the same bits as text.`}>
      <ambientLight intensity={0.9} /><directionalLight position={[3, 6, 4]} intensity={1.2} />
      <Row label="Address" bits={s(address)} pre={prefix} z={-1.7} col={col} />
      <Row label="Mask" bits={s(mask)} pre={prefix} z={0} col={col} />
      <Row label="Network" bits={s(network)} pre={prefix} z={1.7} col={col} />
      <OrbitControls enablePan={false} enableDamping minDistance={4} maxDistance={12} maxPolarAngle={Math.PI / 2.1} />
    </Stage>
  );
}
