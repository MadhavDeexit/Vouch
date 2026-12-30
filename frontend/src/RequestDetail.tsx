import { useEffect, useState } from 'react'
import {
  downloadFile, getFiles, getRequest, getReviews, reviewRequest, uploadFile,
  type EvidenceFile, type RequestDetails, type Review, type User,
} from './api'

type Props = {
  token: string
  user: User
  requestId: number
  onChanged: () => void
  onClose: () => void
}
type Data = { req: RequestDetails; files: EvidenceFile[]; reviews: Review[] }

export default function RequestDetail({ token, user, requestId, onChanged, onClose }: Props) {
  const [data, setData] = useState<Data | null>(null)
  const [tick, setTick] = useState(0)
  const [file, setFile] = useState<File | null>(null)
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    Promise.all([
      getRequest(token, requestId),
      getFiles(token, requestId),
      getReviews(token, requestId),
    ])
      .then(([req, files, reviews]) => setData({ req, files, reviews }))
      .catch((e: Error) => setError(e.message))
  }, [token, requestId, tick])

  async function run(action: () => Promise<unknown>) {
    setError('')
    setBusy(true)
    try {
      await action()
      setTick((t) => t + 1)
      onChanged()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (!data) return <section className="panel">{error || 'Loading...'}</section>

  const { req, files, reviews } = data
  const canUpload = user.id === req.owner_id && ['pending', 'rejected'].includes(req.status)
  const canReview = user.id === req.reviewer_id && req.status === 'submitted'

  return (
    <section className="panel detail">
      <h2>{req.title}</h2>
      <p className="muted">Status: {req.status}</p>
      {error && <p className="error" role="alert">{error}</p>}

      <h3>Files</h3>
      {files.length === 0 && <p className="muted">No files uploaded yet.</p>}
      {files.map((f) => (
        <div key={f.id}>
          <button className="link" onClick={() => run(() => downloadFile(token, f))}>
            {f.original_filename}
          </button>
          <span className="muted"> SHA-256: {f.sha256.slice(0, 12)}...</span>
        </div>
      ))}

      {canUpload && (
        <>
          <label>
            Upload evidence
            <input type="file" accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.log,.docx,.xlsx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={!file || busy}
            onClick={() => file && run(() => uploadFile(token, req.id, file))}>
            Upload
          </button>
        </>
      )}

      {canReview && (
        <>
          <label>
            Comment (required to reject)
            <textarea value={comment} onChange={(e) => setComment(e.target.value)} />
          </label>
          <button disabled={busy} onClick={() => {
            if (window.confirm('Approve this evidence? It will be locked.'))
              run(() => reviewRequest(token, req.id, 'approved', comment.trim()))
          }}>
            Approve
          </button>
          <button className="danger" disabled={busy || !comment.trim()}
            onClick={() => run(() => reviewRequest(token, req.id, 'rejected', comment.trim()))}>
            Reject
          </button>
        </>
      )}

      {reviews.length > 0 && <h3>Review history</h3>}
      {reviews.map((r) => (
        <p key={r.id}>
          <strong>{r.decision}</strong> {r.comment}
        </p>
      ))}

      <button className="link" onClick={onClose}>Close</button>
    </section>
  )
}