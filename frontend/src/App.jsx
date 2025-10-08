import React, { useEffect, useState } from 'react'
import MapView from './MapView'

export default function App() {
  const [policyResult, setPolicyResult] = useState(null)
  const [alerts, setAlerts] = useState([])

  async function submitPolicy(e) {
    e.preventDefault()
    const form = e.target
    const policy = form.policy.value
    const region = form.region.value || 'test-region'
    const res = await fetch('/simulate-policy', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ policy, region }),
    })
    const data = await res.json()
    setPolicyResult(data)
  }

  useEffect(() => {
    let es
    try {
      es = new EventSource('/stream/alerts')
      es.onmessage = (ev) => {
        try {
          setAlerts(prev => [ev.data, ...prev].slice(0, 50))
        } catch (e) {}
      }
    } catch (e) {
      console.warn('EventSource not available, falling back to polling')
    }
    // cleanup
    return () => { if (es) es.close() }
  }, [])

  return (
    <div className="app">
      <header>
        <h1>TerraPulse</h1>
        <p>Climate Intelligence Dashboard</p>
      </header>
      <main style={{display: 'flex', gap: 16}}>
        <div style={{flex: 1}}>
          <MapView />
        </div>
        <aside style={{width: 360}}>
          <h3>Policy Simulator</h3>
          <form onSubmit={submitPolicy}>
            <div>
              <label>Region</label>
              <input name="region" defaultValue="test-region" />
            </div>
            <div>
              <label>Policy</label>
              <textarea name="policy" rows={6} />
            </div>
            <button type="submit">Simulate</button>
          </form>
          {policyResult && (
            <div style={{marginTop: 12}}>
              <h4>Result</h4>
              <pre>{JSON.stringify(policyResult, null, 2)}</pre>
            </div>
          )}
          <div style={{marginTop: 12}}>
            <h4>Alerts</h4>
            <ul>
              {alerts.map((a, i) => <li key={i}>{a}</li>)}
            </ul>
          </div>
        </aside>
      </main>
    </div>
  )
}
