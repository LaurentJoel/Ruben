import type { EtablissementResult } from '../../types'

interface Props {
  etablissement: EtablissementResult
}

export function EstablishmentCard({ etablissement }: Props) {
  const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(etablissement.adresse)}`

  return (
    <div className="establishment-card">
      <div className="establishment-info">
        <h4>{etablissement.nom}</h4>
        <p>{etablissement.adresse}</p>
        <p>{etablissement.distance_km.toFixed(1)} km</p>
        {etablissement.telephone && <p>{etablissement.telephone}</p>}
      </div>
      <div className="establishment-actions">
        <a href={mapsUrl} target="_blank" rel="noopener noreferrer" className="btn btn-map">
          Itinéraire
        </a>
        {etablissement.telephone && (
          <a href={`tel:${etablissement.telephone}`} className="btn btn-call">
            Appeler
          </a>
        )}
      </div>
    </div>
  )
}
