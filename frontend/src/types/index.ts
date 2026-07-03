export type Severite = 'critique' | 'eleve' | 'modere' | 'faible'
export type Intent = 'diagnostic' | 'medicament' | 'etablissement' | 'service'
export type Availability = 'disponible' | 'stock_faible' | 'indisponible'

export interface User {
  id: string
  prenom: string
  age: number
  arrondissement: string
  langue_reponse_preferee: string | null
}

export interface DiscussionSummary {
  id: string
  titre: string | null
  statut: 'active' | 'archivee'
  apercu?: string | null
  created_at: string
}

export interface EtablissementItem {
  id: string
  nom: string
  type: string
  arrondissement: string
  distance_km: number | null
  telephone: string | null
  latitude: number
  longitude: number
}

export interface OrientationCard {
  diagnostic: string
  specialite: string
  severite: Severite
  etablissement: EtablissementItem | null
  avertissement: string
}

export interface MedicamentItem {
  etablissement: string
  arrondissement: string
  disponibilite: Availability
  date_maj: string
  latitude: number
  longitude: number
}

export type MessageKind =
  | 'text' | 'clarify' | 'ask_age_weight'
  | 'orientation' | 'medicaments' | 'etablissements' | 'services'

export interface ChatResponse {
  kind: MessageKind
  intention?: Intent
  reasoning: string[]
  text?: string | null
  orientation?: OrientationCard | null
  medicaments?: MedicamentItem[] | null
  etablissements?: EtablissementItem[] | null
  services?: EtablissementItem[] | null
  degraded_notice?: string | null
}

// A rendered message in the transcript
export interface ChatMessage {
  role: 'user' | 'assistant'
  kind: MessageKind
  content: any
  reasoning?: string[]
  degraded_notice?: string | null
}
