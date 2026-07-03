import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { admin, logout } from '../api'
import { Logo } from '../components/ui/Logo'
import { AnimatedNumber } from '../components/ui/AnimatedNumber'

export function AdminDashboard() {
  const navigate = useNavigate()
  const [overview, setOverview] = useState<any>(null)
  const [etsList, setEtsList] = useState<any[]>([])
  const [surv, setSurv] = useState<any>(null)
  const [filter, setFilter] = useState<string>('')

  const loadEts = (statut?: string) => admin.etablissements(statut || undefined).then(setEtsList)

  useEffect(() => {
    admin.overview().then(setOverview).catch(() => navigate('/'))
    admin.surveillance().then(setSurv).catch(() => {})
    loadEts()
  }, [])

  const refuse = async (id: string) => {
    const motif = window.prompt('Motif du refus (fraude, doublon…) :')
    if (!motif) return
    await admin.refuse(id, motif)
    loadEts(filter)
  }

  if (!overview) return <div className="dash-loading">Chargement…</div>

  return (
    <div className="dash">
      <header className="dash-header">
        <Logo size={28} />
        <div className="dash-header-right">
          <span className="dash-role">Ministère de la Santé Publique</span>
          <button className="btn btn-ghost" onClick={() => { logout(); navigate('/') }}>Déconnexion</button>
        </div>
      </header>

      <main className="dash-body">
        <p className="eyebrow">Supervision nationale</p>
        <h1 className="dash-title">Tableau de bord</h1>

        <section className="dash-kpi-row">
          <Kpi value={overview.etablissements.valide} label="Établissements validés" accent />
          <Kpi value={overview.etablissements.en_attente} label="En attente" />
          <Kpi value={overview.utilisateurs} label="Utilisateurs" />
          <Kpi value={overview.requetes_diagnostic} label="Diagnostics" />
        </section>

        {surv && surv.pics_symptomes.length > 0 && (
          <section className="dash-alert">
            <h3>⚠ Pics de symptômes détectés (seuil : {surv.seuil_alerte}/jour)</h3>
            <div className="dash-alert-zones">
              {surv.pics_symptomes.map((p: any) => (
                <span key={p.zone} className="dash-alert-zone">{p.zone} · <b>{p.nb_requetes}</b></span>
              ))}
            </div>
          </section>
        )}

        <section className="dash-card">
          <div className="dash-card-head">
            <h3 className="dash-card-title">Suivi des établissements</h3>
            <div className="dash-filters">
              {['', 'en_attente', 'valide', 'refuse'].map((s) => (
                <button key={s} className={`dash-chip ${filter === s ? 'is-on' : ''}`}
                        onClick={() => { setFilter(s); loadEts(s) }}>
                  {s === '' ? 'Tous' : statutLabel(s)}
                </button>
              ))}
            </div>
          </div>
          <table className="dash-table">
            <thead><tr><th>Nom</th><th>Type</th><th>Zone</th><th>Statut</th><th></th></tr></thead>
            <tbody>
              {etsList.map((e) => (
                <tr key={e.id}>
                  <td>{e.nom}</td>
                  <td>{typeLabel(e.type)}</td>
                  <td>{e.arrondissement}</td>
                  <td><span className={`dash-status dash-status-${e.statut}`}>{statutLabel(e.statut)}</span></td>
                  <td>{e.statut !== 'refuse' &&
                    <button className="dash-refuse" onClick={() => refuse(e.id)}>Refuser</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="dash-card-note">
            La validation appartient au responsable de l'établissement. Le refus est réservé aux cas de fraude ou de doublon.
          </p>
        </section>

        {surv && surv.zones_sous_desservies.length > 0 && (
          <section className="dash-card">
            <h3 className="dash-card-title">Zones sous-desservies</h3>
            <div className="dash-alert-zones">
              {surv.zones_sous_desservies.map((z: any) => (
                <span key={z.zone} className="dash-alert-zone dash-alert-zone-warn">{z.zone} · <b>{z.nb}</b></span>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  )
}

function Kpi({ value, label, accent }: { value: number; label: string; accent?: boolean }) {
  return (
    <div className={`dash-card dash-card-kpi ${accent ? 'dash-card-accent' : ''}`}>
      <p className="dash-kpi-value"><AnimatedNumber value={value} /></p>
      <p className="dash-kpi-label">{label}</p>
    </div>
  )
}
function statutLabel(s: string) {
  return { en_attente: 'En attente', valide: 'Validé', refuse: 'Refusé' }[s] ?? s
}
function typeLabel(t: string) {
  return { hopital: 'Hôpital', clinique: 'Clinique', pharmacie: 'Pharmacie', laboratoire: 'Laboratoire' }[t] ?? t
}
