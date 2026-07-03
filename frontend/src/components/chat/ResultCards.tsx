import type { MedicamentItem, EtablissementItem } from '../../types'
import { AvailabilityBadge } from '../ui/Badges'

const TYPE_LABEL: Record<string, string> = {
  hopital: 'Hôpital', clinique: 'Clinique', pharmacie: 'Pharmacie', laboratoire: 'Laboratoire',
}

function relativeDate(iso: string): string {
  if (!iso) return ''
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000)
  if (days <= 0) return "aujourd'hui"
  if (days === 1) return 'hier'
  return `il y a ${days} jours`
}

export function MedicamentList({ items }: { items: MedicamentItem[] }) {
  return (
    <div className="result-list">
      {items.map((m, i) => (
        <div key={i} className="result-card">
          <div className="result-card-main">
            <p className="result-card-title">{m.etablissement}</p>
            <p className="result-card-meta">{m.arrondissement} · maj {relativeDate(m.date_maj)}</p>
          </div>
          <div className="result-card-side">
            <AvailabilityBadge value={m.disponibilite} />
            <a className="result-card-link" target="_blank" rel="noreferrer"
               href={`https://www.google.com/maps/dir/?api=1&destination=${m.latitude},${m.longitude}`}>
              Itinéraire
            </a>
          </div>
        </div>
      ))}
    </div>
  )
}

export function EtablissementList({ items }: { items: EtablissementItem[] }) {
  return (
    <div className="result-list">
      {items.map((e) => (
        <div key={e.id} className="result-card">
          <div className="result-card-main">
            <p className="result-card-title">{e.nom}</p>
            <p className="result-card-meta">
              <span className="result-tag">{TYPE_LABEL[e.type] ?? e.type}</span>
              {e.arrondissement}
              {e.distance_km != null && <> · <span className="mono">{e.distance_km} km</span></>}
            </p>
          </div>
          <div className="result-card-side">
            {e.telephone && <a className="result-card-link" href={`tel:${e.telephone}`}>Appeler</a>}
            <a className="result-card-link" target="_blank" rel="noreferrer"
               href={`https://www.google.com/maps/dir/?api=1&destination=${e.latitude},${e.longitude}`}>
              Itinéraire
            </a>
          </div>
        </div>
      ))}
    </div>
  )
}
