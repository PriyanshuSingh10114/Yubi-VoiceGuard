import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation, useParams, useNavigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useMutation, useQueryClient } from '@tanstack/react-query'
import { createColumnHelper, flexRender, getCoreRowModel, useReactTable } from '@tanstack/react-table'
import * as Progress from '@radix-ui/react-progress'
import {
  ArrowDownToLine, ArrowLeft, ArrowRight, AudioLines, ChevronDown, ChevronRight,
  ClipboardList, FileSearch, FlaskConical, Gauge, LayoutDashboard, Menu, Moon, Play, Radio, Scale,
  PanelLeftClose, PanelLeftOpen, Search, Settings, Shield, ShieldAlert, Sun, X,
} from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, auditState, useApi, type Accuracy, type HttpReport, type AuditRow, type Call, type Event, type Finding, type Job,
  type Page, type Policy, type RecordedBenchmarks, type Scenario } from './api'
import { Monitor } from './operations'
import { Dashboard } from './overview'
import { Badge, Copy, date, decisions, Empty, Feedback, labels, message, PageTitle, Panel, pretty } from './ui'
import './styles.css'
import './visual-system.css'
import './gate-one.css'

const links = [
  { to: '/', name: 'Overview', icon: LayoutDashboard, group: 'OPERATIONS' },
  { to: '/live', name: 'Live Monitoring', icon: Radio, group: 'OPERATIONS' },
  { to: '/calls', name: 'Call Explorer', icon: FileSearch, group: 'OPERATIONS' },
  { to: '/violations', name: 'Violation Center', icon: ShieldAlert, group: 'OPERATIONS' },
  { to: '/policies', name: 'Policy Registry', icon: Scale, group: 'VERIFICATION' },
  { to: '/lab', name: 'Adversarial Lab', icon: FlaskConical, group: 'VERIFICATION' },
  { to: '/simulations', name: 'Simulation Studio', icon: AudioLines, group: 'VERIFICATION' },
  { to: '/benchmarks', name: 'Benchmark Center', icon: Gauge, group: 'VERIFICATION' },
  { to: '/audit', name: 'Audit Trail', icon: ClipboardList, group: 'SYSTEM' },
  { to: '/settings', name: 'System Settings', icon: Settings, group: 'SYSTEM' },
]
function useAction(tenant: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ path, body }: { path: string; body: unknown }) => api<unknown>(path, tenant, body),
    onSuccess: () => client.invalidateQueries(),
  })
}

function useStream() {
  const client = useQueryClient()
  const [live, setLive] = useState(false)
  useEffect(() => {
    const source = new EventSource('/api/v1/stream')
    let last = -1
    source.onopen = () => { last = -1; setLive(true); void client.invalidateQueries() }
    source.onerror = () => setLive(false)
    source.addEventListener('audit-state', event => {
      try {
        const update = auditState.parse(JSON.parse(event.data))
        if (update.sequence <= last) return
        last = update.sequence
        void client.invalidateQueries()
      } catch { setLive(false) }
    })
    return () => source.close()
  }, [client])
  return live
}

const column = createColumnHelper<Call>()
const columns = [
  column.accessor('call_id', { header: 'Call identifier', cell: cell =>
    <div className="id-cell"><Link className="text-link mono truncate" title={cell.getValue()} to={'/calls/' + encodeURIComponent(cell.getValue())}>{cell.getValue()}</Link>
      <Copy value={cell.getValue()} label="Copy call ID" /></div> }),
  column.accessor('source', { header: 'Source', cell: cell => pretty(cell.getValue()) }),
  column.accessor('agent_id', { header: 'Agent' }),
  column.accessor('started_at', { header: 'Started', cell: cell => date(cell.getValue()) }),
  column.accessor('event_count', { header: 'Events' }),
  column.accessor('finding_count', { header: 'Findings' }),
  column.accessor('decision', { header: 'Decision', cell: cell => <Badge value={cell.getValue()} /> }),
]

function CallTable({ rows }: { rows: Call[] }) {
  const table = useReactTable({ data: rows, columns, getCoreRowModel: getCoreRowModel() })
  if (!rows.length) return <Empty title="No calls match this view">Run a simulation or change your filters.</Empty>
  return <div className="table-scroll" tabIndex={0} aria-label="Call records table"><table>
    <thead>{table.getHeaderGroups().map(group => <tr key={group.id}>{group.headers.map(header =>
      <th key={header.id}>{flexRender(header.column.columnDef.header, header.getContext())}</th>)}</tr>)}</thead>
    <tbody>{table.getRowModel().rows.map(row => <tr key={row.id}>{row.getVisibleCells().map(cell =>
      <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>)}</tr>)}</tbody>
  </table></div>
}

function Pagination({ offset, total, change, size = 25 }: { offset: number; total: number; change: (v: number) => void; size?: number }) {
  return <div className="pagination"><span>{total ? offset + 1 : 0}–{Math.min(offset + size, total)} of {total}</span>
    <button className="button secondary" disabled={!offset} onClick={() => change(Math.max(0, offset - size))}>Previous</button>
    <button className="button secondary" disabled={offset + size >= total} onClick={() => change(offset + size)}>Next</button></div>
}

function Calls({ tenant }: { tenant: string }) {
  const { search: urlQuery } = useLocation()
  const [search, setSearch] = useState(() => new URLSearchParams(urlQuery).get('search') ?? '')
  const [decision, setDecision] = useState('')
  const [agent, setAgent] = useState('')
  const [sort, setSort] = useState('call_id')
  const [offset, setOffset] = useState(0)
  const [importResult, setImportResult] = useState('')
  const action = useAction(tenant)
  const navigate = useNavigate()
  const window = new URLSearchParams(urlQuery).get('window') ?? 'all'
  const query = useApi<Page<Call>>('/calls?' + new URLSearchParams({ search, decision, agent, sort, window, offset: String(offset) }), tenant)
  return <>
    <PageTitle title="Call Explorer" description="Search calls and open their audit evidence.">
      <label className="button secondary"><ArrowDownToLine size={16} /> Import JSON or JSONL
        <input className="visually-hidden" type="file" accept=".json,.jsonl" disabled={action.isPending}
          onChange={async event => {
            const file = event.currentTarget.files?.[0]
            event.currentTarget.value = ''
            if (!file) return
            setImportResult('')
            try {
              if (file.size > 2_000_000) throw new Error('File exceeds 2 MB')
              const text = await file.text()
              let body: unknown
              try { body = JSON.parse(text) } catch {
                body = text.split(/\r?\n/).filter(line => line.trim()).map(line => JSON.parse(line))
              }
              await action.mutateAsync({path: '/calls/import', body})
              setImportResult('Import complete.')
            } catch (error) { setImportResult(message(error)) }
          }} /></label>
    </PageTitle>
    {importResult && <p role="status">{importResult}</p>}
    <Panel title="Call records" action={<span className="subtle">{query.data?.total ?? '—'} matching calls</span>}>
      <div className="filters"><label className="search"><Search size={17} /><input aria-label="Search call IDs" placeholder="Search call IDs"
        value={search} onChange={event => {setSearch(event.target.value); setOffset(0)}} /></label>
        <select aria-label="Filter decision" value={decision} onChange={event => {setDecision(event.target.value); setOffset(0)}}>
          <option value="">All decisions</option>{decisions.map(key => <option key={key} value={key}>{labels[key]}</option>)}
        </select><input aria-label="Filter by agent" placeholder="Agent ID" value={agent} maxLength={80}
          onChange={event => {setAgent(event.target.value); setOffset(0)}} />
        <select aria-label="Sort calls" value={sort} onChange={event => {setSort(event.target.value); setOffset(0)}}>
          <option value="call_id">Call ID</option><option value="recent">Newest first</option><option value="oldest">Oldest first</option>
        </select>
        {(search || decision || agent || window !== 'all') && <button className="button quiet" onClick={() => {
          setSearch(''); setDecision(''); setAgent(''); setOffset(0); navigate('/calls')
        }}>Clear filters</button>}</div>
      {window !== 'all' && <div className="filter-indicator"><Badge value={{'1h': 'Last hour', '24h': 'Last 24 hours', '7d': 'Last seven days'}[window] ?? window} /></div>}
      <Feedback pending={query.isPending} error={query.error}>
        <CallTable rows={query.data?.items ?? []} /><Pagination offset={offset} total={query.data?.total ?? 0} change={setOffset} />
      </Feedback>
    </Panel>
  </>
}

