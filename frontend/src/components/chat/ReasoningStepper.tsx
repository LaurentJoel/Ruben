import { useEffect, useState } from 'react'

/**
 * Signature element : rend visible et rassurant le pipeline cloud invisible.
 * En cours de traitement (live), les étapes s'illuminent l'une après l'autre.
 * Une fois la réponse arrivée (live=false), il se réduit en une trace discrète.
 */
export function ReasoningStepper({ steps, live }: { steps: string[]; live: boolean }) {
  const [active, setActive] = useState(0)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!live) return
    setActive(0)
    const timer = setInterval(() => {
      setActive((a) => (a + 1) % Math.max(steps.length, 1))
    }, 900)
    return () => clearInterval(timer)
  }, [live, steps.length])

  if (!steps.length) return null

  if (live) {
    return (
      <div className="reasoning reasoning-live" role="status" aria-live="polite">
        <div className="reasoning-rail">
          {steps.map((s, i) => (
            <div key={i} className={`reasoning-step ${i === active ? 'is-active' : ''}`}>
              <span className="reasoning-dot" />
              <span className="reasoning-label">{s}</span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <button className="reasoning-trace" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
      <span className="reasoning-trace-title">
        <span className="reasoning-check">✓</span> Raisonnement de RUBEN
        <span className="reasoning-chevron">{open ? '▾' : '▸'}</span>
      </span>
      {open && (
        <ol className="reasoning-trace-list">
          {steps.map((s, i) => <li key={i}>{s}</li>)}
        </ol>
      )}
    </button>
  )
}
