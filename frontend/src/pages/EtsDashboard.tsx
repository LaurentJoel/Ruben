import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { ets, logout } from '../api'
import { Logo } from '../components/ui/Logo'
import { AvailabilityBadge } from '../components/ui/Badges'
import { AnimatedNumber } from '../components/ui/AnimatedNumber'
import type { Availability } from '../types'

const PIE = ['#0E3B31', '#2FA37C', '#F0B24A', '#E08A2E', '#C9A227']

export function EtsDashboard() {
  const navigate = useNavigate()
  const [me, setMe] = useState<any>(null)
  const [stocks, setStocks] = useState<any[]>([])
  const [kpis, setKpis] = useState<any>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = () => {
    ets.me().then(setMe).catch(() => navigate('/'))
    ets.stocks().then(setStocks).catch(() => {})
    ets.kpis().then(setKpis).catch(() => {})
  }
  useEffect(load, [])

  const validate = async () => {
    const res = await ets.validate()
    setNotice(res.message)
    load()
  }

  if (!me) return <div className="dash-loading">Chargement…</div>

  const avail = (q: number, s: number): Availability =>
    q <= 0 ? 'indisponible' : q < s ? 'stock_faible' : 'disponible'
  const trancheData = kpis ? Object.entries(kpis.par_tranche_age).map(([name, value]) => ({ name, value })) : []
  const specData = kpis ? Object.entries(kpis.par_specialite).map(([name, value]) => ({ name, value })) : []

  return (
    <div className="dash">
      <header className="dash-header">
        <Logo size={28} />
        <div className="dash-header-right">
          <span className={`dash-status dash-status-${me.statut}`}>{statutLabel(me.statut)}</span>
          <button className="btn btn-ghost" onClick={() => { logout(); navigate('/') }}>Déconnexion</button>
        </div>
      </header>

      <main className="dash-body">
        <div className="dash-title-row">
          <div>
            <p className="eyebrow">Espace responsable</p>
            <h1 className="dash-title">{me.nom}</h1>
            <p className="dash-sub">{typeLabel(me.type)} · {me.arrondissement}</p>
          </div>
          {me.statut !== 'valide' && (
            <button className="btn btn-accent" onClick={validate}>Valider mes informations</button>
          )}
        </div>

        {notice && <div className="dash-notice">{notice}</div>}
        {me.statut !== 'valide' && (
          <div className="dash-banner">
            Votre établissement n'est pas encore visible par les utilisateurs. Validez vos informations pour apparaître dans les recherches.
          </div>
        )}

        <section className="dash-grid">
          <div className="dash-card dash-card-kpi">
            <p className="eyebrow">Recommandations reçues</p>
            <p className="dash-kpi-value"><AnimatedNumber value={kpis?.total_recommandations ?? 0} /></p>
            <p className="dash-kpi-label">fois orienté vers vous</p>
          </div>

          <div className="dash-card">
            <h3 className="dash-card-title">Par tranche d'âge</h3>
            {trancheData.length ? (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={trancheData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={72} label>
                    {trancheData.map((_, i) => <Cell key={i} fill={PIE[i % PIE.length]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : <p className="dash-empty">Aucune donnée pour l'instant.</p>}
          </div>

          <div className="dash-card">
            <h3 className="dash-card-title">Spécialités recommandées</h3>
            {specData.length ? (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={specData}>
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#2FA37C" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : <p className="dash-empty">Aucune donnée pour l'instant.</p>}
          </div>
        </section>

        <section className="dash-card dash-stocks">
          <h3 className="dash-card-title">Stock de médicaments</h3>
          <p className="dash-card-note">La quantité exacte n'est jamais montrée aux patients — seulement un niveau.</p>
          <table className="dash-table">
            <thead><tr><th>Médicament</th><th>Quantité</th><th>Vu par le patient</th><th>Mise à jour</th></tr></thead>
            <tbody>
              {stocks.map((s, i) => (
                <tr key={i}>
                  <td>{s.nom_medicament}</td>
                  <td className="mono">{s.quantite} {s.unite}</td>
                  <td><AvailabilityBadge value={avail(s.quantite, s.seuil_bas)} /></td>
                  <td className="dash-muted">{new Date(s.date_maj).toLocaleDateString('fr-FR')}</td>
                </tr>
              ))}
              {stocks.length === 0 && <tr><td colSpan={4} className="dash-empty">Aucun stock enregistré.</td></tr>}
            </tbody>
          </table>
        </section>
      </main>
    </div>
  )
}

function statutLabel(s: string) {
  return { en_attente: 'En attente', valide: 'Validé', refuse: 'Refusé' }[s] ?? s
}
function typeLabel(t: string) {
  return { hopital: 'Hôpital', clinique: 'Clinique', pharmacie: 'Pharmacie', laboratoire: 'Laboratoire' }[t] ?? t
}
