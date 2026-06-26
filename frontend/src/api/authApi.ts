import axios from './axiosInstance'
import type { LoginResponse } from '../types'

export async function login(email: string, password: string): Promise<LoginResponse> {
  const { data } = await axios.post<LoginResponse>('/api/auth/login', { email, password })
  localStorage.setItem('access_token', data.access_token)
  return data
}

export async function changePassword(oldPassword: string, newPassword: string): Promise<void> {
  await axios.post('/api/auth/change-password', {
    old_password: oldPassword,
    new_password: newPassword,
  })
}

export function logout(): void {
  localStorage.removeItem('access_token')
}
