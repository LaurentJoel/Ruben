import { useEffect, useState } from 'react'
import type { AdminStats } from '../../types'
import { getAdminStats, getRequetes, exportCsv, exportPdf } from '../../api/adminApi'
import { BarChart } from '../../components/Charts'

export function AdminDashboard() {
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [requetes, setRequetes] = useState<unknown[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [dateDebut, setDateDebut] = useState('')
  const [dateFin, setDateFin] = useState('')
  const [typeEts, setTypeEts] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const [s, r] = await Promise.all([
        getAdminStats(),
        getRequetes({ date_debut: dateDebut || undefined, date_fin: dateFin || undefined, type_etablissement: typeEts || undefined }),
      ])
      setStats(s)
      setRequetes(r)
    } catch {
      setError('Erreur de chargement')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleExportCsv = async () => {
    const blob = await exportCsv({ date_debut: dateDebut || undefined, date_fin: dateFin || undefined })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'ruben_export.csv'
    a.click()
  }

  const handleExportPdf = async () => {
    const blob = await exportPdf({ date_debut: dateDebut || undefined, date_fin: dateFin || undefined })
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
  }

  if (loading) return <p>Chargement...</p>
  if (error) return <p className="error">{error}</p>

  const serviceData = stats?.services_plus_recommandes.map((s) => ({ name: s.service, value: s.count })) ?? []

  return (
    <div className="dashboard admin-dashboard">
      <h1>Tableau de bord SuperAdmin</h1>

      {stats && (
        <div className="kpis">
          <div className="kpi">
            <span className="kpi-value">{stats.total_requetes}</span>
            <span className="kpi-label">Requêtes totales</span>
          </div>
          <div className="kpi">
            <span className="kpi-value">{stats.utilisateurs_uniques}</span>
            <span className="kpi-label">Utilisateurs uniques</span>
          </div>
        </div>
      )}

      <BarChart data={serviceData} title="Services les plus recommandés" />

      <section className="filters">
        <h2>Filtres</h2>
        <input type="date" value={dateDebut} onChange={(e) => setDateDebut(e.target.value)} placeholder="Date début" />
        <input type="date" value={dateFin} onChange={(e) => setDateFin(e.target.value)} placeholder="Date fin" />
        <select value={typeEts} onChange={(e) => setTypeEts(e.target.value)}>
          <option value="">Tous types</option>
          <option value="hopital">Hôpital</option>
          <option value="clinique">Clinique</option>
          <option value="pharmacie">Pharmacie</option>
          <option value="laboratoire">Laboratoire</option>
        </select>
        <button onClick={load}>Filtrer</button>
        <button onClick={handleExportCsv}>Export CSV</button>
        <button onClick={handleExportPdf}>Export PDF</button>
      </section>

      <section>
        <h2>Requêtes ({Array.isArray(requetes) ? requetes.length : 0})</h2>
        <table className="requetes-table">
          <thead>
            <tr>
              <th>Âge</th>
              <th>Sexe</th>
              <th>Diagnostic</th>
              <th>Spécialité</th>
              <th>Sévérité</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {(requetes as Record<string, string>[]).map((r) => (
              <tr key={r.id}>
                <td>{r.tranche_age}</td>
                <td>{r.sexe}</td>
                <td>{r.diagnostic}</td>
                <td>{r.specialite_recommandee}</td>
                <td>{r.severite}</td>
                <td>{r.created_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
