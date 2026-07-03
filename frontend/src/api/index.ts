import client from './client'
import type { User, DiscussionSummary, ChatResponse } from '../types'

// ---- Session ----
export async function createUser(prenom: string, age: number, arrondissement: string): Promise<User> {
  const { data } = await client.post<User>('/session/user', { prenom, age, arrondissement })
  return data
}
export async function getUser(id: string): Promise<User> {
  const { data } = await client.get<User>(`/session/user/${id}`)
  return data
}
export async function setLangue(userId: string, langue: string | null) {
  await client.patch(`/session/user/${userId}/langue`, null, { params: { langue } })
}

// ---- Discussions ----
export async function listDiscussions(userId: string, statut: 'active' | 'archivee' = 'active') {
  const { data } = await client.get<DiscussionSummary[]>('/discussions', { params: { user_id: userId, statut } })
  return data
}
export async function createDiscussion(userId: string) {
  const { data } = await client.post('/discussions', null, { params: { user_id: userId } })
  return data as { id: string; titre: string | null; statut: string; created_at: string; archived_notice: string | null }
}
export async function getDiscussion(id: string) {
  const { data } = await client.get(`/discussions/${id}`)
  return data as { id: string; titre: string | null; statut: string; conversation: any[]; created_at: string }
}
export async function reactivateDiscussion(id: string, userId: string) {
  const { data } = await client.post(`/discussions/${id}/reactivate`, null, { params: { user_id: userId } })
  return data as { archived_notice: string | null }
}

// ---- Chat ----
export interface ChatPayload {
  discussion_id: string
  message: string
  latitude?: number | null
  longitude?: number | null
  age_sujet?: number | null
  poids_sujet_kg?: number | null
  forced_intent?: string | null
}
export async function sendMessage(payload: ChatPayload): Promise<ChatResponse> {
  const { data } = await client.post<ChatResponse>('/chat/message', payload)
  return data
}

// ---- Auth ----
export async function login(email: string, password: string) {
  const { data } = await client.post('/auth/login', { email, password })
  localStorage.setItem('ruben_token', data.access_token)
  return data as { role: 'ets' | 'super_admin'; must_change_password: boolean; etablissement_id: string | null }
}
export function logout() { localStorage.removeItem('ruben_token') }

// ---- ETS ----
export const ets = {
  me: () => client.get('/ets/me').then((r) => r.data),
  update: (patch: any) => client.patch('/ets/me', patch).then((r) => r.data),
  validate: () => client.post('/ets/me/validate').then((r) => r.data),
  stocks: () => client.get('/ets/me/stocks').then((r) => r.data),
  upsertStock: (line: any) => client.put('/ets/me/stocks', line).then((r) => r.data),
  kpis: () => client.get('/ets/me/kpis').then((r) => r.data),
}

// ---- Admin ----
export const admin = {
  overview: () => client.get('/admin/overview').then((r) => r.data),
  etablissements: (statut?: string) => client.get('/admin/etablissements', { params: { statut } }).then((r) => r.data),
  refuse: (id: string, motif: string) => client.post(`/admin/etablissements/${id}/refuse`, { motif }).then((r) => r.data),
  surveillance: () => client.get('/admin/surveillance').then((r) => r.data),

  // Base de connaissance (RAG)
  datasets: () => client.get('/admin/datasets').then((r) => r.data),
  uploadDataset: (file: File, langue = 'fr') => {
    const form = new FormData()
    form.append('file', file)
    form.append('langue', langue)
    return client.post('/admin/datasets', form).then((r) => r.data)
  },
  validateDataset: (id: string) => client.post(`/admin/datasets/${id}/valider`).then((r) => r.data),
  rejectDataset: (id: string) => client.post(`/admin/datasets/${id}/rejeter`).then((r) => r.data),
  knowledgeVersion: () => client.get('/admin/knowledge/version').then((r) => r.data),
}
