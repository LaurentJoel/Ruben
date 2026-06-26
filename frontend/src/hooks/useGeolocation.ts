import { useState, useEffect } from 'react'

interface Coords {
  latitude: number
  longitude: number
}

interface GeolocationState {
  coords: Coords | null
  error: string | null
  isLoading: boolean
}

export function useGeolocation(): GeolocationState {
  const [state, setState] = useState<GeolocationState>({
    coords: null,
    error: null,
    isLoading: true,
  })

  useEffect(() => {
    if (!navigator.geolocation) {
      setState({ coords: null, error: 'Géolocalisation non supportée', isLoading: false })
      return
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setState({
          coords: {
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
          },
          error: null,
          isLoading: false,
        })
      },
      () => {
        setState({ coords: null, error: 'Géolocalisation refusée', isLoading: false })
      }
    )
  }, [])

  return state
}
