import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, AudioLines, Radio } from 'lucide-react'
import { useApi, type AuditRow, type Finding, type Job, type Page, type Summary } from './api'
import { Badge, date, Empty, Feedback, PageTitle, Panel, pretty } from './ui'

function Health({ live, jobs, summary }: { live: boolean; jobs?: Job[]; summary?: Summary }) {
  const active = (jobs ?? []).filter(job => ['QUEUED', 'RUNNING', 'PAUSED', 'PAUSING', 'CANCELLING'].includes(job.status))
  const running = active.filter(job => job.status === 'RUNNING' && job.elapsed_seconds > 0)
  const throughput = running.reduce((sum, job) => sum + job.processed / job.elapsed_seconds, 0)
  return <Panel title="Processing health" action={<Badge value={live ? 'CONNECTED' : 'DISCONNECTED'} />}>
    <dl className="health health-list">
      <div><dt>Local evaluator</dt><dd>{summary ? 'Operational' : 'Unverified'}</dd></div>
      <div><dt>P95 ingestion latency</dt><dd>{summary?.p95_ms == null ? '—' : summary.p95_ms.toFixed(2) + ' ms'}</dd></div>
      <div><dt>Active simulations</dt><dd>{jobs ? active.length : '—'}</dd></div>
      <div><dt>Run-average throughput</dt><dd>{running.length ? throughput.toFixed(1) + ' calls/s' : '—'}</dd></div>
    </dl>
  </Panel>
}

function FindingRows({ rows }: {rows: Finding[]}) {
  if (!rows.length) return <Empty title="No findings in this view" />
  return <div className="table-scroll" tabIndex={0} aria-label="Recent safety findings table"><table>
    <thead><tr><th>Finding</th><th>Severity</th><th>Verification</th><th>Evidence</th><th>Review</th><th>Event time</th></tr></thead>
    <tbody>{rows.map(row => <tr key={row.id}>
      <td><Link className="text-link finding-link" to={'/calls/' + row.call_id + (row.event_ids[0] ? '#' + row.event_ids[0] : '')}>{row.explanation}</Link>
        <small className="subtle mono">{row.policy_id}{row.agent_id ? ' / ' + row.agent_id : ''}</small></td>
      <td><Badge value={row.severity} /></td><td>{pretty(row.verification.toLowerCase())}</td>
      <td>{row.event_ids.length ? row.event_ids.length + ' linked' : 'Unavailable'}</td>
      <td><Badge value={row.review_status ?? 'OPEN'} /></td><td>{date(row.timestamp)}</td>
    </tr>)}</tbody>
  </table></div>
}

export function Monitor({ tenant, live, renderJobs }: {tenant: string; live: boolean; renderJobs: (jobs: Job[]) => ReactNode}) {
  const [severity, setSeverity] = useState('')
  const [agent, setAgent] = useState('')
  const [snapshot, setSnapshot] = useState<{events: AuditRow[]; findings: Finding[]} | null>(null)
  const feed = useApi<{items: AuditRow[]}>('/audit?limit=20', tenant)
  const findings = useApi<Page<Finding>>('/findings?' + new URLSearchParams({limit: '6', order: 'recent', severity, agent}), tenant)
  const jobs = useApi<{items: Job[]}>('/simulations', tenant)
  const summary = useApi<Summary>('/dashboard/summary', tenant)
  const events = snapshot?.events ?? feed.data?.items ?? []
  const rows = snapshot?.findings ?? findings.data?.items ?? []
  const active = (jobs.data?.items ?? []).filter(job => !['COMPLETED', 'FAILED', 'CANCELLED'].includes(job.status))
  return <>
    <PageTitle title="Live Monitoring" description="Follow committed audits and active simulation workloads.">
      <button className="button secondary" onClick={() => setSnapshot(snapshot ? null : {events, findings: rows})}>
        {snapshot ? 'Resume display' : 'Pause display'}</button>
    </PageTitle>
    <div className="monitor-band"><span><Radio size={17} /> <strong>{live ? 'Audit stream' : 'Stream disconnected'}</strong></span>
      <span>{feed.error || jobs.error || summary.error ? 'Degraded · data request failed' : !live ? 'Waiting for connection' : active.some(job => job.status === 'RUNNING') ? 'Workload running' : 'Idle · listening'}</span>
      <span>{events.length} displayed records</span></div>
    <div className="operations-grid monitor-grid">
      <Panel title="Audit event feed" action={<Badge value={snapshot ? 'PAUSED' : live ? 'CONNECTED' : 'DISCONNECTED'} />}>
        <Feedback pending={!snapshot && feed.isPending} error={!snapshot && feed.error}>
          {events.length ? <ol className="live-feed">{events.map(row => <li key={row.id}>
            <span className="event-node"><Radio size={13} /></span>
            <div><strong>{pretty(row.action)}</strong><Link className="text-link mono" to={'/calls/' + row.data.call_id}>{row.data.call_id}</Link></div>
            <time>{date(row.timestamp)}</time>
          </li>)}</ol> : <Empty title="No committed audit events" />}
        </Feedback>
      </Panel>
      <div className="side-stack">
        <Health live={live} jobs={jobs.data?.items} summary={summary.data} />
        <Panel title="Active workloads">{renderJobs(active)}</Panel>
      </div>
    </div>
    <Panel title="Recent findings" action={<Link className="text-link" to="/violations">All findings <ArrowRight size={14} /></Link>}>
      <div className="filters">
        <select aria-label="Live finding severity" value={severity} disabled={!!snapshot} onChange={event => setSeverity(event.target.value)}>
          <option value="">All severities</option>{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(value => <option key={value}>{value}</option>)}
        </select>
        <input aria-label="Live finding agent" placeholder="Agent ID" value={agent} disabled={!!snapshot}
          onChange={event => setAgent(event.target.value)} maxLength={80} />
        <span className="subtle"><AudioLines size={13} /> {snapshot ? 'Display paused; jobs continue running' : 'Latest findings in the selected tenant'}</span>
      </div>
      <Feedback pending={!snapshot && findings.isPending} error={!snapshot && findings.error}><FindingRows rows={rows} /></Feedback>
    </Panel>
  </>
}

