import { ReactNode, ButtonHTMLAttributes, useState, createContext, useContext, useId } from 'react'
import { AlertTriangle, Loader2, Sparkles } from 'lucide-react'
import { motion } from 'framer-motion'
export { CountUp, Reveal, Tilt, Magnetic, useInView, usePrefersReducedMotion, prefersReducedMotion } from './motion'

export const cx = (...a: (string | false | null | undefined)[]) => a.filter(Boolean).join(' ')

/** Palette for charts / canvases (keep in sync with tailwind.config.js). */
export const palette = {
  blue: '#4F8DFF', blueStrong: '#8DB8FF', green: '#2FD8A0', greenStrong: '#7BEBC6', amber: '#F5B94A', rose: '#F4727F', violet: '#9B8CFF',
  mute: '#8491A8', grid: '#1E2738', ink: '#EEF2FA', surface: '#0C111C',
}
export const chartAxis = { fill: '#8491A8', fontSize: 11 }
export const tooltipStyle = { background: 'rgba(8,11,20,0.94)', border: '1px solid #2D3A52', borderRadius: 12, fontSize: 12, boxShadow: '0 12px 30px -10px rgba(0,0,0,0.8)', color: '#EEF2FA' }

/** Glass panel. `hero` = the one focal tile per page (brighter hairline). `glow` adds a soft accent bloom. */
export function Panel({ title, subtitle, actions, children, className, pad = true, hero = false, glow = false, id }: { title?: ReactNode; subtitle?: ReactNode; actions?: ReactNode; children?: ReactNode; className?: string; pad?: boolean; hero?: boolean; glow?: boolean; id?: string }) {
  return (
    <section id={id} className={cx('glass', hero && 'glass-hero', glow && 'shadow-glow', className)}>
      {(title || actions) && (
        <header className="relative flex flex-wrap items-start justify-between gap-3 px-5 pb-1 pt-4">
          <div className="min-w-0">
            {title && <h2 className="font-display text-[15px] font-semibold tracking-tight text-ink">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs leading-snug text-ink-mute">{subtitle}</p>}
          </div>
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className={cx('relative', pad ? 'p-5' : '', !!(title || actions) && pad && 'pt-3')}>{children}</div>
    </section>
  )
}

type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost' | 'danger'; size?: 'sm' | 'md' | 'lg'; loading?: boolean }
export function Button({ variant = 'secondary', size = 'md', loading, className, children, disabled, ...rest }: BtnProps) {
  const v = {
    primary: 'bg-gradient-to-b from-[#6BA2FF] to-[#3E7BEF] text-[#04101F] font-semibold shadow-[0_1px_0_rgba(255,255,255,0.35)_inset,0_8px_24px_-8px_rgba(79,141,255,0.7)] hover:brightness-110',
    secondary: 'bg-white/[0.05] text-ink hover:bg-white/[0.09] border border-white/10',
    ghost: 'text-ink-soft hover:text-ink hover:bg-white/[0.06]',
    danger: 'bg-danger-soft text-danger border border-danger/40 hover:bg-danger/20',
  }[variant]
  const s = { sm: 'px-2.5 py-1 text-xs rounded-lg', md: 'px-3.5 py-2 text-sm rounded-xl', lg: 'px-5 py-2.5 text-sm rounded-xl' }[size]
  return (
    <button {...rest} disabled={disabled || loading}
      className={cx('inline-flex items-center justify-center gap-2 transition-all duration-200 active:scale-[0.97] disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100', s, v, className)}>
      {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />}
      {children}
    </button>
  )
}

const tones = {
  neutral: 'bg-white/[0.05] text-ink-soft border-white/10', blue: 'bg-accent-soft/80 text-accent-strong border-accent/30',
  green: 'bg-emerald-soft/80 text-emerald-strong border-emerald/30', amber: 'bg-warn-soft/80 text-warn border-warn/30',
  red: 'bg-danger-soft/80 text-danger border-danger/30', violet: 'bg-violet-soft/80 text-violet border-violet/30',
}
export function Badge({ tone = 'neutral', children, className }: { tone?: keyof typeof tones; children: ReactNode; className?: string }) {
  return <span className={cx('inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium', tones[tone], className)}>{children}</span>
}

export function Stat({ label, value, hint, tone, icon }: { label: string; value: ReactNode; hint?: ReactNode; tone?: 'blue' | 'green' | 'amber' | 'red'; icon?: ReactNode }) {
  const c = { blue: 'text-accent-strong', green: 'text-emerald-strong', amber: 'text-warn', red: 'text-danger' }[tone || 'blue'] || 'text-ink'
  return (
    <div className="glass-flat px-4 py-3.5">
      <div className="flex items-center justify-between"><div className="eyebrow">{label}</div>{icon && <span className={cx('opacity-80', tone ? c : 'text-ink-mute')}>{icon}</span>}</div>
      <div className={cx('mt-1.5 font-display text-3xl font-semibold tabular-nums tracking-tight', tone ? c : 'text-ink')}>{value}</div>
      {hint && <div className="mt-0.5 text-xs text-ink-mute">{hint}</div>}
    </div>
  )
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx('shimmer rounded-xl', className || 'h-4 w-full')} aria-hidden />
}

/** Small inline SVG illustration used by empty states. */
export function EmptyIllustration({ className = 'h-16 w-16' }: { className?: string }) {
  const id = useId()
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden>
      <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#4F8DFF" /><stop offset="1" stopColor="#2FD8A0" /></linearGradient></defs>
      <polygon points="32,6 56,20 56,44 32,58 8,44 8,20" fill="none" stroke={`url(#${id})`} strokeWidth="1.5" opacity=".9" />
      <polygon points="32,6 56,20 32,34 8,20" fill={`url(#${id})`} opacity=".18" />
      <path d="M8,20 L32,34 L56,20 M32,34 L32,58" fill="none" stroke={`url(#${id})`} strokeWidth="1" opacity=".6" />
      <circle cx="32" cy="34" r="2.5" fill="#EEF2FA" />
    </svg>
  )
}

export function EmptyState({ title, hint, action }: { title: string; hint?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 rounded-2xl border border-dashed border-white/10 bg-white/[0.015] px-6 py-10 text-center">
      <EmptyIllustration />
      <div className="font-display text-sm font-medium text-ink">{title}</div>
      {hint && <div className="max-w-md text-xs leading-relaxed text-ink-mute">{hint}</div>}
      {action}
    </div>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-2xl border border-danger/40 bg-danger-soft/70 px-4 py-3 text-sm">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden />
      <div className="min-w-0 flex-1"><div className="font-medium text-danger">Something went wrong</div><div className="break-words text-xs text-ink-soft">{message}</div></div>
      {onRetry && <Button size="sm" onClick={onRetry}>Retry</Button>}
    </div>
  )
}

const TabsCtx = createContext<string>('')
export function Tabs({ tabs, value, onChange, children }: { tabs: { id: string; label: ReactNode }[]; value?: string; onChange?: (id: string) => void; children?: (active: string) => ReactNode }) {
  const [inner, setInner] = useState(tabs[0]?.id)
  const active = value ?? inner
  const gid = useId()
  return (
    <TabsCtx.Provider value={active}>
      <div role="tablist" className="flex gap-1 overflow-x-auto rounded-xl border border-white/[0.07] bg-white/[0.03] p-1">
        {tabs.map((t) => (
          <button key={t.id} role="tab" aria-selected={active === t.id} onClick={() => { setInner(t.id); onChange?.(t.id) }}
            className={cx('relative whitespace-nowrap rounded-lg px-3 py-1.5 text-sm transition-colors', active === t.id ? 'text-ink' : 'text-ink-mute hover:text-ink')}>
            {active === t.id && <motion.span layoutId={`tab-${gid}`} className="absolute inset-0 rounded-lg bg-white/[0.09] shadow-[0_1px_0_rgba(255,255,255,0.08)_inset]" transition={{ type: 'spring', stiffness: 420, damping: 36 }} />}
            <span className="relative">{t.label}</span>
          </button>
        ))}
      </div>
      {children && <div className="pt-4">{children(active)}</div>}
    </TabsCtx.Provider>
  )
}
export const useTab = () => useContext(TabsCtx)

export function PageHeader({ title, subtitle, actions, eyebrow }: { title: string; subtitle?: ReactNode; actions?: ReactNode; eyebrow?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        {eyebrow && <div className="eyebrow mb-1.5">{eyebrow}</div>}
        <h1 className="font-display text-2xl font-semibold tracking-tight sm:text-[28px]">{title}</h1>
        {subtitle && <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-ink-mute">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

export function ProgressBar({ value, tone = 'blue', label }: { value: number; tone?: 'blue' | 'green' | 'amber' | 'red'; label?: string }) {
  const c = { blue: 'from-[#3E7BEF] to-[#8DB8FF]', green: 'from-[#1FB383] to-[#7BEBC6]', amber: 'from-[#D99A2B] to-[#F8D488]', red: 'from-[#D9505E] to-[#F9A0A9]' }[tone]
  const v = Math.max(0, Math.min(1, value))
  return (
    <div role="progressbar" aria-label={label} aria-valuenow={Math.round(v * 100)} aria-valuemin={0} aria-valuemax={100} className="h-1.5 w-full overflow-hidden rounded-full bg-white/[0.07]">
      <div className={cx('h-full rounded-full bg-gradient-to-r transition-all duration-700', c)} style={{ width: `${v * 100}%` }} />
    </div>
  )
}

/** Circular ring gauge (2D, SVG). value 0..1 */
export function RingGauge({ value, size = 96, stroke = 8, tone = 'blue', children }: { value: number; size?: number; stroke?: number; tone?: 'blue' | 'green' | 'amber' | 'red'; children?: ReactNode }) {
  const id = useId(), r = (size - stroke) / 2, C = 2 * Math.PI * r, v = Math.max(0, Math.min(1, value))
  const [a, b] = { blue: ['#4F8DFF', '#2FD8A0'], green: ['#2FD8A0', '#7BEBC6'], amber: ['#F5B94A', '#F8D488'], red: ['#F4727F', '#F9A0A9'] }[tone]
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden>
        <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient></defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#${id})`} strokeWidth={stroke} strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - v)} style={{ transition: 'stroke-dashoffset 1s cubic-bezier(.2,.7,.2,1)' }} />
      </svg>
      <div className="absolute inset-0 grid place-items-center">{children}</div>
    </div>
  )
}

/** Small honesty/status chip, e.g. <Note>Synthetic demo data</Note>. */
export function Note({ children, icon }: { children: ReactNode; icon?: ReactNode }) {
  return <span className="inline-flex items-center gap-1.5 text-[11px] leading-snug text-ink-mute">{icon ?? <Sparkles className="h-3 w-3" aria-hidden />}{children}</span>
}

/** Colour for a 0..1 mastery value. */
export const masteryTone = (m: number): 'red' | 'amber' | 'blue' | 'green' => (m < 0.25 ? 'red' : m < 0.5 ? 'amber' : m < 0.75 ? 'blue' : 'green')
