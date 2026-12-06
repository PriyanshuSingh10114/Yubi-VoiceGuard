import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { Activity, ArrowUpRight, AudioLines, Clock3, Database, Fingerprint, GitBranch, ListChecks, Play, ShieldCheck, Sparkles } from 'lucide-react'
import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, useApi, type Call, type RecordedBenchmarks, type Finding, type History, type Job, type Page, type Policy, type Summary } from './api'
import { Badge, date, decisions, Empty, Feedback, message, number } from './ui'

const outcomes = [
  {key: 'PASS', label: 'Verified compliant', tone: 'healthy'},
  {key: 'VIOLATION', label: 'Confirmed violations', tone: 'critical'},
  {key: 'REVIEW_REQUIRED', label: 'Review required', tone: 'review'},
  {key: 'INCOMPLETE', label: 'Incomplete evidence', tone: 'unknown'},
] as const

export function activityMode(buckets: History['buckets']) {
  const populated = buckets.filter(bucket => bucket.total > 0).length
  return populated === 0 ? 'empty' : populated === 1 ? 'snapshot' : 'trend'
}

function OutcomeBar({counts}: {counts: Summary['counts']}) {
  return <div className="posture-bar" aria-hidden="true">
    {outcomes.map(({key, tone}) => counts[key] ? <span key={key} className={tone} style={{flexGrow: counts[key]}} /> : null)}
  </div>
}

function bucketTime(bucket: string) {
  if (bucket.length === 7) return Date.parse(bucket + '-01T00:00Z')
  if (bucket.length === 10) return Date.parse(bucket + 'T00:00Z')
  return Date.parse(bucket + (bucket.length === 13 ? ':00Z' : 'Z'))
}

function ActivityView({buckets}: {buckets: History['buckets']}) {
  const mode = activityMode(buckets)
  if (mode === 'empty') return <Empty title="No audits in this time range">Change the range or run a synthetic workload.</Empty>
  if (mode === 'snapshot') {
    const bucket = buckets.find(item => item.total > 0)!
    return <div className="activity-snapshot"><div><strong>{number.format(bucket.total)}</strong>
      <span>Audits in one populated period</span><time>{bucket.bucket.replace('T', ' ')} UTC</time></div>
      <p className="subtle">A trend is available when audits span multiple periods.</p>
    </div>
  }
  const chart = [{key: 'total', label: 'All audits', tone: 'signal'}, ...outcomes]
  const points = buckets.map(bucket => ({bucket: bucket.bucket, stamp: bucketTime(bucket.bucket), total: bucket.total,
    ...Object.fromEntries(decisions.map(key => [key, bucket.counts[key] ?? 0]))}))
  const labels = new Map(points.map(point => [point.stamp, point.bucket]))
  const ticks = points.filter((_, index) => index % Math.max(1, Math.ceil(points.length / 7)) === 0 ||
    index === points.length - 1).map(point => point.stamp)
  return <div className="activity-trend">
    <div className="snapshot-legend">{chart.map(item => <span key={item.key}><i className={item.tone} />{item.label}</span>)}</div>
    <ResponsiveContainer width="100%" height={175}>
      <ComposedChart data={points}
        margin={{left: 0, right: 13, top: 8, bottom: 0}}>
        <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="3 5" />
        <XAxis dataKey="stamp" type="number" scale="time" domain={['dataMin', 'dataMax']} ticks={ticks} tickFormatter={(stamp: number) => {
          const value = labels.get(stamp) ?? ''
          return value.includes('T') ? value.slice(11) : value.length === 7 ? value : value.slice(5)
        }}
          tick={{fill: 'var(--muted)', fontSize: 11}} minTickGap={14} tickLine={false} axisLine={false} />
        <YAxis width={37} allowDecimals={false} tick={{fill: 'var(--muted)', fontSize: 11}} tickLine={false} axisLine={false} />
        <Tooltip labelFormatter={value => (labels.get(Number(value)) ?? '').replace('T', ' ') + ' UTC'} />
        <Area type="linear" dataKey="total" fill="var(--signal)" fillOpacity={0.08} stroke="none" tooltipType="none" isAnimationActive={false} />
        {chart.map(item => <Line key={item.key} type="linear" dataKey={item.key} name={item.label} dot={false}
          stroke={'var(--' + item.tone + ')'} strokeWidth={item.key === 'total' ? 2.5 : 1.4} isAnimationActive={false} />)}
      </ComposedChart>
    </ResponsiveContainer>
  </div>
}

