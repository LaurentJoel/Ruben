import { useState } from 'react'
import type { Intent } from '../../types'

export function AgeWeightForm({ onSubmit, disabled }: {
  onSubmit: (age: number, poids: number) => void
  disabled?: boolean
}) {
  const [age, setAge] = useState('')
  const [poids, setPoids] = useState('')
  const valid = age !== '' && poids !== '' && Number(age) >= 0 && Number(poids) > 0

  return (
    <form className="inline-form" onSubmit={(e) => { e.preventDefault(); if (valid) onSubmit(Number(age), Number(poids)) }}>
      <div className="inline-fields">
        <label className="inline-field">
          <span>Âge de la personne</span>
          <input type="number" min={0} max={120} value={age} onChange={(e) => setAge(e.target.value)}
                 placeholder="ex. 4" />
        </label>
        <label className="inline-field">
          <span>Poids approximatif (kg)</span>
          <input type="number" min={0} max={400} value={poids} onChange={(e) => setPoids(e.target.value)}
                 placeholder="ex. 16" />
        </label>
      </div>
      <button type="submit" className="btn btn-primary" disabled={!valid || disabled}>Continuer</button>
    </form>
  )
}

const CHOICES: { intent: Intent; label: string }[] = [
  { intent: 'diagnostic', label: 'Obtenir un diagnostic' },
  { intent: 'medicament', label: 'Chercher un médicament' },
  { intent: 'etablissement', label: 'Trouver un établissement' },
  { intent: 'service', label: 'Trouver un service' },
]

export function ClarifyChoices({ onPick, disabled }: {
  onPick: (intent: Intent) => void
  disabled?: boolean
}) {
  return (
    <div className="clarify-choices">
      {CHOICES.map((c) => (
        <button key={c.intent} className="clarify-choice" disabled={disabled} onClick={() => onPick(c.intent)}>
          {c.label}
        </button>
      ))}
    </div>
  )
}
