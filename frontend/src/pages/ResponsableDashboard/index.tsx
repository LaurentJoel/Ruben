import { useEffect, useState } from 'react'
import type { EtablissementDetail, EtablissementStats } from '../../types'
import {
  getMyEtablissement,
  getStats,
  updateEtablissement,
  validateEtablissement,
  rejectEtablissement,
} from '../../api/etablissementApi'
import { BarChart, PieChart, LineChart } from '../../components/Charts'

export function ResponsableDashboard() {
  const [ets, setEts] = useState<EtablissementDetail | null>(null)
  const [stats, setStats] = useState<EtablissementStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editNom, setEditNom] = useState('')

  useEffect(() => {
    Promise.all([getMyEtablissement(), getStats()])
      .then(([e, s]) => {
        setEts(e)
        setEditNom(e.nom)
        setStats(s)
      })
      .catch(() => setError('Erreur de chargement'))
      .finally(() => setLoading(false))
  }, [])

  const handleUpdate = async () => {
    if (!ets) return
    try {
      const updated = await updateEtablissement({ nom: editNom })
      setEts(updated)
    } catch {
      setError('Erreur lors de la mise à jour')
    }
  }

  const handleValidate = async () => {
    try {
      await validateEtablissement()
      setEts((prev) => prev ? { ...prev, statut: 'valide' } : prev)
    } catch {
      setError('Erreur lors de la validation')
    }
  }

  const handleReject = async () => {
    try {
      await rejectEtablissement()
      setEts((prev) => prev ? { ...prev, statut: 'refuse' } : prev)
    } catch {
      setError('Erreur lors du rejet')
    }
  }

  if (loading) return <p>Chargement...</p>
  if (error) return <p className="error">{error}</p>
  if (!ets) return null

  const serviceData = stats
    ? Object.entries(stats.par_service).map(([name, value]) => ({ name, value }))
    : []

  const ageData = stats
    ? Object.entries(stats.par_tranche_age).map(([name, value]) => ({ name, value }))
    : []

  return (
    <div className="dashboard responsable-dashboard">
      <h1>Tableau de bord — {ets.nom}</h1>
      <p>Statut : <strong>{ets.statut}</strong></p>

      <section className="dashboard-section">
        <h2>Informations de l'établissement</h2>
        <div className="field-group">
          <label>Nom</label>
          <input value={editNom} onChange={(e) => setEditNom(e.target.value)} />
        </div>
        <button onClick={handleUpdate}>Enregistrer</button>
      </section>

      <section className="dashboard-section">
        <h2>Validation</h2>
        <button onClick={handleValidate} disabled={ets.statut === 'valide'} className="btn-validate">
          Valider l'établissement
        </button>
        <button onClick={handleReject} disabled={ets.statut === 'refuse'} className="btn-reject">
          Rejeter
        </button>
      </section>

      {stats && (
        <section className="dashboard-section">
          <h2>Statistiques — {stats.total_recommandations} recommandations</h2>
          <BarChart data={serviceData} title="Recommandations par service" />
          <PieChart data={ageData} title="Recommandations par tranche d'âge" />
          <LineChart data={stats.evolution_hebdomadaire} title="Évolution hebdomadaire" />
        </section>
      )}
    </div>
  )
}
