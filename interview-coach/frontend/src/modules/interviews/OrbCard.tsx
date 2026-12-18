import { lazy, Suspense, useMemo, useState } from 'react'
import { webglOk, prefersReducedMotion } from '@/lib/Stage3D'
import { cx } from '@/ui'

const Orb3D = lazy(() => import('./Orb3D'))

/** Static CSS orb used when WebGL is unavailable or reduced motion is requested. */
function FlatOrb({ thinking }: { thinking: boolean }) {
  return (
    <div className="grid h-[190px] place-items-center rounded-xl" style={{ background: 'radial-gradient(70% 70% at 50% 50%, #0d1b3a 0%, #060a14 100%)' }} aria-hidden>
      <div className={cx('h-20 w-20 rounded-full', thinking ? 'bg-emerald-400/80 shadow-[0_0_46px_8px_rgba(52,211,160,0.35)]' : 'bg-blue-400/80 shadow-[0_0_40px_6px_rgba(79,141,255,0.3)]')} />
    </div>
  )
}

export function OrbCard({ thinking }: { thinking: boolean }) {
  const ok = useMemo(() => webglOk() && !prefersReducedMotion(), [])
  const [failed, setFailed] = useState(false)
  return (
    <div className="glass-flat overflow-hidden rounded-2xl border border-line">
      {ok && !failed ? <Suspense fallback={<FlatOrb thinking={thinking} />}><Orb3D thinking={thinking} onFail={() => setFailed(true)} /></Suspense> : <FlatOrb thinking={thinking} />}
      <div className="px-4 py-3 text-xs" role="status" aria-live="polite">
        <div className="font-medium text-ink">{thinking ? 'Evaluating your answer' : 'Interviewer ready'}</div>
        <p className="mt-0.5 text-ink-mute">Reflects the request state only. It does not listen to or watch you.</p>
      </div>
    </div>
  )
}
