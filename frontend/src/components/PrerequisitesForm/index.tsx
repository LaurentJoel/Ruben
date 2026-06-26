import { useState } from 'react'
import type { TrancheAge, Sexe } from '../../types'
import { useGeolocation } from '../../hooks/useGeolocation'

interface Props {
  onSubmit: (data: { tranche_age: TrancheAge; sexe: Sexe; latitude: number; longitude: number }) => void
}

const TRANCHES: TrancheAge[] = ['0-17', '18-24', '25-34', '35-44', '45-54', '55+']

export function PrerequisitesForm({ onSubmit }: Props) {
  const [trancheAge, setTrancheAge] = useState<TrancheAge | ''>('')
  const [sexe, setSexe] = useState<Sexe | ''>('')
  const [manualLoc, setManualLoc] = useState('')
  const { coords, error: geoError, isLoading: geoLoading } = useGeolocation()

  const canSubmit = trancheAge !== '' && sexe !== '' && (coords !== null || manualLoc.trim() !== '')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!canSubmit || trancheAge === '' || sexe === '') return

    let lat = coords?.latitude ?? 0
    let lon = coords?.longitude ?? 0

    if (!coords && manualLoc.trim()) {
      // Try to parse "lat,lon" format from manual input
      const parts = manualLoc.split(',').map((s) => parseFloat(s.trim()))
      if (parts.length === 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
        lat = parts[0]
        lon = parts[1]
      }
    }

    onSubmit({ tranche_age: trancheAge, sexe, latitude: lat, longitude: lon })
  }

  return (
    <form onSubmit={handleSubmit} className="prerequisites-form">
      <h2>Informations préalables</h2>

      <div className="field-group">
        <label>Tranche d'âge</label>
        <select value={trancheAge} onChange={(e) => setTrancheAge(e.target.value as TrancheAge)} required>
          <option value="">-- Sélectionnez --</option>
          {TRANCHES.map((t) => (
            <option key={t} value={t}>{t} ans</option>
          ))}
        </select>
      </div>

      <div className="field-group">
        <label>Sexe</label>
        <div className="radio-group">
          <label>
            <input type="radio" name="sexe" value="masculin" checked={sexe === 'masculin'} onChange={() => setSexe('masculin')} />
            Masculin
          </label>
          <label>
            <input type="radio" name="sexe" value="feminin" checked={sexe === 'feminin'} onChange={() => setSexe('feminin')} />
            Féminin
          </label>
        </div>
      </div>

      <div className="field-group">
        <label>Localisation</label>
        {geoLoading && <p>Récupération de votre position...</p>}
        {coords && <p className="geo-success">Position détectée automatiquement</p>}
        {(geoError || (!geoLoading && !coords)) && (
          <div>
            <p className="geo-error">{geoError ?? 'Localisation non disponible'}</p>
            <input
              type="text"
              placeholder="Latitude, Longitude (ex: 14.6928, -17.4467)"
              value={manualLoc}
              onChange={(e) => setManualLoc(e.target.value)}
            />
          </div>
        )}
      </div>

      <button type="submit" disabled={!canSubmit}>
        Continuer
      </button>
    </form>
  )
}
