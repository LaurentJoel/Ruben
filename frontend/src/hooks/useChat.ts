import { useCallback, useEffect, useState } from 'react'
import type { ChatMessage, ChatResponse, Intent } from '../types'
import type { Coords } from './useGeolocation'
import { useApi } from '../api/context'

interface SendExtra { forced_intent?: Intent; age?: number; poids?: number }

/** Responsabilité unique : le transcript d'une discussion et l'envoi de messages. */
export function useChat(discussionId: string | null, coords: Coords | null, onSent?: () => void) {
  const api = useApi()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [pending, setPending] = useState(false)
  const [lastUserText, setLastUserText] = useState('')

  useEffect(() => {
    if (!discussionId) return
    api.discussions.get(discussionId).then((d) => setMessages((d.conversation || []).map(fromStored)))
  }, [api, discussionId])

  const send = useCallback(async (text: string, extra?: SendExtra) => {
    if (!discussionId) return
    const isFollowUp = Boolean(extra?.age || extra?.forced_intent)
    if (!isFollowUp) {
      setMessages((m) => [...m, { role: 'user', kind: 'text', content: text }])
    }
    setLastUserText(text)
    setPending(true)
    try {
      const res = await api.chat.sendMessage({
        discussion_id: discussionId,
        message: text,
        latitude: coords?.latitude ?? null,
        longitude: coords?.longitude ?? null,
        forced_intent: extra?.forced_intent ?? null,
        age_sujet: extra?.age ?? null,
        poids_sujet_kg: extra?.poids ?? null,
      })
      setMessages((m) => [...m, toAssistant(res)])
      onSent?.()
    } catch {
      setMessages((m) => [...m, {
        role: 'assistant', kind: 'text',
        content: "Le service est momentanément indisponible. Réessayez dans quelques instants.",
      }])
    } finally {
      setPending(false)
    }
  }, [api, discussionId, coords, onSent])

  return { messages, pending, lastUserText, send }
}

function toAssistant(res: ChatResponse): ChatMessage {
  return {
    role: 'assistant',
    kind: res.kind,
    reasoning: res.reasoning,
    degraded_notice: res.degraded_notice ?? null,
    content:
      res.kind === 'orientation' ? res.orientation
      : res.kind === 'medicaments' ? res.medicaments
      : res.kind === 'etablissements' ? res.etablissements
      : res.kind === 'services' ? res.services
      : res.text,
  }
}

function fromStored(msg: any): ChatMessage {
  return {
    role: msg.role,
    kind: msg.kind || 'text',
    content: msg.content,
    reasoning: msg.reasoning,
    degraded_notice: msg.degraded_notice,
  }
}
