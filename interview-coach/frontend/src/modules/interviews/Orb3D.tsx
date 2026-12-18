import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { MeshDistortMaterial } from '@react-three/drei'
import * as THREE from 'three'
import { Stage3D } from '@/lib/Stage3D'

/** Interviewer orb. `thinking` mirrors the REAL in-flight request state (an answer is being evaluated); otherwise it idles.
 *  It is not audio-reactive and does not sense the user in any way. */
function Orb({ thinking }: { thinking: boolean }) {
  const core = useRef<THREE.Mesh>(null)
  const shell = useRef<THREE.Mesh>(null)
  const r1 = useRef<THREE.Mesh>(null)
  const r2 = useRef<THREE.Mesh>(null)
  const mat = useRef<any>(null)
  const k = useRef(0)
  const idle = new THREE.Color('#4f8dff'), busy = new THREE.Color('#34D3A0')
  useFrame(({ clock }, dt) => {
    k.current = THREE.MathUtils.damp(k.current, thinking ? 1 : 0, 3, dt)
    const t = clock.elapsedTime, s = 1 + Math.sin(t * (1 + k.current * 4)) * (0.025 + k.current * 0.05)
    core.current?.scale.setScalar(s)
    if (shell.current) { shell.current.rotation.y += dt * (0.12 + k.current * 0.6); shell.current.rotation.x += dt * 0.05 }
    if (r1.current) r1.current.rotation.z += dt * (0.3 + k.current * 2.2)
    if (r2.current) r2.current.rotation.x += dt * (0.2 + k.current * 1.6)
    if (mat.current) { mat.current.color.copy(idle).lerp(busy, k.current); mat.current.emissive.copy(mat.current.color); mat.current.distort = 0.22 + k.current * 0.25; mat.current.speed = 1 + k.current * 3 }
  })
  return (
    <group>
      <mesh ref={core}><sphereGeometry args={[1, 64, 64]} /><MeshDistortMaterial ref={mat} color="#4f8dff" emissive="#4f8dff" emissiveIntensity={0.55} roughness={0.2} metalness={0.4} distort={0.22} speed={1} /></mesh>
      <mesh ref={shell} scale={1.45}><icosahedronGeometry args={[1, 1]} /><meshBasicMaterial color="#8DB8FF" wireframe transparent opacity={0.22} /></mesh>
      <mesh ref={r1} rotation={[1.2, 0, 0]}><torusGeometry args={[1.85, 0.012, 8, 120]} /><meshBasicMaterial color="#8DB8FF" transparent opacity={0.55} /></mesh>
      <mesh ref={r2} rotation={[0.3, 0.9, 0]}><torusGeometry args={[2.1, 0.01, 8, 120]} /><meshBasicMaterial color="#34D3A0" transparent opacity={0.35} /></mesh>
    </group>
  )
}

export default function Orb3D({ thinking, onFail }: { thinking: boolean; onFail: () => void }) {
  return (
    <Stage3D label="Interviewer orb" height={190} continuous camera={{ position: [0, 0, 5.6], fov: 42 }} onFail={onFail} background="radial-gradient(70% 70% at 50% 50%, #0d1b3a 0%, #060a14 100%)">
      <ambientLight intensity={0.5} /><pointLight position={[3, 3, 4]} intensity={2} color="#8DB8FF" /><pointLight position={[-3, -2, 2]} intensity={1} color="#34D3A0" />
      <Orb thinking={thinking} />
    </Stage3D>
  )
}

