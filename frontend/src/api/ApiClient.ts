import type { AxiosInstance } from 'axios'
import defaultHttp from './client'
import type { User, DiscussionSummary, ChatResponse } from '../types'

export interface ChatPayload {
  discussion_id: string
  message: string
  latitude?: number | null
  longitude?: number | null
  age_sujet?: number | null
  poids_sujet_kg?: number | null
  forced_intent?: string | null
}

export interface DiscussionDetail {
  id: string
  titre: string | null
  statut: string
  conversation: any[]
  created_at: string
}

export interface CreatedDiscussion {
  id: string
  titre: string | null
  statut: string
  created_at: string
  archived_notice: string | null
}

export interface LoginResult {
  role: 'ets' | 'super_admin'
  must_change_password: boolean
  etablissement_id: string | null
}

/**
 * Port de transport. Les composants dépendent de CETTE interface (via useApi),
 * jamais d'axios. On peut donc injecter un client HTTP réel, un mock de test,
 * ou une future implémentation (websocket, offline…) sans toucher l'UI.
 */
export interface ApiClient {
  session: {
    createUser(prenom: string, age: number, arrondissement: string): Promise<User>
    getUser(id: string): Promise<User>
    setLangue(userId: string, langue: string | null): Promise<void>
  }
  discussions: {
    list(userId: string, statut?: 'active' | 'archivee'): Promise<DiscussionSummary[]>
    create(userId: string): Promise<CreatedDiscussion>
    get(id: string): Promise<DiscussionDetail>
    reactivate(id: string, userId: string): Promise<{ archived_notice: string | null }>
  }
  chat: {
    sendMessage(payload: ChatPayload): Promise<ChatResponse>
  }
  auth: {
    login(email: string, password: string): Promise<LoginResult>
    logout(): void
  }
  ets: {
    me(): Promise<any>
    update(patch: any): Promise<any>
    validate(): Promise<any>
    stocks(): Promise<any[]>
    upsertStock(line: any): Promise<any>
    kpis(): Promise<any>
  }
  admin: {
    overview(): Promise<any>
    etablissements(statut?: string): Promise<any[]>
    refuse(id: string, motif: string): Promise<any>
    surveillance(): Promise<any>
  }
}

/** Implémentation HTTP concrète (adaptateur). */
export function createHttpApiClient(http: AxiosInstance = defaultHttp): ApiClient {
  return {
    session: {
      createUser: (prenom, age, arrondissement) =>
        http.post('/session/user', { prenom, age, arrondissement }).then((r) => r.data),
      getUser: (id) => http.get(`/session/user/${id}`).then((r) => r.data),
      setLangue: (userId, langue) =>
        http.patch(`/session/user/${userId}/langue`, null, { params: { langue } }).then(() => undefined),
    },
    discussions: {
      list: (userId, statut = 'active') =>
        http.get('/discussions', { params: { user_id: userId, statut } }).then((r) => r.data),
      create: (userId) =>
        http.post('/discussions', null, { params: { user_id: userId } }).then((r) => r.data),
      get: (id) => http.get(`/discussions/${id}`).then((r) => r.data),
      reactivate: (id, userId) =>
        http.post(`/discussions/${id}/reactivate`, null, { params: { user_id: userId } }).then((r) => r.data),
    },
    chat: {
      sendMessage: (payload) => http.post('/chat/message', payload).then((r) => r.data),
    },
    auth: {
      login: (email, password) =>
        http.post('/auth/login', { email, password }).then((r) => {
          localStorage.setItem('ruben_token', r.data.access_token)
          return r.data
        }),
      logout: () => localStorage.removeItem('ruben_token'),
    },
    ets: {
      me: () => http.get('/ets/me').then((r) => r.data),
      update: (patch) => http.patch('/ets/me', patch).then((r) => r.data),
      validate: () => http.post('/ets/me/validate').then((r) => r.data),
      stocks: () => http.get('/ets/me/stocks').then((r) => r.data),
      upsertStock: (line) => http.put('/ets/me/stocks', line).then((r) => r.data),
      kpis: () => http.get('/ets/me/kpis').then((r) => r.data),
    },
    admin: {
      overview: () => http.get('/admin/overview').then((r) => r.data),
      etablissements: (statut) => http.get('/admin/etablissements', { params: { statut } }).then((r) => r.data),
      refuse: (id, motif) => http.post(`/admin/etablissements/${id}/refuse`, { motif }).then((r) => r.data),
      surveillance: () => http.get('/admin/surveillance').then((r) => r.data),
    },
  }
}
