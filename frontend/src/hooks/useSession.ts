import { useCallback, useEffect, useState } from 'react'
import type { User } from '../types'
import { useApi } from '../api/context'

const KEY = 'ruben_user_id'

export function useSession() {
  const api = useApi()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const id = localStorage.getItem(KEY)
    if (!id) { setLoading(false); return }
    api.session.getUser(id)
      .then(setUser)
      .catch(() => localStorage.removeItem(KEY))
      .finally(() => setLoading(false))
  }, [api])

  const save = useCallback((u: User) => {
    localStorage.setItem(KEY, u.id)
    setUser(u)
  }, [])

  const clear = useCallback(() => {
    localStorage.removeItem(KEY)
    setUser(null)
  }, [])

  return { user, loading, save, clear }
}