const stages = [
  {label: 'Event ingestion', icon: AudioLines, detail: 'JSON/JSONL becomes typed events. Invalid payloads, kinds or timestamps are rejected.'},
  {label: 'Trust validation', icon: Fingerprint, detail: 'Accept a scoped signed envelope or classify an operator import as untrusted. Invalid signatures and replayed nonces are rejected.'},
  {label: 'State replay', icon: GitBranch, detail: 'Rebuild call state from sequence slots. Gaps and time regressions create evidence issues. Conflicting identities are rejected.'},
  {label: 'Invariant checks', icon: ListChecks, detail: 'Evaluate each event against the pinned policy and prior state. Conclusive failures produce findings linked to the triggering event.'},
  {label: 'Semantic signals', icon: Sparkles, detail: 'Scan utterance text for local heuristic risk signals. Signals request review, while evaluator errors mark evidence incomplete.'},
  {label: 'Audit persistence', icon: Database, detail: 'Commit events, the policy snapshot, the revision and the linked digest atomically. A failed transaction rolls back.'},
]

function findingTitle(item: Finding, policy: Policy | undefined) {
  const heuristic = item.policy_id.startsWith('SEM-') ? item.policy_id.slice(4).replaceAll('_', ' ') : ''
  return heuristic ? 'Potential ' + heuristic + ' detected' : policy?.rules.find(rule => rule.id === item.policy_id)?.name ?? item.explanation
}

