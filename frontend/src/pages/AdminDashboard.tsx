import { useEffect, useRef, useState } from 'react'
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

        <KnowledgeBase />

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

// ============ Base de connaissance (RAG) ============
function KnowledgeBase() {
  const [datasets, setDatasets] = useState<any[]>([])
  const [version, setVersion] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const load = () => {
    admin.datasets().then(setDatasets).catch(() => {})
    admin.knowledgeVersion().then(setVersion).catch(() => {})
  }
  useEffect(load, [])

  // Rafraîchit tant qu'un dataset est en cours de traitement.
  const processing = datasets.some((d) => d.statut === 'en_traitement')
  useEffect(() => {
    if (!processing) return
    const t = setInterval(load, 4000)
    return () => clearInterval(t)
  }, [processing])

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setError(null)
    setBusy(true)
    try {
      await admin.uploadDataset(file)
      load()
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Échec de l'envoi du fichier")
    } finally {
      setBusy(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const validate = async (id: string) => {
    setError(null)
    try {
      await admin.validateDataset(id)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Échec de la publication')
    }
    load()
  }
  const reject = async (id: string) => {
    if (!window.confirm('Rejeter ce dataset ? Les données en attente seront supprimées.')) return
    setError(null)
    await admin.rejectDataset(id).catch(() => {})
    load()
  }

  return (
    <section className="dash-card dash-rag">
      <div className="dash-card-head">
        <h3 className="dash-card-title">Base de connaissance (RAG)</h3>
        {version && (
          <span className="dash-rag-version">
            {version.version_id ? 'Version en production' : 'Corpus par défaut'} ·{' '}
            <b>{version.documents}</b> documents
          </span>
        )}
      </div>

      <label className={`dash-upload ${busy ? 'is-busy' : ''}`}>
        <input ref={fileRef} type="file" accept=".jsonl" onChange={onFile} disabled={busy} hidden />
        <span className="dash-upload-icon">↑</span>
        <span className="dash-upload-text">
          {busy ? 'Envoi en cours…' : 'Déposer un dataset .jsonl'}
        </span>
        <span className="dash-upload-hint">
          Une ligne JSON par entrée : {'{'} "contenu": "…", "metadata": {'{'} "diagnostic", "specialite", "severite" {'}'} {'}'}
        </span>
      </label>

      {error && <p className="dash-rag-error">{error}</p>}

      {datasets.length === 0 ? (
        <p className="dash-empty">Aucun dataset importé pour l'instant.</p>
      ) : (
        <table className="dash-table">
          <thead><tr><th>Fichier</th><th>Qualité</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {datasets.map((d) => (
              <tr key={d.id}>
                <td>{d.nom_fichier}<span className="dash-muted"> · {d.langue}</span></td>
                <td className="dash-muted">{qualiteResume(d.rapport_qualite)}</td>
                <td><span className={`dash-status ${datasetStatusClass(d)}`}>{datasetLabel(d)}</span></td>
                <td>
                  {d.statut === 'en_attente_validation' && !d.version_statut && (
                    <span className="dash-rag-actions">
                      <button className="dash-validate" onClick={() => validate(d.id)}>Valider</button>
                      <button className="dash-refuse" onClick={() => reject(d.id)}>Rejeter</button>
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="dash-card-note">
        Un dataset validé devient la nouvelle version de production ; l'ancienne est archivée. La recherche du RAG bascule immédiatement.
      </p>
    </section>
  )
}

function qualiteResume(r: any) {
  if (!r) return '—'
  if (r.message && !r.valides) return r.message
  return `${r.valides ?? 0} valides · ${r.rejetes ?? 0} rejetés`
}
function datasetLabel(d: any) {
  if (d.version_statut === 'production') return 'En production'
  if (d.version_statut === 'archive') return 'Archivé'
  return {
    en_traitement: 'Traitement…',
    en_attente_validation: 'À valider',
    rejete: 'Rejeté',
    erreur_parsing: 'Erreur fichier',
    erreur_embedding: 'Erreur embedding',
  }[d.statut as string] ?? d.statut
}
function datasetStatusClass(d: any) {
  if (d.version_statut === 'production') return 'dash-status-valide'
  if (d.statut === 'en_attente_validation') return 'dash-status-en_attente'
  if (d.statut.startsWith('erreur') || d.statut === 'rejete') return 'dash-status-refuse'
  return 'dash-status-en_attente'
}
