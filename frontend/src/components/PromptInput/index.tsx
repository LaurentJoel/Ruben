import { useState } from 'react'

interface Props {
  onSubmit: (prompt: string) => void
  isLoading: boolean
  disabled?: boolean
}

export function PromptInput({ onSubmit, isLoading, disabled = false }: Props) {
  const [prompt, setPrompt] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = prompt.trim()
    if (trimmed.length >= 10 && trimmed.length <= 2000) {
      onSubmit(trimmed)
    }
  }

  const isValid = prompt.trim().length >= 10 && prompt.trim().length <= 2000

  return (
    <form onSubmit={handleSubmit} className="prompt-form">
      <h2>Décrivez vos symptômes</h2>
      <textarea
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="Décrivez vos symptômes en détail (ex: J'ai des douleurs thoraciques depuis 2 heures...)"
        rows={5}
        disabled={disabled || isLoading}
        maxLength={2000}
      />
      <div className="char-count">{prompt.length}/2000 caractères</div>
      <button type="submit" disabled={!isValid || disabled || isLoading}>
        {isLoading ? 'Analyse en cours...' : 'Analyser mes symptômes'}
      </button>
    </form>
  )
}
