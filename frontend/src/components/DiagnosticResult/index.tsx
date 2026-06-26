import type { DiagnosticAnswerResponse } from '../../types'
import { EstablishmentCard } from '../EstablishmentCard'

interface Props {
  result: DiagnosticAnswerResponse
  onReset: () => void
}

const SEVERITE_LABELS: Record<string, string> = {
  critique: 'CRITIQUE',
  eleve: 'ÉLEVÉ',
  modere: 'MODÉRÉ',
  faible: 'FAIBLE',
}

export function DiagnosticResult({ result, onReset }: Props) {
  return (
    <div className="diagnostic-result">
      {result.severite === 'critique' && (
        <div role="alert" className="alert alert-critical">
          Urgence médicale — Consultez immédiatement un médecin ou appelez le 15.
        </div>
      )}

      <div className="result-header">
        <h2>{result.diagnostic.replace(/_/g, ' ')}</h2>
        <span className={`badge badge-${result.severite}`}>
          {SEVERITE_LABELS[result.severite] ?? result.severite}
        </span>
      </div>

      <div className="result-explication">
        <h3>Explication</h3>
        <p>{result.explication}</p>
      </div>

      {result.medicaments.length > 0 && (
        <div className="result-medicaments">
          <h3>Médicaments possibles</h3>
          <ul>
            {result.medicaments.map((med) => (
              <li key={med}>{med}</li>
            ))}
          </ul>
          <p className="automedi-warning">
            Ne prenez aucun médicament sans l'avis d'un professionnel de santé.
          </p>
        </div>
      )}

      {result.etablissements.length > 0 && (
        <div className="result-etablissements">
          <h3>Établissements recommandés à proximité</h3>
          {result.etablissements.map((e) => (
            <EstablishmentCard key={e.id} etablissement={e} />
          ))}
        </div>
      )}

      {result.etablissements.length === 0 && (
        <p>Aucun établissement trouvé à proximité. Veuillez consulter un médecin.</p>
      )}

      <button onClick={onReset} className="btn btn-reset">
        Nouvelle consultation
      </button>
    </div>
  )
}
