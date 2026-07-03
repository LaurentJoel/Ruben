import { useState } from 'react'

const HINTS = [
  "J'ai de la fièvre et mal à la tête",
  'Où trouver du paracétamol ?',
  "L'hôpital le plus proche",
  'Un service de pédiatrie',
]

export function Composer({ onSend, disabled }: {
  onSend: (text: string) => void
  disabled?: boolean
}) {
  const [value, setValue] = useState('')

  const submit = () => {
    const t = value.trim()
    if (t.length === 0 || disabled) return
    onSend(t)
    setValue('')
  }

  return (
    <div className="composer">
      <div className="composer-hints">
        {HINTS.map((h) => (
          <button key={h} className="composer-hint" disabled={disabled}
                  onClick={() => onSend(h)}>{h}</button>
        ))}
      </div>
      <div className="composer-bar">
        <textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() } }}
          placeholder="Décrivez vos symptômes ou posez votre question…"
          rows={1}
          disabled={disabled}
        />
        <button className="composer-send" onClick={submit} disabled={disabled || value.trim() === ''}
                aria-label="Envoyer">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path d="M4 12l16-8-6 8 6 8-16-8z" fill="currentColor" />
          </svg>
        </button>
      </div>
    </div>
  )
}
