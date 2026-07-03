import type { ComponentType } from 'react'
import type { ChatMessage, Intent, MessageKind } from '../../types'
import { OrientationCard } from './OrientationCard'
import { MedicamentList, EtablissementList } from './ResultCards'
import { AgeWeightForm, ClarifyChoices } from './Inline'

/** Ce que chaque renderer reçoit — découplé du composant Message. */
export interface RendererProps {
  message: ChatMessage
  pending?: boolean
  onAgeWeight?: (age: number, poids: number) => void
  onClarify?: (intent: Intent) => void
}

type Renderer = ComponentType<RendererProps>

const TextBubble: Renderer = ({ message }) => (
  <div className="bubble bubble-assistant">{message.content}</div>
)

const AskAgeWeight: Renderer = ({ message, onAgeWeight, pending }) => (
  <div className="bubble bubble-assistant">
    <p>{message.content}</p>
    {onAgeWeight && <AgeWeightForm onSubmit={onAgeWeight} disabled={pending} />}
  </div>
)

const Clarify: Renderer = ({ message, onClarify, pending }) => (
  <div className="bubble bubble-assistant">
    <p>{message.content}</p>
    {onClarify && <ClarifyChoices onPick={onClarify} disabled={pending} />}
  </div>
)

/**
 * Registre kind → renderer. Ajouter un type de message = ajouter une entrée ici,
 * sans jamais modifier le composant Message.
 */
export const messageRenderers: Record<MessageKind, Renderer> = {
  text: TextBubble,
  ask_age_weight: AskAgeWeight,
  clarify: Clarify,
  orientation: ({ message }) => <OrientationCard card={message.content} />,
  medicaments: ({ message }) => <MedicamentList items={message.content} />,
  etablissements: ({ message }) => <EtablissementList items={message.content} />,
  services: ({ message }) => <EtablissementList items={message.content} />,
}
