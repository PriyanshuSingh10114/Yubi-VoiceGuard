import { useState, type ReactNode } from 'react'
import { Clipboard, FileSearch } from 'lucide-react'
import type { Decision } from './api'

export const decisions: Decision[] = ['PASS', 'VIOLATION', 'REVIEW_REQUIRED', 'INCOMPLETE']
export const labels: Record<Decision, string> = {
  PASS: 'Compliant', VIOLATION: 'Violation', REVIEW_REQUIRED: 'Needs review', INCOMPLETE: 'Incomplete',
}
export const number = new Intl.NumberFormat()
export const pretty = (value: string) => value.replaceAll('_', ' ').replace(/\b\w/g, char => char.toUpperCase())
export const date = (value: string) => new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
export const message = (error: unknown) => error instanceof Error ? error.message : String(error)

export function Badge({ value }: { value: string }) {
  return <span className={'badge badge-' + value.toLowerCase()}><i />{labels[value as Decision] ?? pretty(value.toLowerCase())}</span>
}

export function Panel({ title, action, children }: { title: string; action?: ReactNode; children: ReactNode }) {
  return <section className="panel"><header className="panel-title"><h2>{title}</h2>{action}</header>{children}</section>
}

export function PageTitle({ title, description, children }: { title: string; description: string; children?: ReactNode }) {
  return <div className="page-title"><div><h1>{title}</h1><p>{description}</p></div>
    {children && <div className="actions">{children}</div>}</div>
}

export function Feedback({ pending, error, children }: { pending?: boolean; error?: unknown; children: ReactNode }) {
  if (error) return <p role="alert" className="error">{message(error)}</p>
  if (pending) return <div className="loading" role="status"><span>Loading records…</span><i /><i /></div>
  return children
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="empty"><FileSearch size={21} /><strong>{title}</strong>{children}</div>
}

export function Copy({ value, label = 'Copy identifier' }: { value: string; label?: string }) {
  const [status, setStatus] = useState('')
  return <span className="copy-control"><button className="icon-button compact" type="button" aria-label={label} title={label}
    onClick={async () => {
      try { await navigator.clipboard.writeText(value); setStatus('Copied') }
      catch { setStatus('Copy unavailable') }
    }}><Clipboard size={14} /></button>
    {status && <span role="status" className="copy-status">{status}</span>}</span>
}

