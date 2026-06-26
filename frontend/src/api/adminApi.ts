import axios from './axiosInstance'
import type { AdminStats } from '../types'

interface RequeteFilters {
  date_debut?: string
  date_fin?: string
  type_etablissement?: string
}

export async function getAdminStats(): Promise<AdminStats> {
  const { data } = await axios.get<AdminStats>('/api/admin/stats')
  return data
}

export async function getRequetes(filters: RequeteFilters = {}) {
  const { data } = await axios.get('/api/admin/requetes', { params: filters })
  return data
}

export async function exportCsv(filters: RequeteFilters = {}): Promise<Blob> {
  const { data } = await axios.get('/api/admin/export/csv', {
    params: filters,
    responseType: 'blob',
  })
  return data
}

export async function exportPdf(filters: RequeteFilters = {}): Promise<Blob> {
  const { data } = await axios.get('/api/admin/export/pdf', {
    params: filters,
    responseType: 'blob',
  })
  return data
}
