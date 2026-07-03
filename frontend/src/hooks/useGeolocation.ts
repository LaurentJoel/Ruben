import { useEffect, useState } from 'react'

export interface Coords { latitude: number; longitude: number }

export function useGeolocation() {
  const [coords, setCoords] = useState<Coords | null>(null)

  useEffect(() => {
    if (!navigator.geolocation) return
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
      () => setCoords(null),
      { timeout: 8000 }
    )
  }, [])

  return coords
}