function FindingCard({ finding, tenant }: { finding: Finding; tenant: string }) {
  const mutation = useAction(tenant)
  const [confirm, setConfirm] = useState(false)
  const review = (status: string) => mutation.mutate({path: '/findings/' + finding.id + '/review', body: {status}})
  return <article className="finding"><div className="row"><strong>{finding.policy_id}</strong><Badge value={finding.severity} />
    <Badge value={finding.status} /><Link className="text-link" to={'/calls/' + finding.call_id}>{finding.call_id}</Link></div>
    <p>{finding.explanation}</p><span className="subtle">{pretty(finding.verification.toLowerCase())} verification</span><dl><dt>Expected</dt><dd>{finding.expected}</dd><dt>Observed</dt><dd>{finding.observed}</dd>
      <dt>Remediation</dt><dd>{finding.remediation}</dd></dl>
    <div className="row">{finding.event_ids.map(id => <Link className="mono text-link" key={id}
      to={'/calls/' + finding.call_id + '#' + id}>{id}</Link>)}</div>
    {finding.review_status && <div className="row review"><Badge value={finding.review_status} />
      {['ACKNOWLEDGED', 'ESCALATED', 'DISMISSED'].map(status => <button key={status} className="button secondary"
        disabled={mutation.isPending || finding.review_status === status}
        onClick={() => status === 'DISMISSED' ? setConfirm(true) : review(status)}>
        {pretty(status.toLowerCase())}</button>)}</div>}
    {confirm && <div className="notice confirmation" role="group" aria-label="Dismiss finding confirmation">
      <span>Dismiss this finding from review?</span><button className="button secondary" onClick={() => setConfirm(false)}>Keep finding</button>
      <button className="button secondary" onClick={() => {setConfirm(false); review('DISMISSED')}}>Confirm dismissal</button>
    </div>}
    {mutation.isSuccess && <p role="status" className="subtle">Review status updated.</p>}
    {mutation.error && <p role="alert" className="error">{message(mutation.error)}</p>}</article>
}

