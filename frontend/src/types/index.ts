export type TrancheAge = '0-17' | '18-24' | '25-34' | '35-44' | '45-54' | '55+'
export type Sexe = 'masculin' | 'feminin'
export type Severite = 'critique' | 'eleve' | 'modere' | 'faible'

export interface ClarificationQuestion {
  id: string
  texte: string
  type: 'radio' | 'checkbox'
  options: string[]
}

export interface DiagnosticStartRequest {
  prompt: string
  tranche_age: TrancheAge
  sexe: Sexe
  latitude: number
  longitude: number
}

export interface DiagnosticStartResponse {
  session_id: string
  questions: ClarificationQuestion[]
}

export interface DiagnosticAnswerRequest {
  session_id: string
  reponses: Record<string, string | string[]>
}

export interface EtablissementResult {
  id: string
  nom: string
  distance_km: number
  adresse: string
  telephone: string | null
  score: number
}

export interface DiagnosticAnswerResponse {
  diagnostic: string
  specialite: string
  severite: Severite
  explication: string
  medicaments: string[]
  etablissements: EtablissementResult[]
}

export interface LoginResponse {
  access_token: string
  token_type: string
  must_change_password: boolean
}

export interface ServiceDetail {
  id: string
  nom: string
  disponible: boolean
}

export interface WeeklyCount {
  semaine: string
  count: number
}

export interface EtablissementDetail {
  id: string
  nom: string
  type: string
  adresse: string
  latitude: number
  longitude: number
  telephone: string | null
  services: ServiceDetail[]
  horaires: Record<string, unknown>
  statut: string
}

export interface EtablissementStats {
  total_recommandations: number
  par_service: Record<string, number>
  par_tranche_age: Record<string, number>
  evolution_hebdomadaire: WeeklyCount[]
}

export interface ServiceCount {
  service: string
  count: number
}

export interface SymptomeDemographie {
  symptome: string
  tranche_age: string
  sexe: string
  count: number
}

export interface AdminStats {
  total_requetes: number
  utilisateurs_uniques: number
  services_plus_recommandes: ServiceCount[]
  symptomes_par_demographie: SymptomeDemographie[]
}
