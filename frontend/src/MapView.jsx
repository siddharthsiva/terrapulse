import React, { useEffect, useState, useRef } from 'react'
import { MapContainer, TileLayer, Marker, Popup, GeoJSON, useMap } from 'react-leaflet'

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

  // Load GeoJSON polygon for the region
  const [geojson, setGeojson] = useState(null)
  const mapRef = useRef()

  useEffect(() => {
    async function loadGeo() {
      try {
        const res = await fetch('/regions/test-region/geojson')
        const data = await res.json()
        setGeojson(data)
      } catch (e) {
        console.error('failed to load geojson', e)
      }
    }
    loadGeo()
  }, [])

  function GeoJSONWithHandlers({ data }) {
    const map = useMap()
    useEffect(() => {
      if (!data) return
      try {
        const geoLayer = L.geoJSON(data)
        map.fitBounds(geoLayer.getBounds(), { padding: [20, 20] })
      } catch (e) {
        // ignore
      }
    }, [data, map])

    function onEachFeature(feature, layer) {
      if (feature && feature.properties && feature.properties.name) {
        layer.bindPopup(`<strong>${feature.properties.name}</strong>`)
      }
    }

    return <GeoJSON data={data} style={{color: 'orange', weight: 2, fillOpacity: 0.2}} onEachFeature={onEachFeature} />
  }

  return (
    <div>
      <MapContainer center={[20,0]} zoom={2} style={{height: '500px'}} whenCreated={mapInstance => { mapRef.current = mapInstance }}>
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {regions.map(r => (
          <Marker key={r.id} position={[20 + r.id * 0.1, 0 + r.id * 0.1]}>
            <Popup>{r.text}</Popup>
          </Marker>
        ))}
        {geojson && <GeoJSONWithHandlers data={geojson} />}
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
