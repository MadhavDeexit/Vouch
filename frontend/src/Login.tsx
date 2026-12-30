import ForgotPassword from './ForgotPassword'
import { useState } from 'react'
import { getMe, login, verifyMfa, type User } from './api'

type Props = { onLogin: (token: string, user: User) => void }

export default function Login({ onLogin }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [mfaToken, setMfaToken] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [forgot, setForgot] = useState(false)

  async function finish(token: string) {
    onLogin(token, await getMe(token))
  }

  async function submit() {
    setError('')
    setBusy(true)
    try {
      if (mfaToken) {
        const result = await verifyMfa(mfaToken, code.trim())
        await finish(result.access_token)
      } else {
        const result = await login(email, password)
        if (result.mfa_required) {
          setMfaToken(result.mfa_token)
          setPassword('')
        } else {
          await finish(result.access_token!)
        }
      }
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (forgot) return <ForgotPassword onBack={() => setForgot(false)} />

  return (
    <main className="center">
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <h1>Vouch</h1>
        <p className="muted">
          {mfaToken ? 'Enter the code from your authenticator app' : 'Sign in to continue'}
        </p>

        {mfaToken ? (
          <label>
            Code
            <input value={code} onChange={(e) => setCode(e.target.value)}
              autoComplete="one-time-code" autoFocus required />
          </label>
        ) : (
          <>
            <label>
              Email
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                autoComplete="username" required />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password" required />
            </label>
          </>
        )}

        {error && <p className="error" role="alert">{error}</p>}

        <button disabled={busy}>
          {busy ? 'Please wait...' : mfaToken ? 'Verify' : 'Sign in'}
        </button>
        {mfaToken && (
          <button type="button" className="link"
            onClick={() => { setMfaToken(null); setCode(''); setError('') }}>
            Back to sign in
          </button>
        )}
        {!mfaToken && (
          <button type="button" className="link" onClick={() => setForgot(true)}>
            Forgot password?
          </button>
        )}
      </form>
    </main>
  )
}