function CallDetail({ tenant }: { tenant: string }) {
  const { id } = useParams()
  const [offset, setOffset] = useState(0)
  const result = useApi<Call>('/calls/' + id, tenant)
  const exportAudit = useMutation({ mutationFn: () => api<Call>('/calls/' + id + '/export', tenant),
    onSuccess: audit => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(audit, null, 2)], {type: 'application/json'}))
      const link = document.createElement('a')
      link.href = url; link.download = audit.call_id + '.json'; link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } })
  const location = useLocation()
  const navigate = useNavigate()
  const anchor = location.hash.slice(1)
  const [inspectedEvent, setInspectedEvent] = useState<{id: string; anchor: string} | null>(null)
  const evidence = useApi<Page<Event> & {offset: number}>('/calls/' + id + '/events?limit=50&offset=' + offset +
    (anchor ? '&anchor=' + encodeURIComponent(anchor) : ''), tenant)
  useEffect(() => {
    if (anchor && evidence.data?.items.some(event => event.event_id === anchor)) {
      const target = document.getElementById(anchor) as HTMLDetailsElement | null
      if (target) { target.open = true; target.scrollIntoView({block: 'center'}) }
    }
  }, [anchor, evidence.data, result.data?.call_id])
  const row = result.data
  const focused = inspectedEvent?.anchor === anchor ? inspectedEvent.id : anchor
  const selected = focused
    ? row?.findings.find(finding => finding.event_ids.includes(focused))
    : row?.findings[0]
  const transitions = row?.transitions ?? []
  const transition = focused ? transitions.find(item => item.event_id === focused) : transitions.at(-1)
  const orderedEvents = evidence.data?.items ?? []
  const position = orderedEvents.findIndex(event => event.event_id === focused)
  const inspect = (event: Event) => navigate('#' + event.event_id, {preventScrollReset: true})
  const passages = orderedEvents.filter(event => typeof event.payload.text === 'string')
  const transitionByEvent = new Map(transitions.map(item => [item.event_id, item]))
  const previous = position >= 0 ? orderedEvents.slice(0, position).reverse()
    .map(event => transitionByEvent.get(event.event_id)).find(Boolean) : undefined
  const next = position >= 0 ? orderedEvents.slice(position + 1)
    .map(event => transitionByEvent.get(event.event_id)).find(Boolean) : undefined
  const unchanged = previous?.after ?? next?.before ?? (evidence.data?.offset === 0 ? transitions[0]?.before : undefined)
  const state = transition ?? (focused && unchanged ? {before: unchanged, after: unchanged} : undefined)
  return <><Link to="/calls" className="text-link trace-back"><ArrowLeft size={16} /> Call Explorer</Link>
    <PageTitle title={row?.source === 'flagship-investigation' ? 'Revoked consent during a billing call' : id ?? 'Call details'} description={row ? row.tenant_id + ' · ' + row.agent_id + ' · Policy ' + row.policy_version + ' · Revision ' + row.revision : 'Audit evidence'}>
      {id && <Copy value={id} label="Copy call ID" />}
      {row && <button className="button secondary" disabled={exportAudit.isPending}
        onClick={() => exportAudit.mutate()}><ArrowDownToLine size={15} /> Export audit JSON</button>}
    </PageTitle>
    <Feedback pending={result.isPending} error={result.error}>{row && <>
      {exportAudit.error && <p role="alert" className="error">{message(exportAudit.error)}</p>}
      <div className="investigation-meta"><Badge value={row.decision} /><span>{date(row.started_at)}</span>
        <span>{row.duration_seconds.toFixed(1)} seconds</span><span>{row.event_count} events</span>
        <span>{pretty(row.source)} source</span></div>
      {row.issues.length > 0 && <div className="evidence-issues">{row.issues.map(issue => <p key={issue}>{issue}</p>)}</div>}
      <div className="investigation-grid">
      <Panel title="Evidence timeline" action={<span className="subtle mono">SEQ / ACTOR / EVENT TIME</span>}><Feedback pending={evidence.isPending} error={evidence.error}>
        <div className="trace-replay" role="group" aria-label="Replay recorded events">
          <button className="button secondary" disabled={position <= 0} onClick={() => inspect(orderedEvents[position - 1])}><ArrowLeft size={14} /> Previous event</button>
          <span aria-live="polite">{position >= 0 ? 'Sequence ' + orderedEvents[position].sequence_number : 'Select a recorded event'}</span>
          <button className="button secondary" disabled={position + 1 >= orderedEvents.length} onClick={() => inspect(orderedEvents[position + 1])}>{position < 0 ? 'Start replay' : 'Next event'} <ArrowRight size={14} /></button>
        </div>
        {passages.length > 0 && <details className="trace-transcript" open={row.source === 'flagship-investigation'}>
          <summary>Conversation transcript</summary>
          <p className="subtle">Transcript and structured events.</p>
          <ol>{passages.map(event => <li key={event.event_id}><button className="text-link" onClick={() => inspect(event)}>{pretty(event.actor)} · {event.sequence_number}</button>
            <span>{String(event.payload.text)}</span></li>)}</ol>
        </details>}
        <div className="timeline">{evidence.data?.items.map(event => <details key={event.event_id} id={event.event_id}
          className={(selected?.event_ids.includes(event.event_id) ? 'evidence-linked ' : '') + 'actor-' + event.actor}>
          <summary onClick={() => setInspectedEvent({id: event.event_id, anchor})}><span className="sequence">{event.sequence_number}</span>
            <strong>{pretty(event.event_type.toLowerCase())}</strong><span className="event-actor">{pretty(event.actor)}</span>
            <time dateTime={event.event_timestamp}>{new Date(event.event_timestamp).toLocaleString(undefined, {dateStyle: 'medium', timeStyle: 'medium'})}</time>
            {selected?.event_ids.includes(event.event_id) && <span className="trace-evidence-tag">{selected.event_ids.at(-1) === event.event_id ? 'Trigger event' : 'Supporting event'}</span>}</summary>
          <div className="panel-content"><Badge value={event.provenance ?? 'untrusted_import'} />
          {typeof event.payload.text === 'string' && <span className="subtle"> Speech content cannot establish authentication or consent.</span>}
          {typeof event.payload.text === 'string' ? <p className="event-transcript">{event.payload.text}</p>
            : <pre>{JSON.stringify(event.payload, null, 2)}</pre>}</div>
          {row.transitions.filter(item => item.event_id === event.event_id).map(item =>
            <pre key={item.event_id}>{JSON.stringify({ before: item.before, after: item.after }, null, 2)}</pre>)}
        </details>)}</div>
        <Pagination offset={evidence.data?.offset ?? offset} change={value => {
          setOffset(value)
          if (anchor) navigate(location.pathname, {replace: true, preventScrollReset: true})
        }} total={evidence.data?.total ?? 0} size={50} />
      </Feedback></Panel>
      <div className="side-stack">
        <Panel title="State inspector" action={<span className="subtle">{focused ? 'Selected event' : 'Last transition'}</span>}>
          {focused && <div className="transition-event"><span>{selected?.event_ids.at(-1) === focused ? 'Trigger event' : selected?.event_ids.includes(focused) ? 'Supporting event' : 'Inspected event'}</span><code>{focused}</code></div>}
          {state ? <>{focused && !transition && <p className="state-note subtle">Unchanged at this event</p>}
            <div className="state-comparison"><StateView label="Before" value={state.before} />
            <StateView label="After" value={state.after} /></div></> :
            <Empty title="No state snapshot available for this event" />}
        </Panel>
        <Panel title="Audit findings" action={<span className="subtle">{row.findings.length} recorded</span>}>
          {row.findings.length ? [...row.findings].sort((left, right) => Number(right.id === selected?.id) - Number(left.id === selected?.id)).map(finding =>
            <div className={selected?.id === finding.id ? 'finding-selected' : ''} key={finding.id}>
              <FindingCard finding={finding} tenant={tenant} />
            </div>) : <Empty title="No findings for this call" />}
        </Panel>

      </div></div></>}</Feedback></>
}

function StateView({ label, value }: { label: string; value: object }) {
  const state = value as {lifecycle?: string; consent?: boolean; auth_until?: string;
    offers?: string[]; obligations?: string[]; pending_tools?: string[]}
  return <dl className="state-view"><dt>{label}</dt>
    <div><dt>Lifecycle</dt><dd>{state.lifecycle ?? 'Unknown'}</dd></div>
    <div><dt>Authentication</dt><dd>{state.auth_until ? 'Valid until ' + date(state.auth_until) : 'Inactive'}</dd></div>
    <div><dt>Consent</dt><dd>{state.consent ? 'Granted' : 'Inactive'}</dd></div>
    <div><dt>Approved offers</dt><dd>{state.offers?.join(', ') || 'None'}</dd></div>
    <div><dt>Escalation obligations</dt><dd>{state.obligations?.join(', ') || 'None'}</dd></div>
    <div><dt>Pending tools</dt><dd>{state.pending_tools?.join(', ') || 'None'}</dd></div>
  </dl>
}