export function Dashboard({tenant, live}: {tenant: string; live: boolean}) {
  const [window, setWindow] = useState('all')
  const navigate = useNavigate()
  const query = useQueryClient()
  const benchmarks = useApi<RecordedBenchmarks>('/benchmarks/recorded', tenant)
  const openDemo = useMutation({
    mutationFn: () => api<Call>('/demo/investigation', tenant, {}),
    onSuccess: call => {
      const finding = call.findings.find(item => item.status === 'VIOLATION')
      const trigger = finding?.event_ids.at(-1)
      void query.invalidateQueries({queryKey: [tenant]})
      navigate('/calls/' + call.call_id + (trigger ? '#' + trigger : ''))
    },
  })
  const generateHistory = useMutation({
    mutationFn: () => api<Job>('/simulations', tenant, {
      calls: 96, tenants: 1, seed: 42,
      start_at: new Date(Date.now() - 6 * 86400000).toISOString(), spacing_seconds: 5400,
    }),
    onSuccess: () => {
      setWindow('7d')
      void query.invalidateQueries({queryKey: [tenant]})
    },
  })
  const summary = useApi<Summary>('/dashboard/summary?window=' + window, tenant)
  const history = useApi<History>('/dashboard/timeseries?adaptive=true&window=' + window, tenant)
  const findings = useApi<Page<Finding>>('/findings?order=recent&limit=5', tenant)
  const policy = useApi<Policy>('/policies', tenant)
  const jobs = useApi<{items: Job[]}>('/simulations', tenant)
  const system = useApi<{policy_version: string; semantic: string}>('/system/config', tenant)
  const total = summary.data?.total ?? 0
  const counts = summary.data?.counts ?? {}
  const active = jobs.data?.items.filter(job => !['COMPLETED', 'CANCELLED', 'FAILED'].includes(job.status))
  const running = active?.filter(job => job.status === 'RUNNING' && job.elapsed_seconds > 0) ?? []
  const rate = running.reduce((sum, job) => sum + job.processed / job.elapsed_seconds, 0)
  const share = (value: number) => total ? (100 * value / total).toFixed(1) + '%' : '—'
  const metrics = [{label: 'Audited calls', value: total, tone: 'signal', note: 'Selected time range'}, ...outcomes.map(item => ({
    label: item.label, tone: item.tone, value: counts[item.key] ?? 0,
    note: total ? share(counts[item.key] ?? 0) + ' of audited calls' : 'No audited calls',
  }))]
  return <div className="gate-overview">
    <header className="gate-intro">
      <div><h1>Safety Operations</h1><p>Continuous verification of autonomous financial voice agents.</p>
        <div className="gate-context"><span>Synthetic evaluation</span><span className="mono">{tenant}</span>
          {system.data && <Link to="/policies" className="mono">Policy {system.data.policy_version}</Link>}</div></div>
      <div className="actions">
        <select aria-label="Call time range" value={window} onChange={event => setWindow(event.target.value)}>
          <option value="all">All call dates</option><option value="1h">Last hour</option>
          <option value="24h">Last 24 hours</option><option value="7d">Last seven days</option>
        </select>
        <Link to={'/calls?window=' + window} className="button secondary">Explore calls <ArrowUpRight size={14} /></Link>
        <Link to="/simulations" className="button primary"><Play size={14} /> New simulation</Link>
      </div>
    </header>
    <section className="investigation-launch">
      <div><h2>Investigate a revoked-consent call</h2><p>Follow a fictional billing conversation from verified identity to disclosure after revocation.</p></div>
      <button className="button primary" disabled={openDemo.isPending} onClick={() => openDemo.mutate()}>{openDemo.isPending ? 'Loading evidence' : 'Open worked investigation'} <ArrowUpRight size={15} /></button>
    </section>
    {openDemo.error && <p role="alert" className="error">{message(openDemo.error)}</p>}
    <Feedback pending={summary.isPending} error={summary.error}>
      <dl className="gate-metrics" aria-label="Safety metrics">
        {metrics.map(metric => <div key={metric.label} style={{borderTopColor: 'var(--' + metric.tone + ')'}}>
          <dt>{metric.label}</dt><dd>{number.format(metric.value)}</dd><dd className="metric-note">{metric.note}</dd>
        </div>)}
      </dl>
    </Feedback>
    <div className="gate-analytics">
      <section className="gate-panel gate-activity">
        <header><h2><Activity size={16} /> Audit Activity</h2><span>{history.data?.interval ? 'Per ' + history.data.interval + ' · ' : ''}UTC</span></header>
        {tenant === 'tenant-1' && history.data && activityMode(history.data.buckets) !== 'trend' && <div className="history-action">
          {generateHistory.isSuccess ? <Link className="text-link" to="/simulations">Track historical simulation</Link> :
            <button className="button quiet" disabled={generateHistory.isPending} onClick={() => generateHistory.mutate()}>Generate sample history</button>}
          {generateHistory.error && <p role="alert" className="error">{message(generateHistory.error)}</p>}
        </div>}
        <Feedback pending={history.isPending} error={history.error}><ActivityView buckets={history.data?.buckets ?? []} /></Feedback>
      </section>
      <section className="gate-panel gate-distribution">
        <header><h2>Safety Decision Distribution</h2></header>
        <Feedback pending={summary.isPending} error={summary.error}>
          {total > 0 ? <><OutcomeBar counts={counts} /><dl>{outcomes.map(item => <div key={item.key}>
            <dt><i style={{background: 'var(--' + item.tone + ')'}} />{item.label}</dt>
            <dd>{number.format(counts[item.key] ?? 0)} <span>{share(counts[item.key] ?? 0)}</span></dd>
          </div>)}</dl></> : <Empty title="No decisions in this range" />}
        </Feedback>
      </section>
    </div>
    <section className="gate-pipeline">
      <header><h2>Verification pipeline</h2><span>Architecture flow</span></header>
      <ol>{stages.map(({label, icon: Icon, detail}) => <li key={label}><details><summary title={detail}>
        <Icon size={15} />{label}</summary><p>{detail}</p></details></li>)}</ol>
    </section>
    <dl className="gate-health" aria-label="Operational health">
      <div><Fingerprint size={15} /><dt>API</dt><dd>{system.error ? 'Degraded' : system.data ? 'Reachable' : 'Checking'}</dd></div>
      <div><ShieldCheck size={15} /><dt>Local evaluator</dt><dd>{system.data?.semantic ? 'Available' : 'Unverified'}</dd></div>
      <div><Clock3 size={15} /><dt>P95 ingestion</dt><dd>{summary.data?.p95_ms == null ? '—' : summary.data.p95_ms.toFixed(2) + ' ms'}</dd></div>
      <div><AudioLines size={15} /><dt>Active simulations</dt><dd>{active?.length ?? '—'}</dd></div>
      <div><Activity size={15} /><dt>Run-average throughput</dt><dd>{jobs.error ? 'Unavailable' : running.length ? rate.toFixed(1) + ' calls/s' : active && live ? 'Idle' : '—'}</dd></div>
    </dl>
    <section className="capacity-strip" aria-label="Measured capacity">
      <span><strong>{(100000 / 86400).toFixed(2)} calls/s</strong> required daily average</span>
      {benchmarks.data?.sqlite && <span><strong>{benchmarks.data.sqlite.calls_per_second.toFixed(2)} calls/s</strong> measured SQLite</span>}
      {benchmarks.data?.http && <span><strong>{benchmarks.data.http.calls_per_second.toFixed(2)} calls/s</strong> measured local HTTP</span>}
      <Link className="text-link" to="/benchmarks">Benchmark evidence <ArrowUpRight size={14} /></Link>
    </section>
    <section className="gate-findings">
      <header><h2>Recent safety findings</h2><Link className="text-link" to="/violations">All findings <ArrowUpRight size={14} /></Link></header>
      <Feedback pending={findings.isPending} error={findings.error}>
        {findings.data?.items.length ? <ol>{findings.data.items.map(item => <li key={item.id}>
          <Link to={'/calls/' + item.call_id + (item.event_ids.at(-1) ? '#' + item.event_ids.at(-1) : '')}>
            <Badge value={item.severity} /><span className="gate-finding-name"><strong>{findingTitle(item, policy.data)}</strong>
              <small className="mono">{item.policy_id}{item.agent_id ? ' / ' + item.agent_id : ''}</small></span>
            <span className="gate-finding-evidence">{item.event_ids.length} evidence refs</span>
            <Badge value={item.review_status ?? 'OPEN'} /><time dateTime={item.timestamp}>{date(item.timestamp)}</time>
            <ArrowUpRight size={15} />
          </Link></li>)}</ol> : <Empty title="No findings recorded" />}
      </Feedback>
    </section>
  </div>
}
