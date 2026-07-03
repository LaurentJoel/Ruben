import { useCallback, useEffect, useState } from 'react'
import type { DiscussionSummary } from '../types'
import { useApi } from '../api/context'

/** Responsabilité unique : la liste des discussions (actives + archives) et sa navigation. */
export function useDiscussions(userId: string) {
  const api = useApi()
  const [active, setActive] = useState<DiscussionSummary[]>([])
  const [archived, setArchived] = useState<DiscussionSummary[]>([])
  const [currentId, setCurrentId] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    const [a, arch] = await Promise.all([
      api.discussions.list(userId, 'active'),
      api.discussions.list(userId, 'archivee'),
    ])
    setActive(a); setArchived(arch)
    return a
  }, [api, userId])

  useEffect(() => {
    (async () => {
      const a = await refresh()
      if (a.length === 0) {
        const created = await api.discussions.create(userId)
        await refresh()
        setCurrentId(created.id)
      } else {
        setCurrentId(a[0].id)
      }
    })()
  }, [refresh, api, userId])

  const create = useCallback(async (): Promise<string | null> => {
    const created = await api.discussions.create(userId)
    await refresh()
    setCurrentId(created.id)
    return created.archived_notice
  }, [api, userId, refresh])

  const reactivate = useCallback(async (id: string): Promise<string | null> => {
    const res = await api.discussions.reactivate(id, userId)
    await refresh()
    setCurrentId(id)
    return res.archived_notice
  }, [api, userId, refresh])

  return { active, archived, currentId, setCurrentId, refresh, create, reactivate }
}