function Violations({ tenant }: { tenant: string }) {
  const [severity, setSeverity] = useState('')
  const [verification, setVerification] = useState('')
  const [search, setSearch] = useState('')
  const [offset, setOffset] = useState(0)
  const [policyId, setPolicyId] = useState('')
  const [reviewStatus, setReviewStatus] = useState('')
  const [selection, setSelection] = useState('')
  const findings = useApi<Page<Finding>>('/findings?' + new URLSearchParams({
    severity, verification, search, policy_id: policyId, review_status: reviewStatus,
    order: 'recent', offset: String(offset),
  }), tenant)
  const rows = findings.data?.items ?? []
  const selected = rows.find(row => row.id === selection) ?? rows[0]
  return <><PageTitle title="Violation Center" description="Investigate confirmed findings and triage heuristic alerts." />
    <div className="incident-workspace"><Panel title="Findings">
      <div className="filters"><label className="search"><Search size={17} /><input aria-label="Search findings" placeholder="Search findings"
        value={search} onChange={event => {setSearch(event.target.value); setOffset(0)}} /></label>
        <select aria-label="Filter severity" value={severity} onChange={event => {setSeverity(event.target.value); setOffset(0)}}>
          <option value="">All severities</option>{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(item => <option key={item}>{item}</option>)}</select>
        <select aria-label="Filter verification" value={verification} onChange={event => {setVerification(event.target.value); setOffset(0)}}>
          <option value="">All verification types</option><option>DETERMINISTIC</option><option>HEURISTIC</option></select>
        <input aria-label="Filter by policy" placeholder="Policy ID" maxLength={80} value={policyId}
          onChange={event => {setPolicyId(event.target.value); setOffset(0)}} />
        <select aria-label="Filter review status" value={reviewStatus} onChange={event => {setReviewStatus(event.target.value); setOffset(0)}}>
          <option value="">All review states</option>{['OPEN', 'ACKNOWLEDGED', 'ESCALATED', 'DISMISSED'].map(value =>
            <option value={value} key={value}>{pretty(value.toLowerCase())}</option>)}
        </select>
      </div>
      <div className="filter-indicator"><strong>{findings.data?.total ?? '—'} matching</strong>
        <span>On this page</span>{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(level =>
          <span key={level}><Badge value={level} /> {rows.filter(row => row.severity === level).length}</span>)}</div>
      <Feedback pending={findings.isPending} error={findings.error}>
        {rows.length ? <div className="table-scroll" tabIndex={0} aria-label="Finding records"><table>
          <thead><tr><th>Finding</th><th>Severity</th><th>Mechanism</th><th>Review status</th><th>Time</th></tr></thead>
          <tbody>{rows.map(row => <tr key={row.id} className={row.id === selected?.id ? 'selected-row' : ''}>
            <td><button className="table-action" aria-pressed={row.id === selected?.id} onClick={() => setSelection(row.id)}>
              <span className="mono">{row.policy_id}</span><span>{row.explanation}</span></button>
              <small className="mono subtle">{row.call_id}</small></td>
            <td><Badge value={row.severity} /></td><td>{pretty(row.verification.toLowerCase())}</td>
            <td><Badge value={row.review_status ?? 'OPEN'} /></td><td>{date(row.timestamp)}</td>
          </tr>)}</tbody>
        </table></div> : <Empty title="No findings match this view" />}
        <Pagination offset={offset} change={setOffset} total={findings.data?.total ?? 0} />
      </Feedback></Panel>
    {selected && <Panel title="Finding details" action={<span className="mono subtle">{selected.policy_id}</span>}>
      <FindingCard key={selected.id} finding={selected} tenant={tenant} />
    </Panel>}</div></>
}

function Policies({ tenant }: { tenant: string }) {
  const policy = useApi<Policy>('/policies', tenant)
  const [yaml, setYaml] = useState('')
  const validate = useMutation({ mutationFn: async () => {
    const response = await fetch('/api/v1/policies/validate', {
      method: 'POST', headers: {'Content-Type': 'text/yaml'}, body: yaml,
    })
    const result = await response.json()
    if (!response.ok) throw new Error(result.detail ?? 'Policy validation failed')
    return result as {version: string; hash: string}
  } })
  return <><PageTitle title="Policy Registry" description="Inspect the active verification snapshot and its deterministic rules." />
    <div className="policy-grid">
    <Panel title="Validate a policy">
      <form className="panel-content" onSubmit={event => { event.preventDefault(); validate.mutate() }}>
        <label htmlFor="policy-yaml">Policy YAML</label>
        <textarea id="policy-yaml" rows={4} maxLength={32000} value={yaml}
          onChange={event => {setYaml(event.target.value); validate.reset()}} />
        <div><button type="submit" className="button secondary" disabled={!yaml.trim() || validate.isPending}>Validate policy</button></div>
        {validate.data && <p role="status">Valid policy {validate.data.version} <span className="mono">{validate.data.hash}</span></p>}
        {validate.error && <p role="alert" className="error">{message(validate.error)}</p>}
      </form>
      <p className="panel-content subtle">Validation checks the schema. Audits retain their original policy snapshot until an explicit re-audit.</p>
    </Panel>
    <Panel title="Active rules" action={policy.data && <Badge value={'Version ' + policy.data.version} />}>
      <Feedback pending={policy.isPending} error={policy.error}>{policy.data?.rules.map(rule =>
        <details className="policy" key={rule.id}><summary><span className="mono">{rule.id}</span>
          <strong>{rule.name}</strong><Badge value={rule.severity} /><span>{rule.enabled ? 'Enabled' : 'Disabled'}</span></summary>
          <div className="panel-content"><p>{rule.description}</p><p>{rule.events.join(' · ')}</p>
            <p>Requires {rule.requires}. {rule.remediation}</p>
            <div className="code-header"><span>Rule definition · JSON</span><Copy value={JSON.stringify(rule, null, 2)} label="Copy rule definition" /></div>
            <pre>{JSON.stringify(rule, null, 2)}</pre></div></details>)}</Feedback>
    </Panel></div></>
}

function JobList({ items, tenant }: { items: Job[]; tenant: string }) {
  const action = useAction(tenant)
  if (!items.length) return <Empty title="No workloads yet" />
  const finished = new Set(['COMPLETED', 'CANCELLED', 'FAILED'])
  const ordered = [...items].sort((left, right) => Number(finished.has(left.status)) - Number(finished.has(right.status)))
  return <>{ordered.map(job => <article className="job" key={job.id}>
    <div className="row"><strong>{pretty(job.config.scenario ?? job.config.profile ?? 'mixed')}</strong><Badge value={job.status} />
      <span className="subtle mono">{job.id.slice(0, 12)}</span><span className="job-count">{job.processed} / {job.total} calls</span></div>
    <Progress.Root className="progress" value={100 * job.processed / job.total} aria-label="Workload progress">
      <Progress.Indicator style={{ width: 100 * job.processed / job.total + '%' }} /></Progress.Root>
    <div className="row">{job.config.scenario && <span>{job.violations} violations · {job.reviews} reviews · {job.failed} failed</span>}
      <span>{job.elapsed_seconds.toFixed(2)} s elapsed</span>
      {job.config.scenario && <span>{Math.max(0, job.total - job.processed)} remaining</span>}
      {job.config.scenario && job.elapsed_seconds > 0 && <span>{(job.processed / job.elapsed_seconds).toFixed(1)} calls/s average</span>}
      {job.processed > 0 && (job.config.scenario || job.result?.mode === 'persistence') &&
        <Link className="text-link" to={'/calls?search=' + job.id.slice(0, 12)}>Explore calls <ArrowRight size={14} /></Link>}</div>
    {job.error && <p role="alert" className="error">{job.error}</p>}
    {job.result && <div className="benchmark-result"><div><strong>{job.result.calls_per_second.toFixed(1)}</strong><span>Calls / second</span></div>
      <div><strong>{job.result.p50_ms.toFixed(2)} ms</strong><span>P50</span></div>
      <div><strong>{job.result.p95_ms.toFixed(2)} ms</strong><span>P95</span></div>
      <div><strong>{job.result.p99_ms.toFixed(2)} ms</strong><span>P99</span></div></div>}
    {job.result && <p className="subtle">{job.result.mode === 'persistence' ? 'Storage-backed' : 'Core'} workload · {job.result.seconds.toFixed(2)} s elapsed</p>}
    {job.result && <details><summary>Expected versus observed decisions</summary><pre>{JSON.stringify(job.result.matrix, null, 2)}</pre></details>}
    {job.config.scenario && <div className="row job-controls">
      {[
        ['pause', 'Pause', ['RUNNING']], ['resume', 'Resume', ['PAUSED']],
        ['cancel', 'Cancel', ['QUEUED', 'RUNNING', 'PAUSING', 'PAUSED']],
        ['restart', 'Restart', ['COMPLETED', 'CANCELLED', 'FAILED']],
      ].filter(([, , allowed]) => allowed.includes(job.status)).map(([key, label]) =>
        <button className="button secondary" key={String(key)} disabled={action.isPending}
          onClick={() => action.mutate({path: '/simulations/' + job.id + '/' + key, body: {}})}>{label}</button>)}
    </div>}
  </article>)}{action.error && <p role="alert" className="error">{message(action.error)}</p>}</>
}

