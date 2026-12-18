import { useFrame } from '@react-three/fiber'
import { OrbitControls, Html } from '@react-three/drei'
import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { SceneCanvas, GlowSprite, Stars } from '@/ui/three'

type V3 = [number, number, number]
const toWorld = (p: [number, number], i: number): V3 => [(p[0] - 270) / 40, -(p[1] - 130) / 29, Math.sin(i * 1.7) * 0.8]

function Node({ name, pos, state }: { name: string; pos: V3; state: 'idle' | 'done' | 'active' }) {
  const ring = useRef<THREE.Mesh>(null), body = useRef<THREE.Mesh>(null)
  const col = state === 'active' ? '#4F8DFF' : state === 'done' ? '#2FD8A0' : '#2D3A52'
  useFrame(({ clock, camera }) => {
    if (ring.current && state === 'active') { const p = (clock.elapsedTime * 0.9) % 1; ring.current.scale.set(2.1 * (1 + p * 0.35), 0.85 * (1 + p * 0.35), 1); (ring.current.material as THREE.MeshBasicMaterial).opacity = (1 - p) * 0.8; ring.current.quaternion.copy(camera.quaternion) }
    if (body.current && state === 'active') body.current.position.y = Math.sin(clock.elapsedTime * 2.4) * 0.05
  })
  return (
    <group position={pos}>
      {state !== 'idle' && <GlowSprite color={col} scale={state === 'active' ? 4.8 : 3.2} opacity={state === 'active' ? 0.5 : 0.22} />}
      <mesh ref={body}><boxGeometry args={[2.4, 0.72, 0.5]} /><meshPhysicalMaterial color={state === 'idle' ? '#1C2638' : col} emissive={col} emissiveIntensity={state === 'active' ? 0.7 : state === 'done' ? 0.28 : 0.05} roughness={0.25} metalness={0.3} clearcoat={0.8} transparent opacity={state === 'idle' ? 0.9 : 0.96} /></mesh>
      {state === 'active' && <mesh ref={ring} position={[0, 0, 0.3]}><ringGeometry args={[0.9, 0.95, 48]} /><meshBasicMaterial color="#8DB8FF" transparent depthWrite={false} side={THREE.DoubleSide} /></mesh>}
      <Html center position={[0, 0, 0.32]} style={{ pointerEvents: 'none' }} zIndexRange={[10, 0]}><span className={`whitespace-nowrap text-[12px] font-semibold ${state === 'idle' ? 'text-ink-mute' : 'text-white'}`}>{name.replace(/_/g, ' ')}</span></Html>
    </group>
  )
}

function Flow({ a, b, live, still }: { a: V3; b: V3; live: boolean; still: boolean }) {
  const geo = useMemo(() => new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(...a), new THREE.Vector3(...b)]), [a, b])
  const pts = useRef<THREE.Points>(null)
  const arr = useMemo(() => new Float32Array(9), [])
  useFrame(({ clock }) => {
    if (!pts.current || !live) return
    const t = still ? 0.4 : clock.elapsedTime * 0.5
    for (let k = 0; k < 3; k++) { const u = (t + k / 3) % 1; arr[k * 3] = a[0] + (b[0] - a[0]) * u; arr[k * 3 + 1] = a[1] + (b[1] - a[1]) * u; arr[k * 3 + 2] = a[2] + (b[2] - a[2]) * u }
    const at = pts.current.geometry.getAttribute('position') as THREE.BufferAttribute; at.needsUpdate = true
  })
  return (
    <>
      <lineSegments geometry={geo}><lineBasicMaterial color={live ? '#2FD8A0' : '#2D3A52'} transparent opacity={live ? 0.9 : 0.6} /></lineSegments>
      {live && <points ref={pts}><bufferGeometry><bufferAttribute attach="attributes-position" array={arr} count={3} itemSize={3} /></bufferGeometry><pointsMaterial color="#C8FFE9" size={0.14} sizeAttenuation transparent depthWrite={false} blending={THREE.AdditiveBlending} /></points>}
    </>
  )
}

export default function Graph3D({ nodes, edges, pos2d, touched, active, reducedMotion, onFail }: { nodes: string[]; edges: [string, string][]; pos2d: Record<string, [number, number]>; touched: Set<string>; active: string | null; reducedMotion: boolean; onFail: () => void }) {
  const pos = useMemo(() => Object.fromEntries(nodes.map((n, i) => [n, toWorld(pos2d[n], i)])) as Record<string, V3>, [nodes, pos2d])
  return (
    <SceneCanvas label="3D agent graph: executed nodes glow, light flows along executed transitions" className="h-full w-full" camera={{ position: [0, -1.2, 9.5], fov: 42 }} onFail={onFail} still={reducedMotion}>
      <fog attach="fog" args={['#05070D', 12, 26]} />
      <ambientLight intensity={0.6} /><directionalLight position={[4, 6, 6]} intensity={1.4} /><pointLight position={[-5, -3, 3]} color="#4F8DFF" intensity={1.2} />
      <Stars count={300} radius={22} size={0.05} speed={0.004} />
      {edges.map(([a, b], i) => pos[a] && pos[b] && <Flow key={i} a={pos[a]} b={pos[b]} live={touched.has(a) && touched.has(b)} still={reducedMotion} />)}
      {nodes.map((n) => pos[n] && <Node key={n} name={n} pos={pos[n]} state={active === n ? 'active' : touched.has(n) ? 'done' : 'idle'} />)}
      <OrbitControls enablePan={false} enableDamping minDistance={6} maxDistance={16} maxAzimuthAngle={0.9} minAzimuthAngle={-0.9} maxPolarAngle={Math.PI / 1.8} minPolarAngle={Math.PI / 3} />
    </SceneCanvas>
  )
}
