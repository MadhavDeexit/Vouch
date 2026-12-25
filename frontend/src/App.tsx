import { useEffect, useState } from 'react'

export default function App() {
  const [status, setStatus] = useState('Checking...')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((data) => setStatus(data.status))
      .catch(() => setStatus('API not reachable'))
  }, [])

  return (
    <main>
      <h1>Vouch</h1>
      <p>API status: {status}</p>
    </main>
  )
}
