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