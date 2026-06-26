import axios from './axiosInstance'
import type {
  DiagnosticStartRequest,
  DiagnosticStartResponse,
  DiagnosticAnswerRequest,
  DiagnosticAnswerResponse,
} from '../types'

export async function startDiagnostic(req: DiagnosticStartRequest): Promise<DiagnosticStartResponse> {
  const { data } = await axios.post<DiagnosticStartResponse>('/api/diagnostic/start', req)
  return data
}

export async function submitAnswers(req: DiagnosticAnswerRequest): Promise<DiagnosticAnswerResponse> {
  const { data } = await axios.post<DiagnosticAnswerResponse>('/api/diagnostic/answer', req)
  return data
}