function Workloads({ tenant, mode }: { tenant: string; mode: 'simulation' | 'lab' | 'benchmark' }) {
  const bench = mode === 'benchmark'
  const lab = mode === 'lab'
  const [preset, setPreset] = useState('standard')
  const [category, setCategory] = useState('')
  const [scenario, setScenario] = useState(lab ? 'early_disclosure' : 'mixed')
  const endpoint = bench ? '/benchmarks' : '/simulations'
  const jobs = useApi<{items: Job[]}>(endpoint, tenant)
  const scenarios = useApi<{items: Scenario[]}>('/simulation/scenarios', tenant)
  const action = useAction(tenant)
  const options = scenarios.data?.items.filter(item => (!bench || item.expected !== 'CONFLICT') &&
    (!lab || !category || item.expected === category)) ?? []
  const selectedScenario = (!lab && scenario === 'mixed') || options.some(item => item.id === scenario)
    ? scenario : options[0]?.id ?? ''
  const preview = useMutation({mutationFn: (body: object) =>
    api<{events: number; sample_calls: number; exact: boolean}>('/simulations/preview', tenant, body)})
  const lastRun = action.data as Job | undefined
  const labRun = jobs.data?.items.find(job => job.id === lastRun?.id) ?? jobs.data?.items.find(job => job.config.scenario !== 'mixed')
  const title = bench ? 'Benchmark Center' : lab ? 'Adversarial Lab' : 'Simulation Studio'
  return <><PageTitle title={title} description={bench ? 'Measure verification and persistence with reproducible workloads.'
    : lab ? 'Run controlled, synthetic safety scenarios and inspect the resulting evidence.'
    : 'Generate synthetic financial calls and watch their audits progress.'} />
    <div className={'workbench workbench-' + mode}>
    <Panel title={bench ? 'Benchmark configuration' : 'Workload configuration'}>
      {!bench && !lab && <div className="filters"><label htmlFor="workload-preset">Preset</label>
        <select id="workload-preset" value={preset} onChange={event => {setPreset(event.target.value); preview.reset()}}>
          <option value="standard">Standard evaluation</option><option value="quick">Quick smoke</option><option value="load">Large workload</option>
        </select></div>}
      {lab && <div className="filters"><label htmlFor="scenario-category">Expected outcome</label>
        <select id="scenario-category" value={category} onChange={event => setCategory(event.target.value)}>
          <option value="">All scenarios</option>{['VIOLATION', 'PASS', 'REVIEW_REQUIRED', 'INCOMPLETE', 'CONFLICT'].map(value =>
            <option key={value} value={value}>{labels[value as keyof typeof labels] ?? pretty(value.toLowerCase())}</option>)}
        </select></div>}
      <form key={preset + category} className="workload-form" onChange={() => preview.reset()} onSubmit={event => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        const calls = Number(data.get('calls'))
        const scenario = String(data.get('scenario'))
        const body = bench ? {calls, profile: scenario, concurrency: Number(data.get('concurrency')),
          persistence: data.has('persistence')} : {calls, scenario, seed: Number(data.get('seed')),
          delay_ms: Number(data.get('delay')), streaming: data.has('streaming'), tenants: Number(data.get('tenants')), agents: Number(data.get('agents')),
          violation_rate: Number(data.get('violations')), duplicate_rate: Number(data.get('duplicates')),
          shuffle_rate: Number(data.get('shuffle')), missing_rate: Number(data.get('missing')),
          ...(data.get('fixture_start') ? {start_at: String(data.get('fixture_start')) + 'Z',
            spacing_seconds: Number(data.get('fixture_spacing'))} : {})}
        const submitter = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null
        if (submitter?.value === 'preview') preview.mutate(body)
        else action.mutate({path: endpoint, body})
      }}>
        <p className="form-section-title">{bench ? 'Benchmark workload' : lab ? 'Scenario selection' : 'Workload shape'}</p>
        <label>{lab ? 'Variants' : 'Calls'}<input name="calls" type="number" min="1" max={bench ? 10000 : 100000}
          defaultValue={lab ? 5 : bench ? 100 : preset === 'quick' ? 8 : preset === 'load' ? 1000 : 30} required /></label>
        <label>Scenario<select name="scenario" value={selectedScenario} onChange={event => setScenario(event.target.value)}>
          {!lab && <option value="mixed">Mixed workload</option>}
          {options.map(item =>
            <option key={item.id} value={item.id}>{pretty(item.id)} · {item.expected}</option>)}
        </select></label>
        {bench ? <><label>Concurrency<input name="concurrency" type="number" min="1" max="4" defaultValue="1" required /></label>
          <label className="checkbox"><input type="checkbox" name="persistence" /> Include persistence</label></>
          : <><label>Seed<input name="seed" type="number" min="0" max="4294967295" defaultValue="42" required /></label>
            <label>Arrival delay (ms)<input name="delay" type="number" min="0" max="1000" defaultValue={lab || preset !== 'standard' ? 0 : 80} required /></label>
            <label>Tenants<input name="tenants" type="number" min="1" max="20" defaultValue="1" required /></label>
            <label className="checkbox"><input type="checkbox" name="streaming" /> Replay arrivals individually</label>
            <label>Agents<input name="agents" type="number" min="1" max="100" defaultValue="4" required /></label>
            <p className="form-section-title">Event perturbations</p>
            {[
              ['violations', 'Violation rate', 0.35], ['duplicates', 'Duplicate rate', 0],
              ['shuffle', 'Out-of-order rate', 0], ['missing', 'Missing event rate', 0],
            ].map(([name, label, value]) => <label key={name}>{label}<input name={String(name)} type="number"
              min="0" max="1" step="0.01" defaultValue={value} required /></label>)}</>}
        {!bench && !lab && <details className="history-generator"><summary>Synthetic historical dataset</summary>
          <div className="history-generator-fields"><label>Start date and time (UTC)<input type="datetime-local" name="fixture_start"
            min="2000-01-01T00:00" max="2100-12-31T23:59" /></label>
          <label>Call spacing (seconds)<input name="fixture_spacing" type="number" min="1" max="86400" defaultValue="3600" required /></label></div>
          <p className="subtle">Set a start time to spread generated calls across real event-time buckets.</p>
        </details>}
        {preview.data && <p className="volume-preview" role="status"><strong>{preview.data.events.toLocaleString()}</strong> synthetic arrivals
          <span>{preview.data.exact ? 'Exact for this configuration' : 'Estimated from ' + preview.data.sample_calls + ' sampled calls'}</span></p>}
        {preview.error && <p role="alert" className="error">{message(preview.error)}</p>}
        <div className="form-actions row"><button type="submit" className="button primary" disabled={action.isPending || scenarios.isPending || !selectedScenario}>
          <Play size={15} /> {bench ? 'Run benchmark' : lab ? 'Run scenario' : 'Start simulation'}</button>
          {!bench && !lab && <button type="submit" value="preview" className="button secondary" disabled={preview.isPending || !selectedScenario}>
            {preview.isPending ? 'Sampling events' : 'Preview event volume'}</button>}</div>
        {(action.error || scenarios.error) && <p role="alert" className="error">{message(action.error ?? scenarios.error)}</p>}
      </form>
    </Panel>
    <div className="side-stack">
      {lab && labRun && <LabOutcome tenant={tenant} job={labRun}
        expected={scenarios.data?.items.find(item => item.id === labRun.config.scenario)?.expected} />}
      <Panel title={bench ? 'Benchmark runs' : 'Simulation runs'}>
        <Feedback pending={jobs.isPending} error={jobs.error}><JobList items={jobs.data?.items ?? []} tenant={tenant} /></Feedback>
      </Panel>
    </div></div>
    {bench && <RecordedBenchmarksPanel tenant={tenant} />}
    {bench && <HttpPanel tenant={tenant} />}
    {bench && <AccuracyPanel tenant={tenant} />}</>
}

