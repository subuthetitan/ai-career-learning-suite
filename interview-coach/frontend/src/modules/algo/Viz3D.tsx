import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import type { Graph } from './algorithms'
import { Stage3D, TONE_HEX, prefersReducedMotion } from '@/lib/Stage3D'
import type { Tag, Tone } from './Viz'

/* 3D renderers for the Algorithm Studio. They receive EXACTLY the same props as the 2D views in Viz.tsx (tones/tags/queues come from the
 * real step state), so they cannot show anything the step generators did not compute. */

const REDUCED = prefersReducedMotion()
const damp = (a: number, b: number, l: number, dt: number) => (REDUCED ? b : THREE.MathUtils.damp(a, b, l, dt))
const tmp = new THREE.Color()

function Floor({ size = 40 }: { size?: number }) {
  return (
    <>
      <gridHelper args={[size, size / 2, '#2c4070', '#1a2848']} position={[0, -0.01, 0]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.03, 0]}><planeGeometry args={[size, size]} /><meshBasicMaterial color="#060a14" transparent opacity={0.85} /></mesh>
    </>
  )
}
function Lights() {
  return (<><ambientLight intensity={0.55} /><directionalLight position={[4, 8, 5]} intensity={1.15} /><pointLight position={[-6, 4, -3]} intensity={0.8} color="#4f7cff" /><pointLight position={[6, 2, 4]} intensity={0.5} color="#34D3A0" /></>)
}
const Hint = () => <div className="mt-1 text-right text-[10px] text-ink-mute">Drag to orbit, scroll to zoom</div>
const chip = (t?: Tone) => (t === 'bad' ? 'bg-rose-500/25 text-rose-300' : t === 'good' ? 'bg-emerald-500/25 text-emerald-300' : t === 'warn' ? 'bg-amber-500/25 text-amber-300' : 'bg-blue-500/25 text-blue-200')

function Block({ x, h, w, depth, tone, value, tags, index, bar }: { x: number; h: number; w: number; depth: number; tone: Tone; value: number; tags: Tag[]; index: number; bar: boolean }) {
  const body = useRef<THREE.Mesh>(null)
  const top = useRef<THREE.Group>(null)
  const cur = useRef({ h, lift: 0, px: x })
  const target = new THREE.Color(TONE_HEX[tone])
  const lifted = tone === 'active' || tone === 'warn'
  const invalidate = useThree((s) => s.invalidate)
  useFrame((_, dt) => {
    const c = cur.current, m = body.current, g = top.current
    if (!m || !g) return
    if (Math.abs(c.h - h) > 0.002 || Math.abs(c.lift - (lifted ? 0.55 : 0)) > 0.002 || Math.abs(c.px - x) > 0.002 || (m.material as THREE.MeshStandardMaterial).color.getHex() !== target.getHex()) invalidate()
    c.h = damp(c.h, h, 9, dt); c.lift = damp(c.lift, lifted ? 0.55 : 0, 10, dt); c.px = damp(c.px, x, 10, dt)
    m.scale.y = Math.max(0.02, c.h); m.position.set(c.px, c.h / 2 + c.lift, 0)
    g.position.set(c.px, c.h + c.lift + 0.1, 0)
    const mat = m.material as THREE.MeshStandardMaterial
    mat.color.lerp(target, REDUCED ? 1 : Math.min(1, dt * 10))
    tmp.copy(mat.color); mat.emissive.copy(tmp); mat.emissiveIntensity = tone === 'idle' || tone === 'dim' ? 0.06 : 0.5
    mat.opacity = tone === 'dim' ? 0.45 : 1
  })
  return (
    <group>
      <mesh ref={body} position={[x, h / 2, 0]} scale={[1, h, 1]}>
        <boxGeometry args={[w, 1, depth]} />
        <meshStandardMaterial color={TONE_HEX[tone]} roughness={0.35} metalness={0.25} transparent />
      </mesh>
      <group ref={top} position={[x, h + 0.1, 0]}>
        <Html center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}>
          <div className="flex -translate-y-3 flex-col items-center gap-0.5 whitespace-nowrap">
            {tags.length > 0 && <div className="flex gap-0.5">{tags.map((t, k) => <span key={k} className={`rounded px-1 text-[10px] font-semibold ${chip(t.tone)}`}>{t.label}</span>)}</div>}
            <span className="rounded bg-black/55 px-1.5 text-xs font-semibold tabular-nums text-slate-100">{value}</span>
          </div>
        </Html>
      </group>
      <Html position={[x, -0.18, depth / 2 + 0.2]} center zIndexRange={[5, 0]} style={{ pointerEvents: 'none' }}><span className="text-[10px] text-slate-500">{index}</span></Html>
    </group>
  )
}

