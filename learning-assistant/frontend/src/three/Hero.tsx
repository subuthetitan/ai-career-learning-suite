import { useFrame } from "@react-three/fiber";
import { Line } from "@react-three/drei";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import { Stage } from "./common";
import { useReduced } from "../lib3d";

const NODES: [number, number, number][] = [[-2.6, 0.4, 0], [-1.1, 1.5, -0.8], [0.4, 0.2, 0.6], [1.9, 1.3, -0.4], [2.7, -0.7, 0.5], [0.9, -1.5, -0.6], [-1.3, -1.2, 0.7]];
const LINKS: [number, number][] = [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6], [6, 0], [1, 3], [2, 6]];

function Packet({ a, b, speed, offset, color }: { a: THREE.Vector3; b: THREE.Vector3; speed: number; offset: number; color: string }) {
  const r = useRef<THREE.Mesh>(null); const reduced = useReduced();
  useFrame(({ clock }) => { const t = reduced ? offset : (clock.elapsedTime * speed + offset) % 1; r.current?.position.lerpVectors(a, b, t); r.current?.rotation.set(t * 6, t * 4, 0); });
  return <mesh ref={r}><boxGeometry args={[0.26, 0.18, 0.2]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.9} /></mesh>;
}

function Scene() {
  const g = useRef<THREE.Group>(null); const reduced = useReduced();
  const pts = useMemo(() => NODES.map(n => new THREE.Vector3(...n)), []);
  useFrame(({ clock }) => { if (g.current && !reduced) { g.current.rotation.y = Math.sin(clock.elapsedTime * 0.25) * 0.5; g.current.position.y = Math.sin(clock.elapsedTime * 0.6) * 0.1; } });
  return (
    <>
      <ambientLight intensity={0.8} /><pointLight position={[4, 4, 5]} intensity={40} color="#ffd9c7" /><pointLight position={[-5, -2, 3]} intensity={25} color="#6fe3d3" />
      <group ref={g} scale={1.05}>
        {LINKS.map(([a, b], i) => <Line key={i} points={[pts[a], pts[b]]} color="#9fe8dd" lineWidth={1} transparent opacity={0.35} />)}
        {pts.map((p, i) => (
          <group key={i} position={p}>
            <mesh><icosahedronGeometry args={[i === 2 ? 0.34 : 0.22, 1]} /><meshStandardMaterial color={i === 2 ? "#ff8a65" : "#7fe0d0"} emissive={i === 2 ? "#ff8a65" : "#2bbfae"} emissiveIntensity={0.45} roughness={0.25} flatShading /></mesh>
            <mesh scale={i === 2 ? 2.6 : 2.1}><sphereGeometry args={[0.2, 16, 12]} /><meshBasicMaterial color={i === 2 ? "#ff8a65" : "#7fe0d0"} transparent opacity={0.12} depthWrite={false} /></mesh>
          </group>))}
        {LINKS.map(([a, b], i) => <Packet key={i} a={pts[a]} b={pts[b]} speed={0.12 + (i % 4) * 0.05} offset={(i * 0.37) % 1} color={i % 3 === 0 ? "#ffb199" : "#ffffff"} />)}
      </group>
    </>
  );
}
export default function Hero() {
  return <Stage bare height="100%" camera={{ position: [0, 0.2, 7.2], fov: 45 }} label="Decorative 3D network of nodes with packets travelling along links"><Scene /></Stage>;
}
