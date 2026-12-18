import { useMemo } from 'react'

export default function Heatmap({ data, weeks = 17 }: { data: { d: string; n: number; minutes: number }[]; weeks?: number }) {
  const cells = useMemo(() => {
    const map = new Map(data.map((x) => [x.d, x]))
    const today = new Date(); today.setHours(0, 0, 0, 0)
    const start = new Date(today); start.setDate(start.getDate() - (weeks * 7 - 1) - ((today.getDay() + 6) % 7 - 6 + 6) % 7 * 0)
    const out: { date: string; n: number; minutes: number; col: number; row: number }[] = []
    const first = new Date(today); first.setDate(first.getDate() - weeks * 7 + 1)
    const offset = (first.getDay() + 6) % 7
    for (let i = 0; i < weeks * 7; i++) {
      const d = new Date(first); d.setDate(first.getDate() + i)
      const k = d.toISOString().slice(0, 10)
      const v = map.get(k)
      out.push({ date: k, n: v?.n ?? 0, minutes: v?.minutes ?? 0, col: Math.floor((i + offset) / 7), row: (i + offset) % 7 })
    }
    return out
  }, [data, weeks])
  const shade = (m: number) => (m === 0 ? '#141B2A' : m < 30 ? '#123F37' : m < 70 ? '#1A7A62' : m < 120 ? '#27B98A' : '#5FE3B8')
  return (
    <div style={{ maxWidth: 640 }}>
      <svg viewBox={`0 0 ${(weeks + 1) * 14} ${7 * 14 + 2}`} className="w-full" role="img" aria-label="Practice calendar heatmap: minutes practised per day over the last 17 weeks">
        {cells.map((c) => <rect key={c.date} x={c.col * 14} y={c.row * 14} width={11} height={11} rx={2} fill={shade(c.minutes)}><title>{`${c.date}: ${c.minutes} min, ${c.n} activities`}</title></rect>)}
      </svg>
      <div className="mt-1 flex items-center gap-1 text-[10px] text-ink-mute">Less {[0, 20, 50, 100, 150].map((m) => <span key={m} className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: shade(m) }} />)} More</div>
    </div>
  )
}
