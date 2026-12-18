import { Suspense, useEffect, useId, useState } from 'react'
import { NavLink, Route, Routes, useLocation, Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Menu, X, ShieldCheck, ChevronsUpDown, Search, PanelLeftClose, PanelLeftOpen, ChevronRight, Compass } from 'lucide-react'
import { routes } from './routes'
import { api, useProfile, Profile } from './lib/api'
import { Skeleton, Badge, Button, cx, usePrefersReducedMotion } from './ui'
import ProfileGate from './ProfileGate'
import Ambient from './shell/Ambient'
import CommandPalette from './shell/CommandPalette'

function ModeBadge() {
  const [h, setH] = useState<any>(null)
  useEffect(() => { const f = () => api('/health').then(setH).catch(() => setH({ mode: 'down' })); f(); const t = setInterval(f, 15000); return () => clearInterval(t) }, [])
  if (!h) return null
  if (h.mode === 'down') return <Badge tone="red">Backend offline</Badge>
  return h.mode === 'live'
    ? <Badge tone="green" className="whitespace-nowrap"><span className="h-1.5 w-1.5 rounded-full bg-emerald" />LIVE AI - {h.provider}</Badge>
    : <Badge tone="amber" className="whitespace-nowrap"><span className="h-1.5 w-1.5 rounded-full bg-warn" />OFFLINE DEMO MODE</Badge>
}

export function Logo({ size = 30 }: { size?: number }) {
  const id = useId()
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#6BA2FF" /><stop offset="1" stopColor="#2FD8A0" /></linearGradient></defs>
      <polygon points="16,2 29,9.5 29,22.5 16,30 3,22.5 3,9.5" fill={`url(#${id})`} opacity=".16" stroke={`url(#${id})`} strokeWidth="1.4" />
      <polygon points="16,2 29,9.5 16,17 3,9.5" fill={`url(#${id})`} opacity=".9" />
      <polygon points="16,17 29,9.5 29,22.5 16,30" fill="#0B1A33" opacity=".55" />
      <polyline points="16,17 16,30" stroke="#EEF2FA" strokeOpacity=".5" strokeWidth=".8" />
    </svg>
  )
}

