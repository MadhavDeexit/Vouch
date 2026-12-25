import { useState } from 'react'
import Login from './Login'
import type { User } from './api'

export default function App() {
  const [session, setSession] = useState<{ token: string; user: User } | null>(null)

  if (!session) {
    return <Login onLogin={(token, user) => setSession({ token, user })} />
  }

  return (
    <main className="center">
      <div className="card">
        <h1>Welcome, {session.user.name}</h1>
        <p className="muted">Signed in as {session.user.role}</p>
        <button onClick={() => setSession(null)}>Sign out</button>
      </div>
    </main>
  )
}