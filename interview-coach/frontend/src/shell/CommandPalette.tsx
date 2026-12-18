import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { Search, CornerDownLeft, Mic, Code2, ArrowRight } from 'lucide-react'
import { routes } from '@/routes'
import { api } from '@/lib/api'
import { cx } from '@/ui'

interface Cmd { id: string; label: string; hint: string; group: string; icon: any; run: () => void }
const INTERVIEW_TYPES: [string, string][] = [['technical', 'Technical (CS fundamentals)'], ['dsa', 'DSA'], ['behavioral', 'Behavioral'], ['hr', 'HR'], ['system-design', 'System design'], ['mixed', 'Mixed'], ['resume', 'Resume-based'], ['project', 'Project-based']]

export default function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const [idx, setIdx] = useState(0)
  const [problems, setProblems] = useState<{ id: string; title: string }[]>([])
  const input = useRef<HTMLInputElement>(null)
  const prev = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (!open) return
    prev.current = document.activeElement as HTMLElement; setQ(''); setIdx(0)
    setTimeout(() => input.current?.focus(), 30)
    api<any[]>('/coding/problems').then((p) => setProblems(p.map((x) => ({ id: x.id, title: x.title })))).catch(() => {})
    return () => prev.current?.focus?.()
  }, [open])

  const cmds = useMemo<Cmd[]>(() => [
    ...routes.map((r) => ({ id: 'go' + r.path, label: r.label, hint: 'Go to page', group: 'Navigate', icon: r.icon, run: () => nav(r.path) })),
    ...INTERVIEW_TYPES.map(([t, l]) => ({ id: 'iv' + t, label: `Start interview: ${l}`, hint: 'Opens setup with this type', group: 'Interviews', icon: Mic, run: () => nav(`/interviews?type=${t}`) })),
    ...problems.map((p) => ({ id: 'p' + p.id, label: p.title, hint: 'Open problem in Coding Arena', group: 'Problems', icon: Code2, run: () => nav(`/coding?problem=${p.id}`) })),
  ], [nav, problems])
  const shown = useMemo(() => { const s = q.trim().toLowerCase(); return (s ? cmds.filter((c) => (c.label + ' ' + c.group).toLowerCase().includes(s)) : cmds.filter((c) => c.group !== 'Problems')).slice(0, 40) }, [q, cmds])
  useEffect(() => setIdx(0), [q])

  const run = (c?: Cmd) => { if (!c) return; onClose(); c.run() }
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setIdx((i) => Math.min(shown.length - 1, i + 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)) }
    else if (e.key === 'Enter') { e.preventDefault(); run(shown[idx]) }
    else if (e.key === 'Escape') { e.preventDefault(); onClose() }
  }
  useEffect(() => { document.getElementById(`cmd-${idx}`)?.scrollIntoView({ block: 'nearest' }) }, [idx])

  let lastGroup = ''
  return (
    <AnimatePresence>
      {open && (
        <motion.div className="fixed inset-0 z-[60] grid place-items-start justify-center bg-black/60 px-4 pt-[12vh] backdrop-blur-sm" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }} onMouseDown={onClose}>
          <motion.div role="dialog" aria-modal="true" aria-label="Command palette" onMouseDown={(e) => e.stopPropagation()} onKeyDown={onKey}
            initial={{ opacity: 0, y: -10, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.18 }}
            className="glass glass-hero w-full max-w-xl overflow-hidden shadow-lift">
            <div className="flex items-center gap-3 border-b border-white/[0.07] px-4 py-3">
              <Search className="h-4 w-4 text-ink-mute" aria-hidden />
              <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Jump to a page, start an interview, open a problem..." aria-label="Search commands"
                role="combobox" aria-expanded="true" aria-controls="cmd-list" aria-activedescendant={`cmd-${idx}`}
                className="min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-ink-mute" />
              <kbd className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-ink-mute">Esc</kbd>
            </div>
            <ul id="cmd-list" role="listbox" className="max-h-[50vh] overflow-y-auto p-2">
              {shown.length === 0 && <li className="px-3 py-8 text-center text-sm text-ink-mute">No matches</li>}
              {shown.map((c, i) => {
                const head = c.group !== lastGroup; lastGroup = c.group
                return (
                  <li key={c.id} role="presentation">
                    {head && <div className="eyebrow px-3 pb-1 pt-2">{c.group}</div>}
                    <button id={`cmd-${i}`} role="option" aria-selected={i === idx} onMouseMove={() => setIdx(i)} onClick={() => run(c)}
                      className={cx('flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm', i === idx ? 'bg-accent/15 text-ink' : 'text-ink-soft')}>
                      <c.icon className={cx('h-4 w-4 shrink-0', i === idx ? 'text-accent-strong' : 'text-ink-mute')} aria-hidden />
                      <span className="min-w-0 flex-1 truncate">{c.label}</span>
                      <span className="hidden text-[11px] text-ink-mute sm:inline">{c.hint}</span>
                      {i === idx ? <CornerDownLeft className="h-3.5 w-3.5 text-ink-mute" aria-hidden /> : <ArrowRight className="h-3.5 w-3.5 opacity-0" aria-hidden />}
                    </button>
                  </li>
                )
              })}
            </ul>
            <div className="flex items-center gap-4 border-t border-white/[0.07] px-4 py-2 text-[11px] text-ink-mute"><span>Up/Down navigate</span><span>Enter select</span><span className="ml-auto">Ctrl K to toggle</span></div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