export function Array3D({ values, tone, tags = [], bars = false, label, onFail }: { values: number[]; tone: (i: number) => Tone; tags?: Tag[]; bars?: boolean; label: string; onFail?: () => void }) {
  const n = values.length
  const max = Math.max(1, ...values.map((v) => Math.abs(v)))
  const gap = 1.15, w = 0.85
  const dist = Math.max(6.2, n * 0.78 + 2.2)
  return (
    <div>
      <Stage3D label={`${label} (3D view)`} height={bars ? 340 : 280} camera={{ position: [0, bars ? 4.6 : 3.4, dist * 1.05], fov: 45 }} onFail={onFail}>
        <Lights />
        <fog attach="fog" args={['#070b16', dist * 1.4, dist * 3.2]} />
        <Floor />
        <group>
          {values.map((v, i) => (
            <Block key={i} index={i} x={(i - (n - 1) / 2) * gap} w={w} depth={bars ? 0.85 : 0.85} bar={bars}
              h={bars ? 0.5 + (Math.abs(v) / max) * 3.2 : 0.9} value={v} tone={tone(i)} tags={tags.filter((t) => t.i === i)} />
          ))}
        </group>
        <OrbitControls enablePan={false} minDistance={4} maxDistance={dist * 1.8} target={[0, bars ? 1.4 : 0.4, 0]} maxPolarAngle={Math.PI / 2.05} makeDefault />
      </Stage3D>
      <Hint />
    </div>
  )
}

export function Stack3D({ stack, popped, peeked, error, onFail }: { stack: number[]; popped: number | null; peeked: number | null; error: string | null; onFail?: () => void }) {
  return (
    <div>
      <div className="mb-2 flex h-6 items-center justify-center gap-3 text-xs">
        {popped !== null && <span className="rounded bg-warn/20 px-2 py-1 text-warn">popped {popped}</span>}
        {peeked !== null && <span className="rounded bg-accent/20 px-2 py-1 text-accent-strong">peek = {peeked}</span>}
        {error && <span className="rounded bg-danger/20 px-2 py-1 text-danger">{error === 'underflow' ? 'underflow: stack is empty' : 'stack is empty'}</span>}
      </div>
      <Stage3D label={`Stack with ${stack.length} items (3D view)`} height={320} camera={{ position: [4.5, 4, 7.5], fov: 42 }} onFail={onFail}>
        <Lights /><Floor size={24} />
        <mesh position={[0, 2.5, 0]}><boxGeometry args={[2.8, 5, 1.9]} /><meshBasicMaterial color="#4f7cff" wireframe transparent opacity={0.18} /></mesh>
        {stack.map((v, i) => {
          const isTop = i === stack.length - 1
          return (
            <mesh key={`${i}-${v}`} position={[0, 0.4 + i * 0.78, 0]}>
              <boxGeometry args={[2.4, 0.66, 1.5]} />
              <meshStandardMaterial color={isTop ? TONE_HEX.active : '#3b4d73'} emissive={isTop ? TONE_HEX.active : '#0b1226'} emissiveIntensity={isTop ? 0.45 : 0.1} roughness={0.35} metalness={0.25} />
              <Html center position={[0, 0, 0.8]} style={{ pointerEvents: 'none' }}><span className="text-sm font-semibold tabular-nums text-white">{v}{isTop && <span className="ml-2 text-[10px] text-blue-200">top</span>}</span></Html>
            </mesh>
          )
        })}
        {stack.length === 0 && <Html center position={[0, 1, 0]} style={{ pointerEvents: 'none' }}><span className="text-xs text-slate-500">empty</span></Html>}
        <OrbitControls enablePan={false} minDistance={5} maxDistance={16} target={[0, 2, 0]} maxPolarAngle={Math.PI / 2.05} makeDefault />
      </Stage3D>
      <Hint />
    </div>
  )
}

function Rod({ a, b, color, r, opacity }: { a: [number, number, number]; b: [number, number, number]; color: string; r: number; opacity: number }) {
  const { mid, len, quat } = useMemo(() => {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A)
    return { mid: A.clone().add(B).multiplyScalar(0.5), len: d.length(), quat: new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()) }
  }, [a, b])
  return <mesh position={mid} quaternion={quat}><cylinderGeometry args={[r, r, len, 10]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={opacity > 0.9 ? 0.6 : 0.1} transparent opacity={opacity} /></mesh>
}

