import { useFrame } from '@react-three/fiber'
import { useRef } from 'react'
import * as THREE from 'three'
import { SceneCanvas, GlowSprite } from '@/ui/three'

const N = 56
const lerpCol = (t: number) => new THREE.Color('#4F8DFF').lerp(new THREE.Color('#2FD8A0'), t)

function Ring({ score, still }: { score: number; still: boolean }) {
  const g = useRef<THREE.Group>(null)
  const segs = useRef<(THREE.Mesh | null)[]>([])
  const reveal = useRef(still ? 1 : 0)
  const lit = Math.round((Math.max(0, Math.min(100, score)) / 100) * N)
  useFrame(({ clock }, dt) => {
    reveal.current = Math.min(1, reveal.current + dt * 0.6)
    const e = 1 - Math.pow(1 - reveal.current, 3), n = lit * e
    segs.current.forEach((m, i) => {
      if (!m) return
      const on = i < n, mat = m.material as THREE.MeshPhysicalMaterial
      mat.emissiveIntensity = on ? 0.9 : 0.05; mat.opacity = on ? 1 : 0.28
      m.scale.setScalar(on ? 1 + 0.25 * Math.max(0, 1 - (n - i) / 3) : 0.8)
    })
    if (g.current && !still) { g.current.rotation.x = -0.55 + Math.sin(clock.elapsedTime * 0.5) * 0.08; g.current.rotation.y = Math.sin(clock.elapsedTime * 0.35) * 0.22 }
  })
  return (
    <group ref={g} rotation={[-0.55, 0, 0]}>
      <GlowSprite color="#4F8DFF" scale={6.2} opacity={0.22} />
      <mesh><torusGeometry args={[2, 0.015, 8, 120]} /><meshBasicMaterial color="#8DB8FF" transparent opacity={0.35} /></mesh>
      <mesh><torusGeometry args={[1.38, 0.01, 8, 120]} /><meshBasicMaterial color="#8DB8FF" transparent opacity={0.2} /></mesh>
      {Array.from({ length: N }, (_, i) => {
        const a = Math.PI / 2 - (i / N) * Math.PI * 2, c = lerpCol(i / N)
        return (
          <mesh key={i} ref={(m) => { segs.current[i] = m }} position={[Math.cos(a) * 1.7, Math.sin(a) * 1.7, 0]} rotation={[0, 0, a]}>
            <boxGeometry args={[0.3, 0.075, 0.2]} />
            <meshPhysicalMaterial color={c} emissive={c} emissiveIntensity={0.05} roughness={0.15} metalness={0.3} clearcoat={1} clearcoatRoughness={0.1} transparent opacity={0.3} />
          </mesh>
        )
      })}
      <ambientLight intensity={0.6} /><directionalLight position={[3, 4, 5]} intensity={1.6} /><pointLight position={[-3, -2, 3]} color="#2FD8A0" intensity={1.2} />
    </group>
  )
}

export default function ReadinessGauge3D({ score, reducedMotion, onFail, fallback }: { score: number; reducedMotion: boolean; onFail?: () => void; fallback?: React.ReactNode }) {
  return (
    <SceneCanvas label={`3D readiness gauge, ${score} out of 100`} className="h-full w-full" camera={{ position: [0, 0, 6.2], fov: 42 }} onFail={onFail} still={reducedMotion} fallback={fallback}>
      <Ring score={score} still={reducedMotion} />
    </SceneCanvas>
  )
}
