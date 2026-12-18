export interface ProblemSummary { id: string; title: string; difficulty: 1 | 2 | 3; difficulty_label: string; tags: string[]; skills: string[]; n_public: number
  progress?: { attempts: number; submits: number; solved: boolean; best: number; last_status: string | null }; solved?: boolean }
export interface ProblemDetail extends ProblemSummary {
  statement: string; constraints: string[]; examples: { args: unknown[]; output: unknown; note: string }[]
  params: { name: string; type: string }[]; returns: string; function: string; function_js: string
  starter: Record<string, string>; follow_up: string; hints_used: number; hidden_test_count: number
  public_tests: { label: string; input: unknown; expected: unknown }[]; last_code: { code: string; language: string } | null
  limits: { per_test_s: number; memory_mb: number }
}
export interface Lang { id: string; name: string; enabled: boolean; reason: string; monaco: string }
export interface TestResult { index: number; label: string; hidden: boolean; status: 'pass' | 'fail' | 'error' | 'timeout' | 'memory' | 'skipped'
  ms: number; stdout?: string; error?: string; actual?: unknown; expected?: unknown; input?: unknown; note?: string }
export interface RunReport { status: string; passed: number; total: number; tests: TestResult[]; language: string; runtime_ms: number; wall_ms: number
  stderr: string; isolation: string[]; limits: { per_test_s: number; total_s: number; memory_mb: number }; kind: 'run' | 'submit'
  outcome?: number; error_tag?: string | null; mastery?: { skill_id: string; name: string; mastery: number; confidence: number; attempts: number }[]
  complexity?: { time: string; space: string }; runner_error?: string; progress?: any; source: string }
export interface Hint { level: number; label: string; source?: string; text?: string; locked?: boolean; message?: string; note?: string; complexity?: { time: string; space: string } }
export interface Recommendation { kind: 'problem'; ref: string; problem: ProblemSummary; skill_ids: string[]; why: string; priority: number; already_solved: boolean }
