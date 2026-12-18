import { memo, ComponentType } from 'react'
import { Handle, NodeProps, Position } from 'reactflow'
import { Activity, Archive, Cog, Cpu, Database, Globe, KeyRound, Layers, Monitor, Search, Server, Shield, Shuffle, Smartphone, Zap } from 'lucide-react'
import { cx } from '@/ui'

export interface CompData { ctype: string; label: string; config: Record<string, any>; ghost?: boolean }

export const ICONS: Record<string, ComponentType<{ className?: string }>> = {
  client: Monitor, mobile: Smartphone, cdn: Globe, load_balancer: Shuffle, api_gateway: Shield, web_server: Server,
  app_server: Cpu, worker: Cog, auth: KeyRound, sql_db: Database, nosql_db: Database, cache: Zap, object_storage: Archive,
  search: Search, queue: Layers, monitoring: Activity,
}

/** Colour family per group keeps the canvas readable without being decorative. */
export const GROUP_STYLE: Record<string, string> = {
  edge: 'border-accent/60 text-accent-strong', traffic: 'border-warn/60 text-warn', compute: 'border-emerald/60 text-emerald-strong',
  data: 'border-[#B58CFF]/60 text-[#CDB3FF]', async: 'border-[#FF9F6B]/60 text-[#FFB791]', ops: 'border-line-strong text-ink-soft',
}
export const TYPE_GROUP: Record<string, string> = {
  client: 'edge', mobile: 'edge', cdn: 'edge', load_balancer: 'traffic', api_gateway: 'traffic', web_server: 'compute', app_server: 'compute',
  worker: 'compute', auth: 'compute', sql_db: 'data', nosql_db: 'data', cache: 'data', object_storage: 'data', search: 'data', queue: 'async', monitoring: 'ops',
}

export interface FieldDef { key: string; label: string; kind: 'number' | 'bool' | 'text' | 'longtext' | 'select'; options?: string[]; min?: number; max?: number; hint?: string }
const REPL: FieldDef = { key: 'replicas', label: 'Replicas / instances', kind: 'number', min: 1, max: 100, hint: '1 = single instance' }
export const FIELDS: Record<string, FieldDef[]> = {
  client: [], mobile: [],
  cdn: [],
  load_balancer: [REPL],
  api_gateway: [REPL, { key: 'rate_limit', label: 'Rate limiting enabled', kind: 'bool' }],
  web_server: [REPL],
  app_server: [REPL, { key: 'protocol', label: 'Protocol', kind: 'select', options: ['http', 'websocket', 'sse'] }],
  worker: [REPL],
  auth: [REPL],
  sql_db: [REPL, { key: 'shards', label: 'Shards', kind: 'number', min: 1, max: 256 }, { key: 'backup', label: 'Backups configured', kind: 'bool' }, { key: 'entities', label: 'Entities, keys and access patterns', kind: 'longtext', hint: 'e.g. links(code PK, long_url, expires_at)' }],
  nosql_db: [REPL, { key: 'shards', label: 'Shards / partitions', kind: 'number', min: 1, max: 256 }, { key: 'backup', label: 'Backups configured', kind: 'bool' }, { key: 'entities', label: 'Collections, partition key and access patterns', kind: 'longtext' }],
  cache: [REPL],
  object_storage: [],
  search: [REPL],
  queue: [{ key: 'retry', label: 'Retries failed messages', kind: 'bool' }, { key: 'dlq', label: 'Dead-letter queue', kind: 'bool' }],
  monitoring: [],
}

function badges(d: CompData): string[] {
  const c = d.config || {}
  const out: string[] = []
  if (Number(c.replicas) > 1) out.push(`x${c.replicas}`)
  if (Number(c.shards) > 1) out.push(`${c.shards} shards`)
  if (c.protocol && c.protocol !== 'http') out.push(String(c.protocol))
  if (c.retry === true) out.push('retry')
  if (c.dlq === true) out.push('DLQ')
  if (c.rate_limit === true) out.push('rate-limit')
  return out
}

function CompNodeImpl({ data, selected }: NodeProps<CompData>) {
  const Icon = ICONS[data.ctype] || Server
  const style = GROUP_STYLE[TYPE_GROUP[data.ctype] || 'ops']
  const b = badges(data)
  return (
    <div className={cx('min-w-[128px] max-w-[190px] rounded-lg border bg-surface-2 px-3 py-2 shadow-panel', style.split(' ')[0], selected && 'ring-2 ring-accent', data.ghost && 'border-dashed opacity-60')}
      aria-label={`${data.label || data.ctype} (${data.ctype})`}>
      {(['top', 'bottom', 'left', 'right'] as const).map((p) => (
        <Handle key={p} id={p} type="source" position={{ top: Position.Top, bottom: Position.Bottom, left: Position.Left, right: Position.Right }[p]}
          className="!h-2.5 !w-2.5 !border-line-strong !bg-surface-3" />
      ))}
      <div className="flex items-center gap-2">
        <Icon className={cx('h-4 w-4 shrink-0', style.split(' ')[1])} aria-hidden />
        <div className="min-w-0">
          <div className="truncate text-xs font-medium text-ink">{data.label || data.ctype}</div>
          <div className="truncate text-[10px] uppercase tracking-wide text-ink-mute">{data.ctype.replace('_', ' ')}</div>
        </div>
      </div>
      {b.length > 0 && <div className="mt-1.5 flex flex-wrap gap-1">{b.map((x) => <span key={x} className="rounded bg-surface-3 px-1 py-px text-[10px] text-ink-soft">{x}</span>)}</div>}
    </div>
  )
}
export const CompNode = memo(CompNodeImpl)
