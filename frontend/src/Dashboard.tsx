import RequestDetail from './RequestDetail'
import { useEffect, useState } from 'react'
import {
  getAudits, getRequests, getSummary,
  type Audit, type EvidenceRequest, type Summary, type User,
} from './api'

type Props = { token: string; user: User; onLogout: () => void }
type Data = { auditId: number; summary: Summary; requests: EvidenceRequest[] }

const cards = ['overdue', 'pending', 'submitted', 'approved', 'rejected'] as const

const formatDate = (value: string) =>
  new Date(value + 'T00:00:00').toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
  })

export default function Dashboard({ token, user, onLogout }: Props) {
  const [audits, setAudits] = useState<Audit[] | null>(null)
  const [auditId, setAuditId] = useState<number | null>(null)
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState('')
  const [openId, setOpenId] = useState<number | null>(null)
  const [version, setVersion] = useState(0)

  useEffect(() => {
    getAudits(token)
      .then((list) => {
        setAudits(list)
        setAuditId(list[0]?.id ?? null)
      })
      .catch((e: Error) => setError(e.message))
  }, [token])

  useEffect(() => {
    if (auditId === null) return
    let current = true // ignore replies for an audit we've switched away from
    Promise.all([getSummary(token, auditId), getRequests(token, auditId)])
      .then(([summary, requests]) => {
        if (current) setData({ auditId, summary, requests })
      })
      .catch((e: Error) => current && setError(e.message))
    return () => { current = false }
  }, [token, auditId, version])

  const loading = audits === null || (auditId !== null && data?.auditId !== auditId)
  const rows = [...(data?.requests ?? [])].sort(
    (a, b) => Number(b.is_overdue) - Number(a.is_overdue),
  )

  return (
    <div className="layout">
      <nav className="sidebar">
        <strong>Vouch</strong>
        <span aria-current="page">Dashboard</span>
        <div className="who">
          {user.name} ({user.role})
          <button onClick={onLogout}>Sign out</button>
        </div>
      </nav>
      {openId !== null && (
        <RequestDetail key={openId} token={token} user={user} requestId={openId}
          onChanged={() => setVersion((v) => v + 1)} onClose={() => setOpenId(null)} />
      )}
      <main className="content">
        <h1>Dashboard</h1>

        {audits && audits.length > 0 && (
          <label>
            Audit
            <select value={auditId ?? ''} onChange={(e) => { setAuditId(Number(e.target.value)); setOpenId(null) }}>
              {audits.map((a) => (
                <option key={a.id} value={a.id}>{a.name} ({a.company})</option>
              ))}
            </select>
          </label>
        )}

        {error && <p className="error" role="alert">{error}</p>}
        {!error && loading && <p className="muted">Loading...</p>}
        {audits?.length === 0 && <p className="muted">No audits yet.</p>}

        {!loading && data && (
          <>
            <section className="stats">
              {cards.map((key) => (
                <div key={key} className={`stat ${key}`}>
                  <span>{key}</span>
                  <strong>{data.summary[key]}</strong>
                </div>
              ))}
            </section>

            <section className="panel">
              <h2>Evidence requests</h2>
              {rows.length === 0 ? (
                <p className="muted">No requests assigned to you in this audit.</p>
              ) : (
                <table>
                  <thead>
                    <tr><th>Request</th><th>Due</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.id}>
                        <td>{r.title}</td>
                        <td>{formatDate(r.due_date)}</td>
                        <td><button className="link" onClick={() => setOpenId(r.id)}>{r.title}</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  )
}