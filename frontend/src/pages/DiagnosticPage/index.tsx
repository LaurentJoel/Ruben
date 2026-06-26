import { useDiagnostic } from '../../hooks/useDiagnostic'
import { PrerequisitesForm } from '../../components/PrerequisitesForm'
import { PromptInput } from '../../components/PromptInput'
import { ClarificationStep } from '../../components/ClarificationStep'
import { DiagnosticResult } from '../../components/DiagnosticResult'

export function DiagnosticPage() {
  const {
    step,
    questions,
    result,
    isLoading,
    error,
    submitPrerequisites,
    submitPrompt,
    submitClarification,
    reset,
  } = useDiagnostic()

  return (
    <div className="diagnostic-page">
      <header className="app-header">
        <h1>RUBEN</h1>
        <p>Votre orientation médicale intelligente</p>
      </header>

      {error && (
        <div role="alert" className="error-banner">
          {error}
        </div>
      )}

      {step === 'prerequisites' && <PrerequisitesForm onSubmit={submitPrerequisites} />}
      {step === 'prompt' && <PromptInput onSubmit={submitPrompt} isLoading={isLoading} />}
      {step === 'clarification' && (
        <ClarificationStep questions={questions} onSubmit={submitClarification} isLoading={isLoading} />
      )}
      {step === 'result' && result && <DiagnosticResult result={result} onReset={reset} />}
    </div>
  )
}