function LabOutcome({ tenant, job, expected }: {tenant: string; job: Job; expected?: string}) {
  const calls = useApi<Page<Call>>('/calls?limit=5&search=' + job.id.slice(0, 12), tenant)
  const first = calls.data?.items[0]
  const audit = useApi<Call>('/calls/' + (first?.call_id ?? ''), tenant, Boolean(first))
  return <Panel title="Scenario outcome" action={<span className="mono subtle">{job.id.slice(0, 12)}</span>}>
    <div className="panel-content">
      <p>{pretty(job.config.scenario ?? 'mixed')} · {job.processed}/{job.total} processed · {job.elapsed_seconds.toFixed(2)} s</p>
      <div className="lab-comparison"><div><span>Expected fixture outcome</span>{expected ? <Badge value={expected} /> : <span>Unavailable</span>}</div>
        <div><span>First recorded outcome</span>{first ? <Badge value={first.decision} /> : <span>Pending evidence</span>}</div></div>
      {first && audit.data?.findings?.length ? <div className="lab-evidence"><span>Triggered checks</span>{audit.data.findings.map(finding =>
        <Link className="text-link mono" key={finding.id} to={'/calls/' + first.call_id + (finding.event_ids[0] ? '#' + finding.event_ids[0] : '')}>{finding.policy_id}</Link>)}</div> : null}
    </div>
    <Feedback pending={calls.isPending} error={calls.error}>
      {calls.data?.items.length ? <div className="table-scroll" tabIndex={0} aria-label="Scenario outcomes"><table>
        <thead><tr><th>Observed call</th><th>Decision</th><th>Fixture check</th><th>Findings</th></tr></thead>
        <tbody>{calls.data.items.map(call => <tr key={call.call_id}><td><Link className="mono text-link"
          to={'/calls/' + call.call_id}>{call.call_id}</Link></td><td><Badge value={call.decision} /></td>
          <td>{expected ? <Badge value={call.decision === expected ? 'MATCHED' : 'DIFFERS'} /> : '—'}</td>
          <td>{call.finding_count}</td></tr>)}</tbody>
      </table></div> : <Empty title="No persisted calls in this tenant" />}
    </Feedback>
  </Panel>
}

function RecordedBenchmarksPanel({ tenant }: {tenant: string}) {
  const report = useApi<RecordedBenchmarks>('/benchmarks/recorded', tenant)
  const rows = [['core', 'Core replay'], ['sqlite', 'SQLite persistence'], ['http', 'Local HTTP intake']] as const
  return <Panel title="Verified acceptance benchmarks">
    <Feedback pending={report.isPending} error={report.error}>
      <div className="table-scroll"><table><thead><tr><th>Measurement</th><th>Calls</th><th>Calls/s</th><th>P50 ms</th><th>P95 ms</th><th>P99 ms</th></tr></thead>
        <tbody>{rows.map(([key, label]) => {
          const run = report.data?.[key]
          return run && <tr key={key}><th>{label}</th><td>{(run.calls ?? run.persisted ?? 0).toLocaleString()}</td>
            <td>{run.calls_per_second.toFixed(2)}</td><td>{run.p50_ms.toFixed(2)}</td><td>{run.p95_ms.toFixed(2)}</td><td>{run.p99_ms.toFixed(2)}</td></tr>
        })}</tbody></table></div>
      {!Object.keys(report.data ?? {}).length && <Empty title="No bundled acceptance measurements" />}
      <p className="panel-content subtle">Synthetic workload. Replay, storage, and HTTP latency use different measurement boundaries.</p>
    </Feedback>
  </Panel>
}

function HttpPanel({ tenant }: { tenant: string }) {
  const report = useApi<HttpReport>('/benchmarks/http/evaluation', tenant)
  return <Panel title="Recorded local HTTP ingestion">
    <Feedback pending={report.isPending} error={report.error}>
      {report.data?.runs.length ? <>
        <p className="panel-content subtle">{report.data.platform} / Python {report.data.python} / {report.data.logical_processors} logical CPUs</p>
        <div className="history-chart">
          <ul className="chart-legend"><li>Request latency · ms</li><li><i style={{background: 'var(--chart-total)'}} /> P50</li>
            <li><i style={{background: 'var(--green)'}} /> P95</li><li><i style={{background: 'var(--amber)'}} /> P99</li>
            <li>Concurrency × calls per request</li></ul>
          <ResponsiveContainer width="100%" height={188}>
            <BarChart data={report.data.runs.map(run => ({...run, label: run.concurrency + ' × ' + run.batch}))}>
              <CartesianGrid vertical={false} stroke="var(--line)" /><XAxis dataKey="label" tick={{fontSize: 11, fill: 'var(--muted)'}} />
              <YAxis width={52} tick={{fontSize: 11, fill: 'var(--muted)'}} /><Tooltip />
              <Bar dataKey="p50_ms" name="P50 ms" fill="var(--chart-total)" isAnimationActive={false} />
              <Bar dataKey="p95_ms" name="P95 ms" fill="var(--green)" isAnimationActive={false} />
              <Bar dataKey="p99_ms" name="P99 ms" fill="var(--amber)" isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="table-scroll" tabIndex={0} aria-label="HTTP results table"><table>
          <thead><tr><th>Concurrency</th><th>Calls/request</th><th>Persisted</th><th>Calls/s</th><th>P50 ms</th><th>P95 ms</th><th>P99 ms</th><th>Read P95 ms</th><th>Errors</th></tr></thead>
          <tbody>{report.data.runs.map(run => <tr key={run.concurrency + '-' + run.batch}>
            <td>{run.concurrency}</td><td>{run.batch}</td><td>{run.persisted}</td><td>{run.calls_per_second.toFixed(1)}</td>
            <td>{run.p50_ms?.toFixed(2) ?? 'Unavailable'}</td><td>{run.p95_ms?.toFixed(2) ?? 'Unavailable'}</td>
            <td>{run.p99_ms?.toFixed(2) ?? 'Unavailable'}</td><td>{run.read_p95_ms?.toFixed(2) ?? 'Unavailable'}</td>
            <td>{(run.error_rate * 100).toFixed(1)}%</td></tr>)}</tbody>
        </table></div></> : <Empty title="No recorded HTTP measurements" />}
    </Feedback>
  </Panel>
}

