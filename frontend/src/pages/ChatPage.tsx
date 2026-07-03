import { useEffect, useRef } from 'react'
import type { User } from '../types'
import { useGeolocation } from '../hooks/useGeolocation'
import { useDiscussions } from '../hooks/useDiscussions'
import { useChat } from '../hooks/useChat'
import { useToast } from '../hooks/useToast'
import { Sidebar } from '../components/chat/Sidebar'
import { Composer } from '../components/chat/Composer'
import { Message } from '../components/chat/Message'
import { ReasoningStepper } from '../components/chat/ReasoningStepper'

const LIVE_STEPS = ['Lecture de votre message', 'Analyse en cours', 'Préparation de la réponse']

/**
 * Orchestrateur mince : compose des hooks à responsabilité unique
 * (discussions / chat / toast / géoloc) et des composants présentationnels.
 */
export function ChatPage({ user }: { user: User }) {
  const coords = useGeolocation()
  const { toast, show } = useToast()
  const discussions = useDiscussions(user.id)
  const chat = useChat(discussions.currentId, coords, discussions.refresh)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [chat.messages, chat.pending])

  const onNew = async () => {
    const notice = await discussions.create()
    show(notice ? `Discussion « ${notice} » archivée.` : null)
  }
  const onReactivate = async (id: string) => {
    const notice = await discussions.reactivate(id)
    show(notice ? `Discussion « ${notice} » archivée.` : null)
  }

  return (
    <div className="chat-layout">
      <Sidebar
        user={user}
        active={discussions.active}
        archived={discussions.archived}
        currentId={discussions.currentId}
        onSelect={discussions.setCurrentId}
        onNew={onNew}
        onReactivate={onReactivate}
      />

      <main className="chat-main">
        <div className="chat-scroll" ref={scrollRef}>
          <div className="chat-column">
            {chat.messages.length === 0 && !chat.pending && (
              <div className="chat-welcome">
                <p className="chat-welcome-hi">Bonjour {user.prenom} 👋</p>
                <p className="chat-welcome-sub">Comment puis-je vous aider aujourd'hui ?</p>
              </div>
            )}

            {chat.messages.map((m, i) => (
              <Message key={i} message={m} pending={chat.pending}
                       onAgeWeight={(age, poids) => chat.send(chat.lastUserText, { age, poids })}
                       onClarify={(intent) => chat.send(chat.lastUserText, { forced_intent: intent })} />
            ))}

            {chat.pending && (
              <div className="msg msg-assistant">
                <div className="msg-avatar" aria-hidden>R</div>
                <div className="msg-body"><ReasoningStepper steps={LIVE_STEPS} live /></div>
              </div>
            )}
          </div>
        </div>

        <div className="chat-composer-wrap">
          <div className="chat-column">
            <Composer onSend={(t) => chat.send(t)} disabled={chat.pending} />
            <p className="chat-disclaimer">
              RUBEN oriente et informe. En cas d'urgence vitale, contactez immédiatement les secours.
            </p>
          </div>
        </div>
      </main>

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  )
}
