import { useState } from 'react'
import type {
  TrancheAge,
  Sexe,
  ClarificationQuestion,
  DiagnosticAnswerResponse,
} from '../types'
import { startDiagnostic, submitAnswers } from '../api/diagnosticApi'

type Step = 'prerequisites' | 'prompt' | 'clarification' | 'result'

interface Prerequisites {
  tranche_age: TrancheAge
  sexe: Sexe
  latitude: number
  longitude: number
}

export function useDiagnostic() {
  const [step, setStep] = useState<Step>('prerequisites')
  const [prerequisites, setPrerequisites] = useState<Prerequisites | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [questions, setQuestions] = useState<ClarificationQuestion[]>([])
  const [result, setResult] = useState<DiagnosticAnswerResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submitPrerequisites = (prereqs: Prerequisites) => {
    setPrerequisites(prereqs)
    setStep('prompt')
  }

  const submitPrompt = async (prompt: string) => {
    if (!prerequisites) return
    setIsLoading(true)
    setError(null)
    try {
      const res = await startDiagnostic({ prompt, ...prerequisites })
      setSessionId(res.session_id)
      setQuestions(res.questions)
      setStep('clarification')
    } catch (err: unknown) {
      setError(getErrorMessage(err))
    } finally {
      setIsLoading(false)
    }
  }

  const submitClarification = async (reponses: Record<string, string | string[]>) => {
    if (!sessionId) return
    setIsLoading(true)
    setError(null)
    try {
      const res = await submitAnswers({ session_id: sessionId, reponses })
      setResult(res)
      setStep('result')
    } catch (err: unknown) {
      setError(getErrorMessage(err))
    } finally {
      setIsLoading(false)
    }
  }

  const reset = () => {
    setStep('prerequisites')
    setPrerequisites(null)
    setSessionId(null)
    setQuestions([])
    setResult(null)
    setError(null)
  }

  return {
    step,
    prerequisites,
    sessionId,
    questions,
    result,
    isLoading,
    error,
    submitPrerequisites,
    submitPrompt,
    submitClarification,
    reset,
  }
}

function getErrorMessage(err: unknown): string {
  if (err && typeof err === 'object' && 'response' in err) {
    const res = (err as { response?: { data?: { detail?: string } } }).response
    return res?.data?.detail ?? 'Une erreur est survenue'
  }
  return 'Une erreur est survenue'
}
