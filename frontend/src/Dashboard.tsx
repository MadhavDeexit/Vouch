import { useEffect, useState } from 'react'
import ActivityLog from './ActivityLog'
import RequestDetail from './RequestDetail'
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
  const [view, setView] = useState<'dashboard' | 'activity'>('dashboard')
  const [audits, setAudits] = useState<Audit[] | null>(null)
  const [auditId, setAuditId] = useState<number | null>(null)
  const [data, setData] = useState<Data | null>(null)
  const [openId, setOpenId] = useState<number | null>(null)
  const [version, setVersion] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    getAudits(token)
      .then((list) => { setAudits(list); setAuditId(list[0]?.id ?? null) })
      .catch((e: Error) => setError(e.message))
  }, [token])

  useEffect(() => {
    if (auditId === null) return
    let current = true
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
  const navItem = (key: 'dashboard' | 'activity', label: string) => (
    <button className="navlink" aria-current={view === key ? 'page' : undefined}
      onClick={() => setView(key)}>
      {label}
    </button>
  )

  return (
    <div className="layout">
      <nav className="sidebar">
        <strong>Vouch</strong>
        {navItem('dashboard', 'Dashboard')}
        {user.role === 'admin' && navItem('activity', 'Activity log')}
        <div className="who">
          {user.name} ({user.role})
          <button onClick={onLogout}>Sign out</button>
        </div>
      </nav>

      <main className="content">
        {view === 'activity' ? (
          <ActivityLog token={token} />
        ) : (
          <>
            <h1>Dashboard</h1>
            {audits && audits.length > 0 && (
              <label>
                Audit
                <select value={auditId ?? ''}
                  onChange={(e) => { setAuditId(Number(e.target.value)); setOpenId(null) }}>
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

                {openId !== null && (
                  <RequestDetail key={openId} token={token} user={user} requestId={openId}
                    onChanged={() => setVersion((v) => v + 1)}
                    onClose={() => setOpenId(null)} />
                )}

                <section className="panel">
                  <h2>Evidence requests</h2>
                  {rows.length === 0 ? (
                    <p className="muted">No requests assigned to you in this audit.</p>
                  ) : (
                    <table>
                      <thead><tr><th>Request</th><th>Due</th><th>Status</th></tr></thead>
                      <tbody>
                        {rows.map((r) => (
                          <tr key={r.id}>
                            <td>
                              <button className="link" onClick={() => setOpenId(r.id)}>
                                {r.title}
                              </button>
                            </td>
                            <td>{formatDate(r.due_date)}</td>
                            <td>
                              <span className={`badge ${r.status}`}>{r.status}</span>
                              {r.is_overdue && <span className="badge late">overdue</span>}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </section>
              </>
            )}
          </>
        )}
      </main>
    </div>
  )
}