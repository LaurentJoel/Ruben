import { motion, useReducedMotion } from 'framer-motion'
import type { OrientationCard as Card } from '../../types'
import { SeverityBadge } from '../ui/Badges'

export function OrientationCard({ card }: { card: Card }) {
  const reduce = useReducedMotion()
  const critical = card.severite === 'critique'
  const ets = card.etablissement
  const mapsUrl = ets
    ? `https://www.google.com/maps/dir/?api=1&destination=${ets.latitude},${ets.longitude}`
    : undefined

  return (
    <motion.div
      className={`orientation ${critical ? 'orientation-critical' : ''}`}
      initial={reduce ? { opacity: 0 } : { opacity: 0, y: 14, scale: 0.985 }}
      animate={reduce ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
      transition={{ type: 'spring', stiffness: 260, damping: 24 }}
    >
      {critical && (
        <div className="orientation-alert" role="alert">
          <span className="orientation-alert-pulse" />
          Urgence possible — en cas de danger immédiat, rendez-vous aux urgences ou appelez les secours.
        </div>
      )}

      <div className="orientation-head">
        <span className="eyebrow">Orientation</span>
        <SeverityBadge severite={card.severite} />
      </div>

      <h3 className="orientation-diagnostic">{card.diagnostic}</h3>

      <div className="orientation-specialite">
        <span className="orientation-specialite-label">Spécialité conseillée</span>
        <span className="orientation-specialite-value">{card.specialite}</span>
      </div>

      {ets && (
        <div className="orientation-ets">
          <div className="orientation-ets-info">
            <span className="eyebrow">Établissement le plus proche</span>
            <p className="orientation-ets-nom">{ets.nom}</p>
            <p className="orientation-ets-meta">
              {ets.arrondissement}
              {ets.distance_km != null && <> · <span className="mono">{ets.distance_km} km</span></>}
            </p>
          </div>
          <div className="orientation-ets-actions">
            {mapsUrl && <a className="btn btn-accent" href={mapsUrl} target="_blank" rel="noreferrer">Itinéraire</a>}
            {ets.telephone && <a className="btn btn-ghost" href={`tel:${ets.telephone}`}>Appeler</a>}
          </div>
        </div>
      )}

      {!ets && (
        <p className="orientation-noets">
          Aucun établissement proposant ce service n'a été trouvé à proximité pour le moment.
        </p>
      )}

      <p className="orientation-warning">{card.avertissement}</p>
    </motion.div>
  )
}
