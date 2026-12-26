import { useEffect, useState } from 'react'
import Dashboard from './Dashboard'
import Login from './Login'
import type { User } from './api'

export default function App() {
  const [session, setSession] = useState<{ token: string; user: User } | null>(null)

  useEffect(() => {
    const expire = () => setSession(null)
    window.addEventListener('session-expired', expire)
    return () => window.removeEventListener('session-expired', expire)
  }, [])

  if (!session) {
    return <Login onLogin={(token, user) => setSession({ token, user })} />
  }
  return <Dashboard token={session.token} user={session.user} onLogout={() => setSession(null)} />
}