import { lazy, Suspense } from 'react'
import { usePrefersReducedMotion } from '@/ui'

const Starfield = lazy(() => import('./StarfieldCanvas'))

/** Fixed ambient background: colour blooms + perspective grid + grain (CSS) and a drifting 3D starfield (skipped for reduced motion). */
export default function Ambient() {
  const reduced = usePrefersReducedMotion()
  return (
    <div className="ambient" aria-hidden>
      {!reduced && <Suspense fallback={null}><div className="absolute inset-0 opacity-70"><Starfield /></div></Suspense>}
    </div>
  )
}
