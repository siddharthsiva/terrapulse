import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'

// Provide a minimal global L.geoJSON shim used by MapView
global.L = {
  geoJSON: (data) => ({ getBounds: () => [[0, 0], [0, 0]] }),
}

// Mock react-leaflet to avoid ESM transform issues in Jest environment
jest.mock('react-leaflet', () => {
  const React = require('react')
  return {
    MapContainer: ({ children }) => React.createElement('div', null, children),
    TileLayer: () => React.createElement('div', null),
    Marker: ({ children }) => React.createElement('div', null, children),
    Popup: ({ children }) => React.createElement('div', null, children),
    GeoJSON: ({ children }) => React.createElement('div', null, children),
    useMap: () => ({ fitBounds: () => {} }),
    useMapEvent: () => {},
  }
})

// mock fetch
beforeEach(() => {
  global.fetch = jest.fn((url) => {
    if (url.endsWith('/regions/test-region')) {
      return Promise.resolve({ json: () => Promise.resolve({ recent: ['a', 'b'] }) })
    }
    if (url.endsWith('/regions/test-region/geojson')) {
      return Promise.resolve({ json: () => Promise.resolve({ type: 'FeatureCollection', features: [] }) })
    }
    return Promise.resolve({ json: () => Promise.resolve({}) })
  })
})

afterEach(() => {
  global.fetch.mockRestore()
})

// import after mocks
const MapView = require('../MapView').default

test('loads recent ingest and geojson', async () => {
  render(React.createElement(MapView))
  await waitFor(() => expect(global.fetch).toHaveBeenCalled())
  // ensure recent items list is rendered
  expect(screen.getByText('Recent Ingest')).toBeInTheDocument()
})
