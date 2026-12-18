import { SceneCanvas, Stars } from '@/ui/three'

/** Ambient drifting starfield (cheap points). Lazy-loaded by Ambient. */
export default function StarfieldCanvas() {
  return (
    <SceneCanvas label="Decorative starfield" className="absolute inset-0" camera={{ position: [0, 0, 12], fov: 55 }}>
      <Stars count={650} radius={38} size={0.08} speed={0.006} />
      <Stars count={160} radius={26} size={0.14} color="#7BEBC6" speed={-0.009} />
    </SceneCanvas>
  )
}
