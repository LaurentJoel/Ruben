import axios from './axiosInstance'
import type { EtablissementDetail, EtablissementStats } from '../types'

export async function getMyEtablissement(): Promise<EtablissementDetail> {
  const { data } = await axios.get<EtablissementDetail>('/api/etablissements/me')
  return data
}

export async function updateEtablissement(
  patch: Partial<Pick<EtablissementDetail, 'nom' | 'adresse' | 'telephone'>>
): Promise<EtablissementDetail> {
  const { data } = await axios.patch<EtablissementDetail>('/api/etablissements/me', patch)
  return data
}

export async function validateEtablissement(): Promise<void> {
  await axios.post('/api/etablissements/me/validate')
}

export async function rejectEtablissement(): Promise<void> {
  await axios.post('/api/etablissements/me/reject')
}

export async function getStats(): Promise<EtablissementStats> {
  const { data } = await axios.get<EtablissementStats>('/api/etablissements/me/stats')
  return data
}
