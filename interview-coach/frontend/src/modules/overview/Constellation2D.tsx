import { SkillNode, colorFor, GROUP_ORDER } from './constellation'

/** Accessible SVG fallback: one cluster per group on a ring; edges = prerequisites; size = mastery. */
export default function Constellation2D({ nodes, selected, onSelect }: { nodes: SkillNode[]; selected: string | null; onSelect: (id: string) => void }) {
  const W = 720, H = 600, cx = W / 2, cy = H / 2
  const pos: Record<string, [number, number]> = {}
  GROUP_ORDER.forEach((g, gi) => {
    const members = nodes.filter((n) => n.group === g)
    const ga = (gi / GROUP_ORDER.length) * Math.PI * 2 - Math.PI / 2
    const gx = cx + Math.cos(ga) * 250, gy = cy + Math.sin(ga) * 190
    members.forEach((n, i) => {
      const a = (i / members.length) * Math.PI * 2, r = members.length > 1 ? 34 + members.length * 7 : 0
      pos[n.id] = [gx + Math.cos(a) * r, gy + Math.sin(a) * r * 0.8]
    })
  })
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-full w-full p-2" role="group" aria-label="2D skill constellation">
      {nodes.flatMap((n) => n.prerequisites.map((p) => pos[p] && <line key={n.id + p} x1={pos[p][0]} y1={pos[p][1]} x2={pos[n.id][0]} y2={pos[n.id][1]} stroke={selected === n.id || selected === p ? '#8DB8FF' : '#2D3A52'} strokeWidth={selected === n.id || selected === p ? 1.6 : 0.8} />))}
      {nodes.map((n) => {
        const [x, y] = pos[n.id]
        const r = 7 + n.mastery * 14
        return (
          <g key={n.id} tabIndex={0} role="button" aria-label={`${n.name}, mastery ${Math.round(n.mastery * 100)} percent`} className="cursor-pointer" onClick={() => onSelect(n.id)} onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && onSelect(n.id)}>
            <circle cx={x} cy={y} r={r} fill={colorFor(n)} opacity={0.92} stroke={selected === n.id ? '#fff' : 'none'} strokeWidth={2} />
            <text x={x} y={y + r + 13} textAnchor="middle" fontSize="10.5" fill="#B3BDD0">{n.name.length > 18 ? n.name.slice(0, 17) + '.' : n.name}</text>
          </g>
        )
      })}
    </svg>
  )
}
