import { useFrame, useThree } from '@react-three/fiber'
import { OrbitControls, Html } from '@react-three/drei'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { SceneCanvas, GlowSprite, Stars } from '@/ui/three'

export interface SkillNode {
  id: string; name: string; group: string; prerequisites: string[]; mastery: number; confidence: number; attempts: number
  correct: number; recent_rate: number; last_practiced: string | null; weak_areas: [string, number][]; priority: number; role_weight: number; kind: string
}

export const GROUP_ORDER = ['dsa', 'cs', 'design', 'soft', 'lang']
export const GROUP_TINT: Record<string, string> = { dsa: '#4F8DFF', cs: '#9B8CFF', design: '#2FD8A0', soft: '#F5B94A', lang: '#F4727F' }
export const GROUP_LABEL: Record<string, string> = { dsa: 'DSA', cs: 'CS fundamentals', design: 'Design', soft: 'Soft skills', lang: 'Languages' }
export const colorFor = (n: SkillNode) => (n.attempts === 0 ? '#6B7A92' : n.mastery < 0.25 ? '#F4727F' : n.mastery < 0.5 ? '#F5B94A' : n.mastery < 0.75 ? '#5B9BFF' : '#2FD8A0')

/** Deterministic positions: Fibonacci sphere over nodes sorted by group so that groups cluster. */
export function layout3D(nodes: SkillNode[]): Record<string, [number, number, number]> {
  const sorted = [...nodes].sort((a, b) => GROUP_ORDER.indexOf(a.group) - GROUP_ORDER.indexOf(b.group))
  const out: Record<string, [number, number, number]> = {}
  const n = sorted.length, ga = Math.PI * (3 - Math.sqrt(5))
  sorted.forEach((s, i) => {
    const y = 1 - (i / Math.max(1, n - 1)) * 2, r = Math.sqrt(Math.max(0, 1 - y * y)), th = ga * i
    out[s.id] = [Math.cos(th) * r * 3.4, y * 3.0, Math.sin(th) * r * 3.4]
  })
  return out
}

function NodeBody({ n, pos, selected, recommended, labelled, onSelect, onHover }: { n: SkillNode; pos: [number, number, number]; selected: boolean; recommended: boolean; labelled: boolean; onSelect: () => void; onHover: (h: boolean) => void }) {
  const [hover, setHover] = useState(false)
  const ring = useRef<THREE.Mesh>(null)
  const size = 0.16 + n.mastery * 0.34
  const col = colorFor(n)
  useFrame(({ clock, camera }) => {
    if (!ring.current) return
    const p = (clock.elapsedTime * 0.8) % 1
    ring.current.scale.setScalar(1 + p * 1.1); (ring.current.material as THREE.MeshBasicMaterial).opacity = (1 - p) * 0.75
    ring.current.quaternion.copy(camera.quaternion)
  })
  return (
    <group position={pos}>
      <GlowSprite color={col} scale={size * 7.5 + (selected ? 1.2 : 0)} opacity={n.attempts === 0 ? 0.14 : 0.2 + n.mastery * 0.4} />
      <mesh onClick={(e) => { e.stopPropagation(); onSelect() }}
        onPointerOver={(e) => { e.stopPropagation(); setHover(true); onHover(true); document.body.style.cursor = 'pointer' }}
        onPointerOut={() => { setHover(false); onHover(false); document.body.style.cursor = '' }}>
        <sphereGeometry args={[size, 32, 32]} />
        <meshStandardMaterial color={col} emissive={col} emissiveIntensity={selected || hover ? 0.95 : 0.35} roughness={0.3} metalness={0.2} />
      </mesh>
      {selected && <mesh><ringGeometry args={[size + 0.14, size + 0.18, 48]} /><meshBasicMaterial color="#EEF2FA" side={THREE.DoubleSide} transparent opacity={0.9} /></mesh>}
      {recommended && <mesh ref={ring}><ringGeometry args={[size + 0.1, size + 0.15, 48]} /><meshBasicMaterial color="#2FD8A0" transparent depthWrite={false} side={THREE.DoubleSide} /></mesh>}
      {(hover || selected || labelled) && (
        <Html center position={[0, size + 0.5, 0]} style={{ pointerEvents: 'none' }} zIndexRange={[20, 0]}>
          <div className={`whitespace-nowrap rounded-lg border px-2 py-1 text-[11px] font-medium shadow-lg backdrop-blur ${selected || hover ? 'border-white/25 bg-black/80 text-white' : 'border-white/10 bg-black/55 text-ink-soft'}`}>
            {n.name}{(selected || hover) && <span className="ml-1.5 tabular-nums text-ink-soft">{Math.round(n.mastery * 100)}%</span>}
          </div>
        </Html>
      )}
    </group>
  )
}

