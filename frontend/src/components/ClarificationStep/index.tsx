import { useState } from 'react'
import type { ClarificationQuestion } from '../../types'

interface Props {
  questions: ClarificationQuestion[]
  onSubmit: (reponses: Record<string, string | string[]>) => void
  isLoading: boolean
}

export function ClarificationStep({ questions, onSubmit, isLoading }: Props) {
  const [answers, setAnswers] = useState<Record<string, string | string[]>>({})

  const setRadio = (id: string, value: string) => {
    setAnswers((prev) => ({ ...prev, [id]: value }))
  }

  const toggleCheckbox = (id: string, value: string) => {
    setAnswers((prev) => {
      const current = (prev[id] as string[] | undefined) ?? []
      const updated = current.includes(value)
        ? current.filter((v) => v !== value)
        : [...current, value]
      return { ...prev, [id]: updated }
    })
  }

  const allAnswered = questions.every((q) => {
    const ans = answers[q.id]
    if (q.type === 'radio') return typeof ans === 'string' && ans !== ''
    return Array.isArray(ans) && ans.length > 0
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (allAnswered) onSubmit(answers)
  }

  return (
    <form onSubmit={handleSubmit} className="clarification-form">
      <h2>Questions de clarification</h2>
      {questions.map((q) => (
        <div key={q.id} className="question-block">
          <p className="question-text">{q.texte}</p>
          {q.type === 'radio' ? (
            <div className="options">
              {q.options.map((opt) => (
                <label key={opt} className="option-label">
                  <input
                    type="radio"
                    name={q.id}
                    value={opt}
                    checked={answers[q.id] === opt}
                    onChange={() => setRadio(q.id, opt)}
                  />
                  {opt}
                </label>
              ))}
            </div>
          ) : (
            <div className="options">
              {q.options.map((opt) => (
                <label key={opt} className="option-label">
                  <input
                    type="checkbox"
                    value={opt}
                    checked={((answers[q.id] as string[]) ?? []).includes(opt)}
                    onChange={() => toggleCheckbox(q.id, opt)}
                  />
                  {opt}
                </label>
              ))}
            </div>
          )}
        </div>
      ))}
      <button type="submit" disabled={!allAnswered || isLoading}>
        {isLoading ? 'Diagnostic en cours...' : 'Obtenir mon diagnostic'}
      </button>
    </form>
  )
}
