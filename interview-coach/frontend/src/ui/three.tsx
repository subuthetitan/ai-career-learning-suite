/**
 * Shared react-three-fiber helpers. Import ONLY from lazy-loaded (React.lazy) modules so three stays out of the main chunk.
 *  - webglOk(): feature-detect
 *  - SceneCanvas: Canvas with DPR cap 1.75, pause-when-offscreen/hidden (frameloop demand<->always), error boundary + context-loss fallback
 *  - SceneBoundary: error boundary only
 *  - Stars: slow drifting point field
 *  - GlowSprite: additive radial-gradient halo billboard
 */
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Component, ReactNode, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { useInView, usePrefersReducedMotion } from './motion'

export function webglOk(): boolean { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false } }

export class SceneBoundary extends Component<{ children: ReactNode; fallback?: ReactNode; onFail?: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch() { this.props.onFail?.() }
  render() { return this.state.failed ? (this.props.fallback ?? null) : this.props.children }
}

/** Keeps the loop running only while visible; `always` forces continuous rendering (animations), else demand. */
function Visibility({ active }: { active: boolean }) {
  const { gl, invalidate, setFrameloop } = useThree()
  useEffect(() => {
    const f = () => setFrameloop(active && !document.hidden ? 'always' : 'never')
    f(); document.addEventListener('visibilitychange', f)
    return () => document.removeEventListener('visibilitychange', f)
  }, [active, setFrameloop, gl, invalidate])
  return null
}

export function SceneCanvas({ children, camera, className, label, onFail, fallback, still = false, style }: {
  children: ReactNode; camera?: any; className?: string; label: string; onFail?: () => void; fallback?: ReactNode; still?: boolean; style?: React.CSSProperties
}) {
  const [ref, inView] = useInView<HTMLDivElement>()
  const reduced = usePrefersReducedMotion()
  const [failed, setFailed] = useState(!webglOk())
  useEffect(() => { if (failed) onFail?.() }, [failed])
  if (failed) return <>{fallback ?? null}</>
  return (
    <div ref={ref} className={className} style={{ position: 'relative', ...style }}>
      <SceneBoundary fallback={fallback} onFail={() => { setFailed(true) }}>
        <Canvas camera={camera ?? { position: [0, 0, 9], fov: 50 }} dpr={[1, 1.75]} frameloop={still || reduced ? 'demand' : 'always'}
          gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
          onCreated={({ gl }) => { gl.setClearColor(0x000000, 0); gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); setFailed(true) }) }}
          aria-label={label} role="img">
          {!still && !reduced && <Visibility active={inView} />}
          <Suspense fallback={null}>{children}</Suspense>
        </Canvas>
      </SceneBoundary>
    </div>
  )
}

export function Stars({ count = 700, radius = 40, size = 0.07, color = '#9DB8FF', speed = 0.01 }: { count?: number; radius?: number; size?: number; color?: string; speed?: number }) {
  const ref = useRef<THREE.Points>(null)
  const reduced = usePrefersReducedMotion()
  const pos = useMemo(() => {
    const a = new Float32Array(count * 3); let s = 1337
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647)
    for (let i = 0; i < count; i++) { const r = radius * (0.35 + rnd() * 0.65), th = rnd() * Math.PI * 2, ph = Math.acos(2 * rnd() - 1); a[i * 3] = r * Math.sin(ph) * Math.cos(th); a[i * 3 + 1] = r * Math.cos(ph); a[i * 3 + 2] = r * Math.sin(ph) * Math.sin(th) }
    return a
  }, [count, radius])
  useFrame((_, dt) => { if (ref.current && !reduced) ref.current.rotation.y += dt * speed })
  return <points ref={ref}><bufferGeometry><bufferAttribute attach="attributes-position" array={pos} count={count} itemSize={3} /></bufferGeometry>
    <pointsMaterial color={color} size={size} sizeAttenuation transparent opacity={0.75} depthWrite={false} /></points>
}

let _tex: THREE.Texture | null = null
export function glowTexture(): THREE.Texture {
  if (_tex) return _tex
  const c = document.createElement('canvas'); c.width = c.height = 128
  const g = c.getContext('2d')!, gr = g.createRadialGradient(64, 64, 0, 64, 64, 64)
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128)
  _tex = new THREE.CanvasTexture(c); return _tex
}
export function GlowSprite({ color, scale = 1, opacity = 0.6, position }: { color: string; scale?: number; opacity?: number; position?: [number, number, number] }) {
  return <sprite position={position} scale={[scale, scale, 1]}><spriteMaterial map={glowTexture()} color={color} transparent opacity={opacity} depthWrite={false} blending={THREE.AdditiveBlending} /></sprite>
}
