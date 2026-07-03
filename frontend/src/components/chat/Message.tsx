import type { ChatMessage, Intent } from '../../types'
import { ReasoningStepper } from './ReasoningStepper'
import { messageRenderers } from './messageRegistry'

interface Props {
  message: ChatMessage
  onAgeWeight?: (age: number, poids: number) => void
  onClarify?: (intent: Intent) => void
  pending?: boolean
}

export function Message({ message, onAgeWeight, onClarify, pending }: Props) {
  if (message.role === 'user') {
    return (
      <div className="msg msg-user">
        <div className="bubble bubble-user">{message.content}</div>
      </div>
    )
  }

  const Renderer = messageRenderers[message.kind] ?? messageRenderers.text

  return (
    <div className="msg msg-assistant">
      <div className="msg-avatar" aria-hidden>R</div>
      <div className="msg-body">
        {message.reasoning && message.reasoning.length > 0 && (
          <ReasoningStepper steps={message.reasoning} live={false} />
        )}
        {message.degraded_notice && <div className="degraded-notice">{message.degraded_notice}</div>}
        <Renderer message={message} pending={pending} onAgeWeight={onAgeWeight} onClarify={onClarify} />
      </div>
    </div>
  )
}