/** Edges as one LineSegments + travelling energy particles along each prerequisite -> dependent edge. */
function Edges({ nodes, pos, selected, still }: { nodes: SkillNode[]; pos: Record<string, [number, number, number]>; selected: string | null; still: boolean }) {
  const edges = useMemo(() => nodes.flatMap((n) => n.prerequisites.filter((p) => pos[p]).map((p) => ({ a: p, b: n.id }))), [nodes, pos])
  const lineGeo = useMemo(() => {
    const arr = new Float32Array(edges.length * 6)
    edges.forEach((e, i) => arr.set([...pos[e.a], ...pos[e.b]], i * 6))
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(arr, 3)); return g
  }, [edges, pos])
  const hiGeo = useMemo(() => {
    const hi = edges.filter((e) => selected && (e.a === selected || e.b === selected))
    const arr = new Float32Array(hi.length * 6); hi.forEach((e, i) => arr.set([...pos[e.a], ...pos[e.b]], i * 6))
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(arr, 3)); return g
  }, [edges, pos, selected])
  const P = 2 // particles per edge
  const pPos = useMemo(() => new Float32Array(edges.length * P * 3), [edges])
  const geoRef = useRef<THREE.BufferGeometry>(null)
  useFrame(({ clock }) => {
    const t = still ? 0.3 : clock.elapsedTime * 0.22
    edges.forEach((e, i) => {
      const a = pos[e.a], b = pos[e.b]
      for (let k = 0; k < P; k++) { const u = (t + i * 0.137 + k / P) % 1; const o = (i * P + k) * 3; pPos[o] = a[0] + (b[0] - a[0]) * u; pPos[o + 1] = a[1] + (b[1] - a[1]) * u; pPos[o + 2] = a[2] + (b[2] - a[2]) * u }
    })
    const at = geoRef.current?.getAttribute('position') as THREE.BufferAttribute | undefined; if (at) at.needsUpdate = true
  })
  return (
    <>
      <lineSegments geometry={lineGeo}><lineBasicMaterial color="#3B4B68" transparent opacity={0.55} /></lineSegments>
      {selected && <lineSegments geometry={hiGeo}><lineBasicMaterial color="#8DB8FF" transparent opacity={1} /></lineSegments>}
      <points><bufferGeometry ref={geoRef}><bufferAttribute attach="attributes-position" array={pPos} count={edges.length * P} itemSize={3} /></bufferGeometry>
        <pointsMaterial color="#9FD0FF" size={0.09} sizeAttenuation transparent opacity={0.95} depthWrite={false} blending={THREE.AdditiveBlending} /></points>
    </>
  )
}

function Clusters({ nodes, pos }: { nodes: SkillNode[]; pos: Record<string, [number, number, number]> }) {
  const groups = useMemo(() => GROUP_ORDER.map((g) => {
    const m = nodes.filter((n) => n.group === g); if (!m.length) return null
    const c = m.reduce((s, n) => [s[0] + pos[n.id][0], s[1] + pos[n.id][1], s[2] + pos[n.id][2]], [0, 0, 0]).map((x) => x / m.length) as [number, number, number]
    return { g, c }
  }).filter(Boolean) as { g: string; c: [number, number, number] }[], [nodes, pos])
  return <>{groups.map(({ g, c }) => <GlowSprite key={g} color={GROUP_TINT[g]} position={c} scale={5.2} opacity={0.11} />)}</>
}

/** Smooth camera fly-to: translates orbit target (and camera with it) toward the selected node for ~1.4s, then releases. */
function Rig({ target, controls, still }: { target: [number, number, number] | null; controls: React.RefObject<any>; still: boolean }) {
  const { camera, invalidate } = useThree()
  const until = useRef(0)
  useEffect(() => { until.current = performance.now() + 1400; invalidate() }, [target, invalidate])
  useFrame(() => {
    const c = controls.current; if (!c || !target || performance.now() > until.current) return
    const want = new THREE.Vector3(...target).multiplyScalar(0.45).add(new THREE.Vector3(1.7, 0, 0))
    const delta = want.clone().sub(c.target).multiplyScalar(still ? 1 : 0.07)
    c.target.add(delta); camera.position.add(delta)
    const dir = camera.position.clone().sub(c.target), d = dir.length(), nd = THREE.MathUtils.lerp(d, 12.5, still ? 1 : 0.05)
    camera.position.copy(c.target).add(dir.setLength(nd)); c.update()
  })
  return null
}

function Scene({ nodes, selected, recommended, onSelect, still }: { nodes: SkillNode[]; selected: string | null; recommended: string | null; onSelect: (id: string) => void; still: boolean }) {
  const pos = useMemo(() => layout3D(nodes), [nodes])
  const controls = useRef<any>(null)
  const [auto, setAuto] = useState(!still)
  const weakest = useMemo(() => new Set(nodes.filter((n) => n.attempts > 0).sort((a, b) => a.mastery - b.mastery).slice(0, 3).map((n) => n.id)), [nodes])
  return (
    <>
      <fog attach="fog" args={['#05070D', 9, 24]} />
      <ambientLight intensity={0.55} /><directionalLight position={[5, 6, 5]} intensity={1.2} /><pointLight position={[-6, -3, -4]} intensity={0.8} color="#4F8DFF" />
      <Stars count={500} radius={30} size={0.07} speed={0.004} />
      <Clusters nodes={nodes} pos={pos} />
      <Edges nodes={nodes} pos={pos} selected={selected} still={still} />
      {nodes.map((n) => <NodeBody key={n.id} n={n} pos={pos[n.id]} selected={selected === n.id} recommended={recommended === n.id} labelled={weakest.has(n.id) || recommended === n.id} onSelect={() => onSelect(n.id)} onHover={() => {}} />)}
      <OrbitControls ref={controls} target={[1.7, 0, 0]} makeDefault enablePan={false} enableDamping minDistance={5} maxDistance={18} autoRotate={auto} autoRotateSpeed={0.6} onStart={() => setAuto(false)} />
      <Rig target={selected ? pos[selected] : null} controls={controls} still={still} />
    </>
  )
}

export default function Constellation3D({ nodes, selected, recommended, onSelect, onFail, reducedMotion }: { nodes: SkillNode[]; selected: string | null; recommended?: string | null; onSelect: (id: string) => void; onFail: () => void; reducedMotion: boolean }) {
  return (
    <SceneCanvas label="3D skill constellation: drag to orbit, click a node to inspect" className="h-full w-full" camera={{ position: [1.7, 1.5, 12.5], fov: 48 }} onFail={onFail} still={reducedMotion}>
      <Scene nodes={nodes} selected={selected} recommended={recommended ?? null} onSelect={onSelect} still={reducedMotion} />
    </SceneCanvas>
  )
}
