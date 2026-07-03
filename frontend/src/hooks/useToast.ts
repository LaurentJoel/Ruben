import { useCallback, useState } from 'react'

/** Responsabilité unique : gérer un message éphémère. */
export function useToast(duration = 4500) {
  const [toast, setToast] = useState<string | null>(null)

  const show = useCallback((msg: string | null) => {
    if (!msg) return
    setToast(msg)
    setTimeout(() => setToast(null), duration)
  }, [duration])

  return { toast, show }
}