function AccuracyPanel({ tenant }: { tenant: string }) {
  const evaluation = useApi<Accuracy>('/benchmarks/accuracy/evaluation', tenant)
  return <Panel title="Independent fixture accuracy">
    <Feedback pending={evaluation.isPending} error={evaluation.error}>
      <div className="panel-content">
        <p className="subtle">Deterministic positives are confirmed violations. Semantic positives are review signals.</p>
        <div className="accuracy-grid">{evaluation.data && (['deterministic', 'semantic'] as const).map(mode => {
          const score = evaluation.data[mode]
          return <section key={mode}><h3>{pretty(mode)} ({score.n} cases)</h3>
            <div className="table-scroll"><table><thead><tr><th>Expected</th><th>Detected</th><th>Clear</th></tr></thead>
              <tbody><tr><th>Positive</th><td>{score.tp}</td><td>{score.fn}</td></tr>
                <tr><th>Negative</th><td>{score.fp}</td><td>{score.tn}</td></tr></tbody></table></div>
            <p>Precision {score.precision == null ? '—' : (score.precision * 100).toFixed(1) + '%'} · Recall {score.recall == null ? '—' : (score.recall * 100).toFixed(1) + '%'}</p>
            <p>{score.decisive_binary_n} binary-classified cases. F1 {score.f1?.toFixed(2) ?? 'unavailable'}.
              Review {(score.review_rate * 100).toFixed(1)}%. Incomplete {(score.incomplete_rate * 100).toFixed(1)}%.</p>
          </section>
        })}</div>
      </div>
    </Feedback>
  </Panel>
}

function Audit({ tenant }: { tenant: string }) {
  const [offset, setOffset] = useState(0)
  const trail = useApi<{items: AuditRow[]}>('/audit?offset=' + offset, tenant)
  const [selection, setSelection] = useState<number | null>(null)
  const selected = trail.data?.items.find(row => row.id === selection)
  const action = useAction(tenant)
  const result = action.data as {valid: boolean; entries?: number; broken_at?: number} | undefined
  return <><PageTitle title="Audit Trail" description="Inspect append-only audit records and verify evidence checksums.">
    <button className="button primary" disabled={action.isPending}
      onClick={() => action.mutate({path: '/audit/verify-integrity', body: {}})}><Shield size={16} /> Verify integrity</button>
    </PageTitle>
    {action.error && <p role="alert" className="error">{message(action.error)}</p>}
    {!result && !action.error && <p className="integrity-state"><Badge value={action.isPending ? 'Verifying' : 'Not yet verified'} />
      <span>Verification checks the local chain and persisted evidence.</span></p>}
    {result && <p role="status" className={result.valid ? 'notice' : 'error'}>{result.valid
      ? 'Integrity verified across ' + result.entries + ' audit entries.' : 'Integrity verification failed.'}</p>}
    <Panel title="Ledger entries"><Feedback pending={trail.isPending} error={trail.error}>
      {trail.data?.items.length ? <div className="table-scroll"><table><thead><tr>
        <th>Record</th><th>Action</th><th>Call</th><th>Recorded at</th><th>Checksum</th></tr></thead>
        <tbody>{trail.data.items.map(row => <tr key={row.id}><td><button className="table-action mono" aria-pressed={row.id === selection}
          onClick={() => setSelection(row.id)}>#{row.id}</button></td><td>{pretty(row.action)}</td>
          <td><Link className="text-link mono" to={'/calls/' + row.data.call_id}>{row.data.call_id}</Link></td>
          <td>{date(row.timestamp)}</td><td className="mono" title={row.hash}>{row.hash.slice(0, 16)}…</td></tr>)}</tbody>
      </table></div> : <Empty title="No ledger entries" />}
      <div className="pagination"><button className="button secondary" disabled={!offset} onClick={() => setOffset(offset - 25)}>Previous</button>
        <button className="button secondary" disabled={(trail.data?.items.length ?? 0) < 25} onClick={() => setOffset(offset + 25)}>Next</button></div>
    </Feedback></Panel>
    {selected && <Panel title={'Ledger record #' + selected.id} action={<button className="button secondary"
      onClick={() => setSelection(null)}>Close details</button>}>
      <dl className="config">
        <div><dt>Policy snapshot</dt><dd className="mono">{selected.data.policy_hash ?? '—'}</dd></div>
        <div><dt>Checksum</dt><dd className="mono">{selected.hash} <Copy value={selected.hash} label="Copy checksum" /></dd></div>
        <div><dt>Previous checksum</dt><dd className="mono">{selected.previous}</dd></div>
      </dl>
    </Panel>}</>
}

function System({ tenant, theme, setTheme }: {tenant: string; theme: 'light' | 'dark'; setTheme: (theme: 'light' | 'dark') => void}) {
  const config = useApi<Record<string, string | number>>('/system/config', tenant)
  const groups = [
    {title: 'Application and runtime', keys: ['version', 'database', 'scope']},
    {title: 'Verification engine', keys: ['semantic', 'policy_version', 'policy_hash']},
    {title: 'Worker and request limits', keys: ['workload_slots', 'body_limit']},
    {title: 'Integrations', keys: ['producer_integration']},
  ]
  return <><PageTitle title="System Settings" description="Review runtime, verification and interface preferences." />
    <Feedback pending={config.isPending} error={config.error}><div className="settings-grid">
      {groups.map(group => <Panel key={group.title} title={group.title} action={<span className="subtle">Read only</span>}>
        <dl className="config">{group.keys.map(key => <div key={key}><dt>{pretty(key)}</dt>
          <dd className="mono">{config.data?.[key] ?? 'Unavailable'}</dd></div>)}</dl>
      </Panel>)}
      <Panel title="Appearance"><div className="panel-content"><label htmlFor="theme-preference">Theme preference</label>
        <select id="theme-preference" value={theme} onChange={event => setTheme(event.target.value === 'dark' ? 'dark' : 'light')}>
          <option value="light">Light</option><option value="dark">Dark</option>
        </select></div></Panel>
    </div></Feedback></>
}

