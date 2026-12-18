import { useSearchParams } from 'react-router-dom'
import { PageHeader } from '@/ui'
import { useApi } from '@/lib/useApi'
import ProblemList from './ProblemList'
import Workspace from './Workspace'
import type { ProblemSummary, Recommendation } from './types'

/** Coding Arena. `?problem=<id>` opens a problem; `?skill=<skill-id>` filters the bank (used by "Start targeted practice"). */
export default function CodingArena() {
  const [sp, setSp] = useSearchParams()
  const problem = sp.get('problem'), skill = sp.get('skill')
  const list = useApi<ProblemSummary[]>(problem ? null : '/coding/problems')
  const recs = useApi<Recommendation[]>(problem ? null : '/coding/recommend?limit=3')
  if (problem) return <Workspace id={problem} onBack={() => setSp({})} onOpen={(id) => setSp({ problem: id })} />
  return (
    <div>
      <PageHeader title="Coding Arena" eyebrow="Practice" subtitle="Original problems with real test execution in an isolated process. Results are never guessed by an AI model." />
      <ProblemList problems={list.data} loading={list.loading} error={list.error} recs={recs.data} skillFilter={skill}
        onClearSkill={() => setSp({})} onOpen={(id) => setSp({ problem: id })} />
    </div>
  )
}
