import { useQuery } from '@tanstack/react-query'
import { z } from 'zod'

export type Decision = 'PASS' | 'VIOLATION' | 'REVIEW_REQUIRED' | 'INCOMPLETE'
export type Finding = {
  id: string; call_id: string; policy_id: string; severity: string; status: Decision
  verification: string; explanation: string; expected: string; observed: string
  timestamp: string; agent_id?: string
  remediation: string; event_ids: string[]; review_status?: string
}
export type Call = {
  call_id: string; tenant_id: string; agent_id: string; decision: Decision; source: string
  started_at: string; duration_seconds: number; event_count: number; policy_version: string
  finding_count?: number; severity?: string; revision: number; issues: string[]
  findings: Finding[]; transitions: { event_id: string; before: object; after: object }[]
}
export type Event = {
  event_id: string; sequence_number: number; event_type: string; actor: string
  event_timestamp: string; provenance?: string; payload: Record<string, unknown>
}
export type Rule = {
  id: string; name: string; description: string; events: string[]; requires: string
  enabled: boolean; severity: string; remediation: string
}
export type Policy = { version: string; auth_seconds: number; escalation_events: number; rules: Rule[] }
export type Page<T> = { items: T[]; total: number }
export type Benchmark = {
  calls_per_second: number; p50_ms: number; p95_ms: number; p99_ms: number
  seconds: number; mode: string; matrix: Record<string, number>
}
export type RecordedBenchmarks = Partial<Record<'core' | 'sqlite' | 'http',
  Pick<Benchmark, 'calls_per_second' | 'p50_ms' | 'p95_ms' | 'p99_ms' | 'seconds'> &
  {calls?: number; persisted?: number; error_rate?: number} >>

export type Job = {
  id: string; status: string; total: number; processed: number; generated: number
  violations: number; reviews: number; failed: number; elapsed_seconds: number
  config: { scenario?: string; profile?: string; seed?: number }; result?: Benchmark; error?: string
}
export type Summary = { counts: Partial<Record<Decision, number>>; total: number; p95_ms: number | null }
export type Scenario = { id: string; expected: string }
export type AuditRow = {
  id: number; action: string; timestamp: string; hash: string; previous: string
  data: { call_id: string; policy_hash?: string }
}
export const auditState = z.object({
  version: z.literal(1), sequence: z.number().int().nonnegative(), system: z.literal('ready'),
  ledger_id: z.number().int().nonnegative(),
  workloads: z.array(z.object({ id: z.string(), kind: z.enum(['simulation', 'benchmark']),
    status: z.string(), processed: z.number().nonnegative(), total: z.number().positive() })).max(24),
})
export type History = { interval?: string; buckets: {bucket: string; counts: Partial<Record<Decision, number>>; total: number}[] }
export type AccuracyScore = {
  n: number; tp: number; tn: number; fp: number; fn: number; f1: number | null
  precision: number | null; recall: number | null; specificity: number | null
  review_rate: number; incomplete_rate: number; decisive_binary_n: number
}
export type HttpReport = { platform?: string; logical_processors?: number; python?: string; runs: {
  concurrency: number; batch: number; persisted: number; calls_per_second: number
  p50_ms: number; p95_ms: number; p99_ms: number; error_rate: number; read_p95_ms: number
}[] }
export type Accuracy = { deterministic: AccuracyScore; semantic: AccuracyScore }
const errorSchema = z.object({ detail: z.string() })

export async function api<T>(path: string, tenant: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { 'X-Tenant-ID': tenant }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch('/api/v1' + path, { headers,
    ...(body === undefined ? {} : { method: 'POST', body: JSON.stringify(body) }) })
  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const result = errorSchema.safeParse(data)
    throw new Error(result.success ? result.data.detail : 'Request failed (' + response.status + ')')
  }
  if (data === null) throw new Error('The server returned an invalid response')
  return data as T
}

export function useApi<T>(path: string, tenant: string, enabled = true) {
  return useQuery({ queryKey: [tenant, path], queryFn: () => api<T>(path, tenant), retry: false,
    refetchInterval: 5000, enabled })
}
