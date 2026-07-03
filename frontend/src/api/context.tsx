import { createContext, useContext, type ReactNode } from 'react'
import { type ApiClient, createHttpApiClient } from './ApiClient'

const ApiContext = createContext<ApiClient | null>(null)

/**
 * Fournit l'implémentation de l'ApiClient à tout l'arbre React.
 * En test/storybook, passez `client={mockApi}` pour injecter un faux.
 */
export function ApiProvider({ children, client }: { children: ReactNode; client?: ApiClient }) {
  const value = client ?? createHttpApiClient()
  return <ApiContext.Provider value={value}>{children}</ApiContext.Provider>
}

export function useApi(): ApiClient {
  const ctx = useContext(ApiContext)
  if (!ctx) throw new Error('useApi doit être utilisé dans un <ApiProvider>')
  return ctx
}