function GNode({ pos, tone, label, note }: { pos: [number, number, number]; tone: Tone; label: string; note: string }) {
  const g = useRef<THREE.Group>(null)
  const mesh = useRef<THREE.Mesh>(null)
  const halo = useRef<THREE.Mesh>(null)
  const cur = useRef({ s: 1, y: 0 })
  const target = new THREE.Color(TONE_HEX[tone])
  const invalidate = useThree((s) => s.invalidate)
  useFrame((_, dt) => {
    const c = cur.current, m = mesh.current, gg = g.current
    if (!m || !gg) return
    const act = (tone as string) === 'active'
    if (Math.abs(c.s - (act ? 1.3 : 1)) > 0.002 || Math.abs(c.y - (act ? 0.45 : 0)) > 0.002 || (m.material as THREE.MeshStandardMaterial).color.getHex() !== target.getHex()) invalidate()
    c.s = damp(c.s, tone === 'active' ? 1.3 : 1, 9, dt); c.y = damp(c.y, tone === 'active' ? 0.45 : 0, 9, dt)
    gg.position.set(pos[0], pos[1] + c.y, pos[2]); m.scale.setScalar(c.s)
    const mat = m.material as THREE.MeshStandardMaterial
    mat.color.lerp(target, REDUCED ? 1 : Math.min(1, dt * 10)); mat.emissive.copy(mat.color)
    mat.emissiveIntensity = tone === 'idle' || tone === 'dim' ? 0.08 : 0.55
    if (halo.current) { const on = tone === 'active'; halo.current.visible = on; if (on) halo.current.scale.setScalar(1.7) }
  })
  return (
    <group ref={g} position={pos}>
      <mesh ref={mesh}><sphereGeometry args={[0.4, 24, 24]} /><meshStandardMaterial color={TONE_HEX[tone]} roughness={0.25} metalness={0.3} /></mesh>
      <mesh ref={halo} visible={false}><sphereGeometry args={[0.4, 20, 20]} /><meshBasicMaterial color="#5B9BFF" transparent opacity={0.16} depthWrite={false} /></mesh>
      <Html center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}><span className={`text-sm font-bold ${tone === 'idle' || tone === 'dim' ? 'text-slate-100' : 'text-slate-950'}`}>{label}</span></Html>
      {note && <Html center position={[0, -0.78, 0]} zIndexRange={[5, 0]} style={{ pointerEvents: 'none' }}><span className="whitespace-nowrap rounded bg-black/55 px-1 text-[10px] text-slate-200">{note}</span></Html>}
    </group>
  )
}

export function Graph3D({ g, nodeFill, nodeNote, edgeTone, queueLabel, queue, onFail }: { onFail?: () => void
  g: Graph; nodeFill: (i: number) => Tone; nodeNote: (i: number) => string; edgeTone: (u: number, v: number) => Tone; queueLabel?: string; queue?: string[]
}) {
  const n = g.labels.length
  const R = Math.max(2.6, n * 0.5)
  const pos = useMemo(() => g.labels.map((_, i): [number, number, number] => { const a = (2 * Math.PI * i) / n - Math.PI / 2; return [R * Math.cos(a), ((i % 3) - 1) * 0.7, R * Math.sin(a)] }), [g, n, R])
  const weighted = g.edges.some((e) => e[2] !== 1)
  return (
    <div>
      <Stage3D label={`Graph with ${n} nodes and ${g.edges.length} edges (3D view)`} height={360} camera={{ position: [0, R * 1.5, R * 3], fov: 40 }} onFail={onFail}>
        <Lights />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, 0]}><ringGeometry args={[R + 1.2, R + 1.28, 96]} /><meshBasicMaterial color="#2c4070" transparent opacity={0.6} /></mesh>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.22, 0]}><circleGeometry args={[R + 1.2, 64]} /><meshBasicMaterial color="#0a1124" transparent opacity={0.8} /></mesh>
        {g.edges.map(([u, v, w], k) => {
          const t = edgeTone(u, v), hot = t !== 'idle' && t !== 'dim'
          const mid: [number, number, number] = [(pos[u][0] + pos[v][0]) / 2, (pos[u][1] + pos[v][1]) / 2 + 0.2, (pos[u][2] + pos[v][2]) / 2]
          return (
            <group key={k}>
              <Rod a={pos[u]} b={pos[v]} color={hot ? TONE_HEX[t] : '#3a4a6c'} r={hot ? 0.07 : 0.025} opacity={hot ? 1 : 0.75} />
              {weighted && <Html position={mid} center zIndexRange={[4, 0]} style={{ pointerEvents: 'none' }}><span className="rounded bg-black/60 px-1 text-[10px] tabular-nums text-slate-100">{w}</span></Html>}
            </group>
          )
        })}
        {g.labels.map((l, i) => <GNode key={l} pos={pos[i]} tone={nodeFill(i)} label={l} note={nodeNote(i)} />)}
        <OrbitControls enablePan={false} minDistance={4} maxDistance={R * 5} maxPolarAngle={Math.PI / 2.05} makeDefault />
      </Stage3D>
      <Hint />
      {queue && <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs"><span className="text-ink-mute">{queueLabel}</span>{queue.length ? queue.map((q, i) => <span key={i} className="rounded border border-line-strong bg-surface-3 px-1.5 py-0.5 tabular-nums">{q}</span>) : <span className="text-ink-mute">(empty)</span>}</div>}
    </div>
  )
}




