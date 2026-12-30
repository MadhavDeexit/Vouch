import { useEffect, useState } from 'react'
import { getActivity, verifyChain, type ChainStatus, type LogEntry } from './api'

export default function ActivityLog({ token }: { token: string }) {
  const [rows, setRows] = useState<LogEntry[] | null>(null)
  const [chain, setChain] = useState<ChainStatus | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getActivity(token).then(setRows).catch((e: Error) => setError(e.message))
  }, [token])

  return (
    <>
      <h1>Activity log</h1>
      <div>
        <button onClick={() =>
          verifyChain(token).then(setChain).catch((e: Error) => setError(e.message))}>
          Verify integrity
        </button>
      </div>
      {chain && (
        <p className={chain.ok ? 'ok' : 'error'} role="status">
          {chain.ok
            ? `Intact: ${chain.checked} entries checked`
            : `Tampering detected at entry ${chain.broken_at_id}`}
        </p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      {!rows && !error && <p className="muted">Loading...</p>}
      {rows && (
        <section className="panel">
          <table>
            <thead><tr><th>When</th><th>Who</th><th>Action</th><th>Item</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{new Date(r.created_at).toLocaleString('en-GB')}</td>
                  <td>{r.actor_email ?? '-'}</td>
                  <td>{r.action}</td>
                  <td>{r.entity_type ? `${r.entity_type} ${r.entity_id}` : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  )
}