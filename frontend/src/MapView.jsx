import React, { useEffect, useState } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Polygon } from 'react-leaflet'

export default function MapView() {
  const [regions, setRegions] = useState([])

  useEffect(() => {
    async function load() {
      // For scaffold, fetch /regions/test-region to show sample data
      try {
        const res = await fetch('/regions/test-region')
        const data = await res.json()
        // convert recent items to markers
        const items = data.recent || []
        const parsed = items.map((it, idx) => ({ id: idx, text: it }))
        setRegions(parsed)
      } catch (e) {
        console.error(e)
      }
    }
    load()
  }, [])

  return (
    <div>
      <MapContainer center={[20,0]} zoom={2} style={{height: '500px'}}>
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {regions.map(r => (
          <Marker key={r.id} position={[20 + r.id * 0.1, 0 + r.id * 0.1]}>
            <Popup>{r.text}</Popup>
          </Marker>
        ))}
      </MapContainer>
      <div style={{marginTop: 8}}>
        <h4>Recent Ingest</h4>
        <ul>
          {regions.map(r => <li key={r.id}>{r.text}</li>)}
        </ul>
      </div>
    </div>
  )
}
