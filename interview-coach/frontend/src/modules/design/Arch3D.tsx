import { useMemo, useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { Stage3D, prefersReducedMotion } from '@/lib/Stage3D'
import { ICONS, TYPE_GROUP } from './nodes'

export interface ArchNode { id: string; ctype: string; label: string; config: Record<string, any> }
export interface ArchEdge { source: string; target: string; label?: string }

const REDUCED = prefersReducedMotion()
/** Hex per component group, same families as the 2D canvas (GROUP_STYLE). */
const GROUP_HEX: Record<string, string> = { edge: '#5B9BFF', traffic: '#F2B84B', compute: '#34D3A0', data: '#B58CFF', async: '#FF9F6B', ops: '#8190A8' }
const TIERS = [
  { name: 'Clients', types: ['client', 'mobile'] },
  { name: 'Edge and traffic', types: ['cdn', 'load_balancer', 'api_gateway'] },
  { name: 'Application and async', types: ['web_server', 'app_server', 'worker', 'auth', 'queue', 'monitoring'] },
  { name: 'Data', types: ['sql_db', 'nosql_db', 'cache', 'object_storage', 'search'] },
]
const tierOf = (t: string) => Math.max(0, TIERS.findIndex((x) => x.types.includes(t)))
const TIER_GAP = 3.0, SPACING = 2.45

export function layoutArch(nodes: ArchNode[]) {
  const byTier: ArchNode[][] = TIERS.map(() => [])
  nodes.forEach((n) => byTier[tierOf(n.ctype)].push(n))
  const pos: Record<string, THREE.Vector3> = {}
  byTier.forEach((arr, t) => {
    const perRow = 4
    arr.forEach((n, i) => {
      const row = Math.floor(i / perRow), inRow = Math.min(perRow, arr.length - row * perRow)
      pos[n.id] = new THREE.Vector3(((i % perRow) - (inRow - 1) / 2) * SPACING, (TIERS.length - 1 - t) * TIER_GAP, row * 1.9)
    })
  })
  return { pos, byTier }
}

function Block({ n, p, selected, onSelect }: { n: ArchNode; p: THREE.Vector3; selected: boolean; onSelect: (id: string) => void }) {
  const [hover, setHover] = useState(false)
  const color = GROUP_HEX[TYPE_GROUP[n.ctype] || 'ops']
  const replicas = Math.max(1, Number(n.config?.replicas) || 1)
  const h = 0.55 + Math.min(replicas, 6) * 0.1
  const Icon = ICONS[n.ctype]
  return (
    <group position={[p.x, p.y + h / 2, p.z]}>
      <mesh onClick={(e) => { e.stopPropagation(); onSelect(n.id) }} onPointerOver={(e) => { e.stopPropagation(); setHover(true) }} onPointerOut={() => setHover(false)}>
        <boxGeometry args={[1.7, h, 1.1]} />
        <meshStandardMaterial color={color} roughness={0.3} metalness={0.35} emissive={color} emissiveIntensity={selected ? 0.75 : hover ? 0.4 : 0.14} />
      </mesh>
      <lineSegments><edgesGeometry args={[new THREE.BoxGeometry(1.7, h, 1.1)]} /><lineBasicMaterial color={selected ? '#ffffff' : color} transparent opacity={selected ? 0.95 : 0.45} /></lineSegments>
      <Html position={[0, h / 2 + 0.42, 0]} center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}>
        <div className={`flex items-center gap-1 whitespace-nowrap rounded-md border bg-black/65 px-1.5 py-0.5 text-[11px] font-medium text-slate-100 ${selected ? 'border-white/70' : 'border-white/10'}`}>
          {Icon && <Icon className="h-3 w-3" />}{n.label || n.ctype}{replicas > 1 && <span className="text-slate-400"> x{replicas}</span>}
        </div>
      </Html>
    </group>
  )
}

