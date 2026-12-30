import { useState } from 'react'
import { forgotPassword, resetPassword } from './api'

export default function ForgotPassword({ onBack }: { onBack: () => void }) {
  const [step, setStep] = useState<'email' | 'token' | 'done'>('email')
  const [email, setEmail] = useState('')
  const [token, setToken] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit() {
    setError('')
    setBusy(true)
    try {
      if (step === 'email') {
        setMessage((await forgotPassword(email)).message)
        setStep('token')
      } else {
        setMessage((await resetPassword(token.trim(), password)).message)
        setStep('done')
      }
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="center">
      <form className="card" onSubmit={(e) => { e.preventDefault(); submit() }}>
        <h1>Reset password</h1>
        {message && <p className="muted" role="status">{message}</p>}

        {step === 'email' && (
          <label>
            Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
              autoComplete="username" required />
          </label>
        )}
        {step === 'token' && (
          <>
            <label>
              Token from the email
              <input value={token} onChange={(e) => setToken(e.target.value)} required />
            </label>
            <label>
              New password (at least 10 characters)
              <input type="password" value={password} minLength={10}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password" required />
            </label>
          </>
        )}

        {error && <p className="error" role="alert">{error}</p>}
        {step !== 'done' && (
          <button disabled={busy}>
            {step === 'email' ? 'Send reset email' : 'Set new password'}
          </button>
        )}
        <button type="button" className="link" onClick={onBack}>Back to sign in</button>
      </form>
    </main>
  )
}