function App() {
  const [theme, setTheme] = useState<'light' | 'dark'>(() => localStorage.getItem('voiceguard-theme') === 'light' ? 'light' : 'dark')
  const [tenant, setTenant] = useState('tenant-1')
  const [menu, setMenu] = useState(false)
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('voiceguard-rail') === 'true')
  const drawer = useRef<HTMLElement>(null)
  const toggle = useRef<HTMLButtonElement>(null)
  const location = useLocation()
  const page = links.find(link => link.to === location.pathname)
    ?? links.find(link => location.pathname.startsWith(link.to + '/'))
  const live = useStream()
  const shellConfig = useApi<{version: string; policy_version: string; semantic: string}>('/system/config', tenant)
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('voiceguard-theme', theme)
  }, [theme])
  useEffect(() => {
    localStorage.setItem('voiceguard-rail', String(collapsed))
  }, [collapsed])
  useEffect(() => {
    if (!menu) return
    const navigation = drawer.current
    const trigger = toggle.current
    if (!navigation) return
    const close = navigation.querySelector<HTMLButtonElement>('.sidebar-close')
    close?.focus()
    function keydown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenu(false)
      if (event.key !== 'Tab') return
      const items = [...(navigation?.querySelectorAll<HTMLElement>('a, .sidebar-close') ?? [])]
      const first = items[0], last = items.at(-1)
      if (event.shiftKey && document.activeElement === first) {event.preventDefault(); last?.focus()}
      if (!event.shiftKey && document.activeElement === last) {event.preventDefault(); first?.focus()}
    }
    const desktop = window.matchMedia('(min-width: 851px)')
    const resize = () => { if (desktop.matches) setMenu(false) }
    desktop.addEventListener('change', resize)
    document.addEventListener('keydown', keydown)
    return () => {
      desktop.removeEventListener('change', resize)
      document.removeEventListener('keydown', keydown)
      trigger?.focus()
    }
  }, [menu])
  return <div className={'shell' + (collapsed ? ' rail-collapsed' : '')}>
    {menu && <button className="scrim" aria-label="Close navigation" onClick={() => setMenu(false)} />}
    <aside ref={drawer} id="workspace-navigation" role={menu ? 'dialog' : undefined}
      aria-modal={menu || undefined} aria-label="Workspace navigation" className={'sidebar' + (menu ? ' sidebar-open' : '')}>
      <Link className="brand" to="/" aria-label="VoiceGuard overview" onClick={() => setMenu(false)}>
        <span className="brand-mark"><svg viewBox="0 0 32 32" width="29" height="29" fill="none" aria-hidden="true">
          <path d="M16 3.5 26 7v8.4c0 5.2-3.2 9.1-10 13.1-6.8-4-10-7.9-10-13.1V7L16 3.5Z" />
          <path d="M9 15.5h3l2-4.5 2.6 9 2-6 1.4 1.5h3" />
        </svg></span><span><strong>Voice<span>Guard</span></strong></span></Link>
      <div className="workspace-label"><span className="workspace-letter"><AudioLines size={15} /></span><span><strong>Local workspace</strong><small>Synthetic evaluation</small></span></div>
      <button className="icon-button sidebar-close" aria-label="Close navigation" onClick={() => setMenu(false)}><X size={20} /></button>
      <nav aria-label="Main navigation">{['OPERATIONS', 'VERIFICATION', 'SYSTEM'].map(group =>
        <div className="nav-group" key={group}><span>{group}</span>{links.filter(link => link.group === group)
          .map(({to, name, icon: Icon}) => <NavLink to={to} key={to} end={to === '/'} title={collapsed ? name : undefined} aria-label={name} onClick={() => setMenu(false)}>
            <Icon size={17} /><span>{name}</span></NavLink>)}</div>)}</nav>
      <div className="sidebar-footer">
        <span className={'rail-stream' + (live ? ' online' : '')} title={live ? 'Stream connected' : 'Stream disconnected'}><i /></span>
        <div className="rail-status"><strong>{live ? 'Stream connected' : 'Stream disconnected'}</strong>
          {shellConfig.data?.version && <small>VoiceGuard v{shellConfig.data.version}</small>}</div>
        <button className="icon-button rail-toggle" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed}
          aria-controls="workspace-navigation" onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}</button>
      </div>
    </aside>
    <div className="body" inert={menu || undefined}>
      <header className="topbar"><div className="breadcrumbs">
        <button ref={toggle} className="icon-button mobile-menu" aria-label="Open navigation" aria-haspopup="dialog" aria-expanded={menu} onClick={() => setMenu(true)}><Menu size={19} /></button>
        <span>{page?.group === "OPERATIONS" ? "Operations" : page?.group === "VERIFICATION" ? "Verification" : "System"}</span><ChevronRight size={14} /><strong>{page?.name ?? 'Page'}</strong></div>
        <div className="top-actions"><span className={'connection' + (live ? ' online' : '')}><i />{live ? 'Connected' : 'Disconnected'}</span>
          <label className="tenant"><select aria-label="Tenant" value={tenant} onChange={event => setTenant(event.target.value)}>
            {Array.from({length: 20}, (_, index) => <option key={index} value={'tenant-' + (index + 1)}>Tenant {index + 1}</option>)}
          </select><ChevronDown size={14} /></label>
          <button className="icon-button" aria-label="Toggle color theme" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button></div>
      </header>
      <main key={tenant} data-view={location.pathname.startsWith('/calls/') ? 'trace' : location.pathname.slice(1) || 'overview'}><Routes>
        <Route path="/" element={<Dashboard tenant={tenant} live={live} />} />
        <Route path="/live" element={<Monitor tenant={tenant} live={live} renderJobs={jobs => <JobList items={jobs} tenant={tenant} />} />} />
        <Route path="/calls" element={<Calls tenant={tenant} />} />
        <Route path="/calls/:id" element={<CallDetail key={location.pathname} tenant={tenant} />} />
        <Route path="/violations" element={<Violations tenant={tenant} />} />
        <Route path="/policies" element={<Policies tenant={tenant} />} />
        <Route path="/lab" element={<Workloads key="lab" tenant={tenant} mode="lab" />} />
        <Route path="/simulations" element={<Workloads key="sim" tenant={tenant} mode="simulation" />} />
        <Route path="/benchmarks" element={<Workloads key="bench" tenant={tenant} mode="benchmark" />} />
        <Route path="/audit" element={<Audit tenant={tenant} />} />
        <Route path="/settings" element={<System tenant={tenant} theme={theme} setTheme={setTheme} />} />
        <Route path="*" element={<Empty title="Page not found"><Link to="/" className="text-link">Return to overview</Link></Empty>} />
      </Routes></main>
    </div>
  </div>
}

const client = new QueryClient()
const root = document.getElementById('root')
if (root) createRoot(root).render(<StrictMode><QueryClientProvider client={client}><BrowserRouter><App /></BrowserRouter></QueryClientProvider></StrictMode>)