function Flow({ curve, color, label }: { curve: THREE.CatmullRomCurve3; color: string; label?: string }) {
  const packets = useRef<(THREE.Mesh | null)[]>([])
  useFrame(({ clock }) => {
    packets.current.forEach((m, i) => {
      if (!m) return
      const t = REDUCED ? 0.25 + i * 0.5 : (clock.elapsedTime * 0.28 + i * 0.5) % 1
      m.position.copy(curve.getPoint(t)); m.scale.setScalar(0.8 + Math.sin(t * Math.PI) * 0.5)
    })
  })
  const geo = useMemo(() => new THREE.TubeGeometry(curve, 28, 0.045, 8, false), [curve])
  const mid = useMemo(() => curve.getPoint(0.5), [curve])
  return (
    <group>
      <mesh geometry={geo}><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.9} transparent opacity={0.55} /></mesh>
      {[0, 1].map((i) => <mesh key={i} ref={(m) => (packets.current[i] = m)}><sphereGeometry args={[0.1, 12, 12]} /><meshBasicMaterial color="#ffffff" /></mesh>)}
      {label && <Html position={mid} center zIndexRange={[3, 0]} style={{ pointerEvents: 'none' }}><span className="whitespace-nowrap rounded bg-black/60 px-1 text-[10px] text-slate-300">{label}</span></Html>}
    </group>
  )
}

export function Arch3D({ nodes, edges, selected, onSelect, onFail }: { nodes: ArchNode[]; edges: ArchEdge[]; selected: string | null; onSelect: (id: string) => void; onFail?: () => void }) {
  const { pos, byTier } = useMemo(() => layoutArch(nodes), [nodes])
  const curves = useMemo(() => edges.flatMap((e) => {
    const a = pos[e.source], b = pos[e.target]
    if (!a || !b || e.source === e.target) return []
    const sameTier = Math.abs(a.y - b.y) < 0.01
    const A = new THREE.Vector3(a.x, a.y + 0.7, a.z), B = new THREE.Vector3(b.x, b.y + 0.7, b.z)
    const mid = A.clone().lerp(B, 0.5); mid.y += sameTier ? 1.3 : 0.6
    const src = nodes.find((n) => n.id === e.source)
    return [{ key: `${e.source}>${e.target}`, curve: new THREE.CatmullRomCurve3([A, mid, B]), color: GROUP_HEX[TYPE_GROUP[src?.ctype ?? ''] || 'ops'], label: e.label }]
  }), [edges, pos, nodes])
  const maxW = Math.max(3, ...byTier.map((a) => Math.min(a.length, 4))) * SPACING + 1.2
  return (
    <Stage3D label="3D architecture view: components layered by tier with request flow between them" height="100%" continuous camera={{ position: [maxW * 0.4, 9, maxW * 1.7], fov: 44 }} onFail={onFail}>
      <ambientLight intensity={0.6} /><directionalLight position={[5, 10, 6]} intensity={1.1} /><pointLight position={[-8, 5, 2]} intensity={0.7} color="#4f7cff" />
      <fog attach="fog" args={['#070b16', maxW * 1.6, maxW * 4]} />
      {byTier.map((arr, t) => {
        const rows = Math.max(1, Math.ceil(arr.length / 4))
        const y = (TIERS.length - 1 - t) * TIER_GAP
        return (
          <group key={t} position={[0, y - 0.02, ((rows - 1) * 1.9) / 2]}>
            <mesh rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[maxW, 2.6 + (rows - 1) * 1.9]} /><meshBasicMaterial color="#5B9BFF" transparent opacity={0.06} side={THREE.DoubleSide} depthWrite={false} /></mesh>
            <lineSegments rotation={[-Math.PI / 2, 0, 0]}><edgesGeometry args={[new THREE.PlaneGeometry(maxW, 2.6 + (rows - 1) * 1.9)]} /><lineBasicMaterial color="#3a5aa0" transparent opacity={0.55} /></lineSegments>
            <Html position={[-maxW / 2 + 0.2, 0.05, 1.5 + (rows - 1) * 0.95]} zIndexRange={[2, 0]} style={{ pointerEvents: 'none' }}><span className="whitespace-nowrap text-[10px] font-semibold uppercase tracking-widest text-slate-500">{TIERS[t].name}</span></Html>
          </group>
        )
      })}
      {curves.map((c) => <Flow key={c.key} curve={c.curve} color={c.color} label={c.label} />)}
      {nodes.map((n) => <Block key={n.id} n={n} p={pos[n.id]} selected={selected === n.id} onSelect={onSelect} />)}
      {nodes.length === 0 && <Html center position={[0, 3, 0]} style={{ pointerEvents: 'none' }}><span className="whitespace-nowrap text-sm text-slate-400">Add components in the 2D editor to see them here.</span></Html>}
      <OrbitControls enablePan={false} minDistance={5} maxDistance={maxW * 3} target={[0, 3.6, 0.5]} maxPolarAngle={Math.PI / 2.05} makeDefault />
    </Stage3D>
  )
}


