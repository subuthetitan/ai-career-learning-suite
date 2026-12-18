import { Canvas } from '@react-three/fiber'
import { Component, ReactNode, useEffect, useRef, useState } from 'react'

/** Shared, defensive wrapper for every 3D stage in the app: DPR cap, render loop pauses while the canvas is
 *  offscreen or the tab is hidden, WebGL failure / context loss reports via onFail so callers fall back to 2D. */
export function webglOk() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false }
}
export function prefersReducedMotion() {
  return typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}

class Boundary extends Component<{ children: ReactNode; onFail?: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch() { this.props.onFail?.() }
  render() { return this.state.failed ? null : this.props.children }
}

export function Stage3D({ children, camera, label, className = '', height = 360, onFail, background, continuous = false }: { continuous?: boolean;
  children: ReactNode; camera?: { position: [number, number, number]; fov?: number }; label: string; className?: string; height?: number | string
  onFail?: () => void; background?: string
}) {
  const host = useRef<HTMLDivElement>(null)
  const [visible, setVisible] = useState(true)
  const [tabVisible, setTabVisible] = useState(true)
  useEffect(() => {
    const el = host.current
    if (!el) return
    const io = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { threshold: 0.01 }) : null
    io?.observe(el)
    const vis = () => setTabVisible(document.visibilityState === 'visible')
    document.addEventListener('visibilitychange', vis)
    return () => { io?.disconnect(); document.removeEventListener('visibilitychange', vis) }
  }, [])
  return (
    <div ref={host} className={`relative overflow-hidden rounded-xl ${className}`} style={{ height, background: background ?? 'radial-gradient(120% 90% at 50% 0%, #101a33 0%, #070b16 70%)' }} role="img" aria-label={label}>
      <Boundary onFail={onFail}>
        <Canvas camera={{ position: camera?.position ?? [0, 3, 9], fov: camera?.fov ?? 45 }} dpr={[1, 1.75]} frameloop={!visible || !tabVisible ? 'never' : continuous ? 'always' : 'demand'}
          gl={{ antialias: true, alpha: true, powerPreference: 'default' }}
          onCreated={({ gl }) => { gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); onFail?.() }) }}>
          {children}
        </Canvas>
      </Boundary>
    </div>
  )
}

export const TONE_HEX = { idle: '#5f7fb8', active: '#5B9BFF', good: '#34D3A0', warn: '#F2B84B', bad: '#F0707A', dim: '#2b3652' } as const


