export type User = {
  id: number
  name: string
  email: string
  role: 'admin' | 'owner' | 'reviewer'
  mfa_enabled: boolean
}

export type LoginResult = {
  access_token: string | null
  mfa_required: boolean
  mfa_token: string | null
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch('/api' + path, options).catch(() => {
    throw new Error('Cannot reach the server')
  })
  const data = await res.json().catch(() => null)
  if (res.status === 401 && options.headers && 'Authorization' in options.headers) {
    window.dispatchEvent(new Event('session-expired'))
  }
  if (!res.ok) {
    throw new Error(
      typeof data?.detail === 'string' ? data.detail : 'Something went wrong',
    )
  }
  return data as T
}

export const login = (email: string, password: string) =>
  request<LoginResult>('/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password }),
  })

export const verifyMfa = (mfaToken: string, code: string) =>
  request<{ access_token: string }>('/auth/mfa/verify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mfa_token: mfaToken, code }),
  })

export const getMe = (token: string) =>
  request<User>('/auth/me', { headers: { Authorization: `Bearer ${token}` } })


export type Audit = { id: number; name: string; company: string; framework: string }

export type Summary = {
  total: number
  pending: number
  submitted: number
  approved: number
  rejected: number
  overdue: number
}

export type EvidenceRequest = {
  id: number
  title: string
  due_date: string
  status: 'pending' | 'submitted' | 'approved' | 'rejected'
  is_overdue: boolean
}

const auth = (token: string) => ({ headers: { Authorization: `Bearer ${token}` } })

export const getAudits = (token: string) => request<Audit[]>('/audits', auth(token))

export const getSummary = (token: string, auditId: number) =>
  request<Summary>(`/audits/${auditId}/summary`, auth(token))

export const getRequests = (token: string, auditId: number) =>
  request<EvidenceRequest[]>(`/requests?audit_id=${auditId}`, auth(token))


export type RequestDetails = EvidenceRequest & {
  owner_id: number
  reviewer_id: number | null
}
export type EvidenceFile = { id: number; original_filename: string; sha256: string }
export type Review = { id: number; decision: string; comment: string | null; created_at: string }

export const getRequest = (token: string, id: number) =>
  request<RequestDetails>(`/requests/${id}`, auth(token))
export const getFiles = (token: string, id: number) =>
  request<EvidenceFile[]>(`/requests/${id}/files`, auth(token))
export const getReviews = (token: string, id: number) =>
  request<Review[]>(`/requests/${id}/reviews`, auth(token))

export function uploadFile(token: string, id: number, file: File) {
  const body = new FormData()
  body.append('file', file)
  return request(`/requests/${id}/files`, { method: 'POST', body, ...auth(token) })
}

export const reviewRequest = (
  token: string, id: number, decision: 'approved' | 'rejected', comment: string,
) =>
  request(`/requests/${id}/review`, {
    method: 'POST',
    headers: { ...auth(token).headers, 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, comment: comment || null }),
  })

export async function downloadFile(token: string, file: EvidenceFile) {
  const res = await fetch(`/api/files/${file.id}/download`, auth(token))
  if (!res.ok) throw new Error('Download failed')
  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = file.original_filename
  link.click()
  URL.revokeObjectURL(url)
}


export type LogEntry = {
  id: number
  actor_email: string | null
  action: string
  entity_type: string | null
  entity_id: number | null
  created_at: string
}
export type ChainStatus = { ok: boolean; checked: number; broken_at_id: number | null }

export const getActivity = (token: string) => request<LogEntry[]>('/activity', auth(token))
export const verifyChain = (token: string) => request<ChainStatus>('/activity/verify', auth(token))


const json = (body: object): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const forgotPassword = (email: string) =>
  request<{ message: string }>('/auth/forgot-password', json({ email }))
export const resetPassword = (token: string, new_password: string) =>
  request<{ message: string }>('/auth/reset-password', json({ token, new_password }))