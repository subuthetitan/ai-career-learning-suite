import { useFrame } from '@react-three/fiber'
import { useRef, useMemo } from 'react'
import * as THREE from 'three'
import { SceneCanvas, GlowSprite, Stars } from '@/ui/three'

function Forge({ still }: { still: boolean }) {
  const core = useRef<THREE.Group>(null), orbit = useRef<THREE.Group>(null), sparks = useRef<THREE.Points>(null)
  const sp = useMemo(() => { const a = new Float32Array(260 * 3); let s = 7; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647); for (let i = 0; i < 260; i++) { const rad = 2.4 + r() * 2.4, th = r() * 6.283, y = (r() - 0.5) * 2.4; a[i * 3] = Math.cos(th) * rad; a[i * 3 + 1] = y; a[i * 3 + 2] = Math.sin(th) * rad } return a }, [])
  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime
    if (still) return
    if (core.current) { core.current.rotation.y += dt * 0.25; core.current.rotation.x = Math.sin(t * 0.4) * 0.2; core.current.position.y = Math.sin(t * 0.8) * 0.12 }
    if (orbit.current) { orbit.current.rotation.y -= dt * 0.12; orbit.current.rotation.z = 0.35 }
    if (sparks.current) sparks.current.rotation.y += dt * 0.05
  })
  return (
    <>
      <fog attach="fog" args={['#05070D', 8, 20]} />
      <ambientLight intensity={0.45} /><directionalLight position={[4, 5, 4]} intensity={2} color="#CFE0FF" /><pointLight position={[-4, -2, 3]} intensity={2.5} color="#2FD8A0" /><pointLight position={[3, -3, -3]} intensity={1.6} color="#4F8DFF" />
      <GlowSprite color="#4F8DFF" scale={5.5} opacity={0.25} /><GlowSprite color="#2FD8A0" scale={3.2} opacity={0.18} position={[0.5, -0.4, 0]} />
      <group ref={core}>
        <mesh><icosahedronGeometry args={[1.35, 1]} /><meshPhysicalMaterial color="#2A5BC4" roughness={0.12} metalness={0.4} clearcoat={1} flatShading transparent opacity={0.92} emissive="#16408f" emissiveIntensity={0.5} /></mesh>
        <mesh scale={1.04}><icosahedronGeometry args={[1.35, 1]} /><meshBasicMaterial color="#8DB8FF" wireframe transparent opacity={0.55} /></mesh>
        <mesh scale={0.5}><octahedronGeometry args={[1, 0]} /><meshStandardMaterial color="#2FD8A0" emissive="#2FD8A0" emissiveIntensity={1.4} flatShading /></mesh>
      </group>
      <group ref={orbit}>
        <mesh rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[2.4, 0.012, 8, 160]} /><meshBasicMaterial color="#8DB8FF" transparent opacity={0.5} /></mesh>
        <mesh rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[3.1, 0.008, 8, 160]} /><meshBasicMaterial color="#2FD8A0" transparent opacity={0.35} /></mesh>
        {[0, 1.7, 3.6, 5].map((a, i) => <mesh key={i} position={[Math.cos(a) * (i % 2 ? 3.1 : 2.4), 0, Math.sin(a) * (i % 2 ? 3.1 : 2.4)]}><sphereGeometry args={[0.1, 16, 16]} /><meshStandardMaterial color={i % 2 ? '#2FD8A0' : '#8DB8FF'} emissive={i % 2 ? '#2FD8A0' : '#8DB8FF'} emissiveIntensity={1.5} /></mesh>)}
      </group>
      <points ref={sparks}><bufferGeometry><bufferAttribute attach="attributes-position" array={sp} count={260} itemSize={3} /></bufferGeometry><pointsMaterial color="#F5B94A" size={0.05} sizeAttenuation transparent opacity={0.8} depthWrite={false} blending={THREE.AdditiveBlending} /></points>
      <Stars count={400} radius={25} size={0.06} speed={0.004} />
    </>
  )
}

export default function GateScene({ reducedMotion }: { reducedMotion: boolean }) {
  return <SceneCanvas label="Decorative 3D FORGE emblem" className="h-full w-full" camera={{ position: [0, 0, 8], fov: 45 }} still={reducedMotion}><Forge still={reducedMotion} /></SceneCanvas>
}