export default function App() {
  const { profileId, profile, setProfile, setProfileId } = useProfile()
  const [open, setOpen] = useState(false)
  const [pal, setPal] = useState(false)
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('forge.sidebar') === '0')
  const loc = useLocation()
  const reduced = usePrefersReducedMotion()
  const navId = useId()
  useEffect(() => setOpen(false), [loc.pathname])
  useEffect(() => {
    if (!profileId) return
    api<Profile>('/profiles/me').then(setProfile).catch(() => setProfileId(null))
  }, [profileId])
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setPal((p) => !p) } }
    window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k)
  }, [])
  const toggleSide = () => setCollapsed((c) => { localStorage.setItem('forge.sidebar', c ? '1' : '0'); return !c })

  if (!profileId || !profile) return <ProfileGate loading={!!profileId} />

  const current = routes.find((r) => (r.path === '/' ? loc.pathname === '/' : loc.pathname.startsWith(r.path)))
  const nav = (compact: boolean) => (
    <nav aria-label="Main" className="flex flex-col gap-0.5 px-3 py-2">
      {routes.map((r) => (
        <NavLink key={r.path} to={r.path} end={r.path === '/'} aria-label={r.label} title={compact ? r.label : undefined}
          className={({ isActive }) => cx('group relative flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition-colors', compact && 'justify-center px-0', isActive ? 'text-ink' : 'text-ink-mute hover:bg-white/[0.04] hover:text-ink')}>
          {({ isActive }) => (<>
            {isActive && <motion.span layoutId={`nav-active-${navId}${compact ? 'c' : ''}`} className="absolute inset-0 rounded-xl bg-gradient-to-r from-accent/20 to-accent/5 ring-1 ring-inset ring-accent/25" transition={{ type: 'spring', stiffness: 420, damping: 36 }} />}
            {isActive && <span className="absolute left-0 top-2 bottom-2 w-[3px] rounded-full bg-gradient-to-b from-accent-strong to-emerald" />}
            <r.icon className={cx('relative h-[18px] w-[18px] shrink-0', isActive ? 'text-accent-strong' : 'group-hover:text-ink-soft')} aria-hidden />
            {!compact && <span className="relative truncate">{r.label}</span>}
          </>)}
        </NavLink>
      ))}
    </nav>
  )
  const brand = (compact: boolean) => (
    <div className={cx('flex items-center gap-3 px-5 py-5', compact && 'justify-center px-0')}>
      <Logo size={compact ? 28 : 32} />
      {!compact && <div><div className="font-display text-[17px] font-semibold leading-none tracking-tight">FORGE</div><div className="mt-1 text-[10px] uppercase tracking-[0.18em] text-ink-mute">Interview Intelligence</div></div>}
    </div>
  )
  const profileBtn = (compact: boolean) => (
    <button onClick={() => setProfileId(null)} title="Switch local profile (not authentication)" aria-label={`Switch local profile. Current: ${profile.name}`}
      className={cx('m-3 flex items-center gap-3 rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-2.5 text-left transition-colors hover:bg-white/[0.07]', compact && 'justify-center px-0')}>
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-gradient-to-br from-accent to-emerald text-xs font-bold text-[#04101F]">{profile.name.slice(0, 1).toUpperCase()}</span>
      {!compact && <><span className="min-w-0 flex-1"><span className="block truncate text-sm text-ink">{profile.name}</span><span className="block truncate text-[11px] text-ink-mute">{profile.is_demo ? 'Demo profile - synthetic data' : 'Local profile'}</span></span><ChevronsUpDown className="h-3.5 w-3.5 text-ink-mute" aria-hidden /></>}
    </button>
  )

  return (
    <div className="relative flex h-full">
      <Ambient />
      <aside className={cx('relative z-10 hidden shrink-0 flex-col border-r border-white/[0.06] bg-surface-0/70 backdrop-blur-xl transition-[width] duration-300 lg:flex', collapsed ? 'w-[76px]' : 'w-64')}>
        {brand(collapsed)}
        <div className="flex-1 overflow-y-auto">{nav(collapsed)}</div>
        {profileBtn(collapsed)}
        <button onClick={toggleSide} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} className="mx-3 mb-3 flex items-center justify-center gap-2 rounded-xl py-1.5 text-xs text-ink-mute hover:bg-white/[0.05] hover:text-ink">
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <><PanelLeftClose className="h-4 w-4" />Collapse</>}
        </button>
      </aside>
      {open && <div className="fixed inset-0 z-40 lg:hidden"><div className="absolute inset-0 bg-black/70" onClick={() => setOpen(false)} /><aside className="absolute inset-y-0 left-0 flex w-72 flex-col overflow-y-auto border-r border-white/10 bg-surface-0">{brand(false)}<div className="flex-1">{nav(false)}</div>{profileBtn(false)}</aside></div>}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-white/[0.06] bg-surface-0/60 px-4 py-2.5 backdrop-blur-xl sm:px-6">
          <button className="rounded-lg p-1.5 text-ink-soft hover:bg-white/[0.06] lg:hidden" aria-label="Open navigation" onClick={() => setOpen(!open)}>{open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}</button>
          <nav aria-label="Breadcrumb" className="hidden min-w-0 items-center gap-1.5 text-sm sm:flex">
            <Link to="/" className="text-ink-mute hover:text-ink">FORGE</Link><ChevronRight className="h-3.5 w-3.5 text-ink-mute" aria-hidden />
            <span className="truncate font-medium text-ink" aria-current="page">{current?.label ?? 'Not found'}</span>
          </nav>
          <button onClick={() => setPal(true)} aria-label="Open command palette (Ctrl K)" className="ml-auto flex min-w-0 items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs text-ink-mute transition-colors hover:bg-white/[0.08] hover:text-ink sm:ml-4 sm:w-64">
            <Search className="h-3.5 w-3.5 shrink-0" aria-hidden /><span className="hidden flex-1 text-left sm:inline">Search or jump to...</span><kbd className="hidden rounded border border-white/10 px-1.5 py-0.5 text-[10px] sm:inline">Ctrl K</kbd>
          </button>
          <div className="hidden items-center gap-2 md:flex">{profile.is_demo ? <Badge tone="amber">Synthetic demo data</Badge> : null}<ModeBadge /></div>
        </header>
        <main className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-[1600px] p-4 sm:p-6 lg:p-8">
            <motion.div key={loc.pathname} initial={reduced ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3, ease: [0.2, 0.7, 0.2, 1] }}>
              <Suspense fallback={<div className="space-y-3"><Skeleton className="h-9 w-56" /><Skeleton className="h-44" /><Skeleton className="h-64" /></div>}>
                <Routes>
                  {routes.map((r) => <Route key={r.path} path={r.path} element={<r.component />} />)}
                  <Route path="*" element={<NotFound />} />
                </Routes>
              </Suspense>
            </motion.div>
            <footer className="mt-10 flex flex-wrap items-center justify-between gap-2 border-t border-white/[0.05] pt-4 text-[11px] text-ink-mute">
              <span className="flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5" aria-hidden />Local profile selector, not authentication. Data stays on this machine.</span>
              <span className="md:hidden flex gap-2">{profile.is_demo ? <Badge tone="amber">Synthetic demo data</Badge> : null}<ModeBadge /></span>
            </footer>
          </div>
        </main>
      </div>
      <CommandPalette open={pal} onClose={() => setPal(false)} />
    </div>
  )
}

function NotFound() {
  return (
    <div className="grid place-items-center py-24 text-center">
      <Compass className="h-12 w-12 text-accent-strong" aria-hidden />
      <h1 className="mt-4 font-display text-3xl font-semibold"><span className="text-grad">404</span> - off the map</h1>
      <p className="mt-2 max-w-sm text-sm text-ink-mute">That page does not exist. Use the sidebar, or press Ctrl K to jump anywhere.</p>
      <Link to="/" className="mt-5"><Button variant="primary">Back to Overview</Button></Link>
    </div>
  )
}
