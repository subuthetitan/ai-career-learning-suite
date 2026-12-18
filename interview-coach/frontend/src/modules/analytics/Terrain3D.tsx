import { useFrame } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { SceneCanvas, GlowSprite } from '@/ui/three'

const WEEKS = 17

function Bars({ data, still }: { data: { d: string; n: number; minutes: number }[]; still: boolean }) {
  const ref = useRef<THREE.InstancedMesh>(null)
  const cells = useMemo(() => {
    const map = new Map(data.map((x) => [x.d, x])); const today = new Date(); today.setHours(0, 0, 0, 0)
    const first = new Date(today); first.setDate(first.getDate() - WEEKS * 7 + 1); const off = (first.getDay() + 6) % 7
    return Array.from({ length: WEEKS * 7 }, (_, i) => { const d = new Date(first); d.setDate(first.getDate() + i); const v = map.get(d.toISOString().slice(0, 10)); return { col: Math.floor((i + off) / 7), row: (i + off) % 7, m: v?.minutes ?? 0 } })
  }, [data])
  const grow = useRef(still ? 1 : 0)
  const tmp = useMemo(() => new THREE.Object3D(), [])
  const color = useMemo(() => new THREE.Color(), [])
  useFrame((_, dt) => {
    const m = ref.current; if (!m) return
    grow.current = Math.min(1, grow.current + dt * 0.9); const e = 1 - Math.pow(1 - grow.current, 3)
    cells.forEach((c, i) => {
      const h = Math.max(0.06, (Math.min(c.m, 180) / 180) * 3.2) * e
      tmp.position.set((c.col - WEEKS / 2) * 0.5, h / 2, (c.row - 3) * 0.5); tmp.scale.set(0.4, h, 0.4); tmp.updateMatrix(); m.setMatrixAt(i, tmp.matrix)
      const t = Math.min(1, c.m / 150); color.set(c.m === 0 ? '#1B2438' : '#4F8DFF').lerp(new THREE.Color('#2FD8A0'), c.m === 0 ? 0 : t); m.setColorAt(i, color)
    })
    m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true
  })
  return <instancedMesh ref={ref} args={[undefined, undefined, cells.length]}><boxGeometry args={[1, 1, 1]} /><meshStandardMaterial roughness={0.35} metalness={0.2} emissiveIntensity={0.25} emissive="#1D4FA8" /></instancedMesh>
}

export default function Terrain3D({ data, reducedMotion, onFail }: { data: { d: string; n: number; minutes: number }[]; reducedMotion: boolean; onFail: () => void }) {
  const [auto, setAuto] = useState(!reducedMotion)
  return (
    <SceneCanvas label="3D practice terrain: bar height shows minutes practised per day" className="h-full w-full" camera={{ position: [6, 5.5, 8.5], fov: 42 }} onFail={onFail} still={reducedMotion}>
      <fog attach="fog" args={['#05070D', 12, 26]} />
      <ambientLight intensity={0.6} /><directionalLight position={[5, 8, 4]} intensity={1.6} /><pointLight position={[-6, 3, -4]} color="#2FD8A0" intensity={1.4} />
      <GlowSprite color="#4F8DFF" scale={16} opacity={0.12} position={[0, 0, 0]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]}><planeGeometry args={[10.5, 4.4]} /><meshBasicMaterial color="#0C111C" transparent opacity={0.8} /></mesh>
      <gridHelper args={[10.5, 21, '#2D3A52', '#1E2738']} scale={[1, 1, 0.42]} />
      <Bars data={data} still={reducedMotion} />
      <OrbitControls enablePan={false} enableDamping autoRotate={auto} autoRotateSpeed={0.5} minDistance={6} maxDistance={18} maxPolarAngle={Math.PI / 2.1} onStart={() => setAuto(false)} />
    </SceneCanvas>
  )
}
