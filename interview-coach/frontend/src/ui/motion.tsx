import { ReactNode, useEffect, useRef, useState, CSSProperties } from 'react'
import { motion } from 'framer-motion'

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}
export function usePrefersReducedMotion(): boolean {
  const [r, setR] = useState(prefersReducedMotion)
  useEffect(() => {
    const m = window.matchMedia?.('(prefers-reduced-motion: reduce)'); if (!m) return
    const f = () => setR(m.matches); m.addEventListener('change', f); return () => m.removeEventListener('change', f)
  }, [])
  return r
}

/** True while the element intersects the viewport (use to pause 3D loops / animations offscreen). */
export function useInView<T extends HTMLElement>(margin = '100px') {
  const ref = useRef<T>(null)
  const [inView, setIn] = useState(true)
  useEffect(() => {
    const el = ref.current; if (!el || typeof IntersectionObserver === 'undefined') return
    const io = new IntersectionObserver(([e]) => setIn(e.isIntersecting), { rootMargin: margin })
    io.observe(el); return () => io.disconnect()
  }, [margin])
  return [ref, inView] as const
}

/** Animated number (ease-out). Renders final value immediately under reduced motion. */
export function CountUp({ value, decimals = 0, duration = 900, suffix = '', prefix = '', className }: { value: number; decimals?: number; duration?: number; suffix?: string; prefix?: string; className?: string }) {
  const reduced = usePrefersReducedMotion()
  const [v, setV] = useState(reduced ? value : 0)
  const from = useRef(0)
  useEffect(() => {
    if (reduced) { setV(value); return }
    const start = performance.now(), a = from.current; let raf = 0
    const tick = (t: number) => {
      const p = Math.min(1, (t - start) / duration), e = 1 - Math.pow(1 - p, 3)
      const cur = a + (value - a) * e; setV(cur); from.current = cur
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick); return () => cancelAnimationFrame(raf)
  }, [value, duration, reduced])
  return <span className={`tnum ${className || ''}`}>{prefix}{v.toFixed(decimals)}{suffix}</span>
}

/** Staged entrance. `delay` in seconds. */
export function Reveal({ children, delay = 0, y = 12, className, style }: { children: ReactNode; delay?: number; y?: number; className?: string; style?: CSSProperties }) {
  const reduced = usePrefersReducedMotion()
  if (reduced) return <div className={className} style={style}>{children}</div>
  return <motion.div className={className} style={style as any} initial={{ opacity: 0, y }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay, ease: [0.2, 0.7, 0.2, 1] }}>{children}</motion.div>
}

/** CSS 3D hover tilt (perspective). Disabled under reduced motion / touch. */
export function Tilt({ children, max = 5, className }: { children: ReactNode; max?: number; className?: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const reduced = usePrefersReducedMotion()
  const move = (e: React.PointerEvent) => {
    const el = ref.current; if (!el || reduced || e.pointerType === 'touch') return
    const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5
    el.style.transform = `perspective(900px) rotateX(${(-y * max).toFixed(2)}deg) rotateY(${(x * max).toFixed(2)}deg) translateZ(0)`
  }
  const leave = () => { if (ref.current) ref.current.style.transform = '' }
  return <div ref={ref} onPointerMove={move} onPointerLeave={leave} className={`tilt ${className || ''}`}>{children}</div>
}

/** Button that gently follows the cursor. */
export function Magnetic({ children, strength = 0.25, className }: { children: ReactNode; strength?: number; className?: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const reduced = usePrefersReducedMotion()
  return (
    <div ref={ref} className={`inline-block transition-transform duration-200 ease-out ${className || ''}`}
      onPointerMove={(e) => { const el = ref.current; if (!el || reduced) return; const r = el.getBoundingClientRect(); el.style.transform = `translate(${((e.clientX - r.left - r.width / 2) * strength).toFixed(1)}px, ${((e.clientY - r.top - r.height / 2) * strength).toFixed(1)}px)` }}
      onPointerLeave={() => { if (ref.current) ref.current.style.transform = '' }}>{children}</div>
  )
}
