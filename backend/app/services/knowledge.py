"""
Base de connaissance médicale (RAG).

Au démarrage, si `medical_knowledge` est vide, on l'amorce avec un petit
corpus de référence en français. Les embeddings sont générés via Gemini
(ou l'heuristique déterministe en mode dégradé), ce qui rend la recherche
vectorielle fonctionnelle immédiatement, sans dataset externe.
"""

from __future__ import annotations

import json
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ports import Embedder

log = logging.getLogger("ruben.knowledge")

SEED_CORPUS = [
    {
        "contenu": "Douleur thoracique intense irradiant vers le bras gauche, sueurs, essoufflement. "
                   "Évoque un syndrome coronarien aigu. Urgence vitale.",
        "metadata": {"diagnostic": "Syndrome coronarien aigu (crise cardiaque possible)",
                     "specialite": "cardiologie", "severite": "critique"},
    },
    {
        "contenu": "Fièvre élevée, raideur de la nuque, maux de tête intenses, sensibilité à la lumière. "
                   "Évoque une méningite. Urgence.",
        "metadata": {"diagnostic": "Méningite probable", "specialite": "infectiologie", "severite": "critique"},
    },
    {
        "contenu": "Douleur au bas-ventre à droite, fièvre, nausées, perte d'appétit. "
                   "Évoque une appendicite aiguë nécessitant une évaluation chirurgicale.",
        "metadata": {"diagnostic": "Appendicite aiguë probable", "specialite": "urgences", "severite": "eleve"},
    },
    {
        "contenu": "Fièvre, frissons, courbatures, fatigue et maux de tête, fréquents en zone de paludisme. "
                   "Évoque un accès palustre à confirmer par test.",
        "metadata": {"diagnostic": "Suspicion de paludisme", "specialite": "médecine générale", "severite": "eleve"},
    },
    {
        "contenu": "Toux, fièvre, difficulté à respirer, douleur en respirant. Évoque une infection "
                   "respiratoire basse type pneumonie.",
        "metadata": {"diagnostic": "Infection respiratoire (pneumonie possible)", "specialite": "pneumologie", "severite": "eleve"},
    },
    {
        "contenu": "Diarrhée aqueuse abondante, vomissements, signes de déshydratation. "
                   "Évoque une gastro-entérite aiguë ; surveiller l'hydratation.",
        "metadata": {"diagnostic": "Gastro-entérite aiguë", "specialite": "médecine générale", "severite": "modere"},
    },
    {
        "contenu": "Maux de tête légers, nez qui coule, éternuements, gorge irritée sans fièvre élevée. "
                   "Évoque un rhume ou une rhinopharyngite banale.",
        "metadata": {"diagnostic": "Rhinopharyngite (rhume)", "specialite": "médecine générale", "severite": "faible"},
    },
    {
        "contenu": "Brûlures en urinant, envies fréquentes, douleur au bas-ventre. Évoque une "
                   "infection urinaire.",
        "metadata": {"diagnostic": "Infection urinaire probable", "specialite": "médecine générale", "severite": "modere"},
    },
    {
        "contenu": "Éruption cutanée qui démange, plaques rouges, sans fièvre. Évoque une réaction "
                   "allergique ou une dermatite.",
        "metadata": {"diagnostic": "Dermatite / réaction allergique", "specialite": "dermatologie", "severite": "faible"},
    },
    {
        "contenu": "Chez le nourrisson : fièvre, refus de boire, somnolence inhabituelle, pleurs "
                   "incessants. Nécessite un avis pédiatrique rapide.",
        "metadata": {"diagnostic": "Fièvre du nourrisson à évaluer", "specialite": "pédiatrie", "severite": "eleve"},
    },
    {
        "contenu": "Douleur à l'estomac, brûlures, remontées acides, aggravées après les repas. "
                   "Évoque une gastrite ou un reflux.",
        "metadata": {"diagnostic": "Gastrite / reflux gastro-œsophagien", "specialite": "gastro-entérologie", "severite": "faible"},
    },
    {
        "contenu": "Saignement abondant, plaie profonde, perte de connaissance ou difficulté à respirer. "
                   "Urgence vitale nécessitant les urgences immédiatement.",
        "metadata": {"diagnostic": "Urgence traumatique", "specialite": "urgences", "severite": "critique"},
    },
]


async def production_version_id(db: AsyncSession) -> str | None:
    """id de la version de connaissance actuellement en production, ou None."""
    return (await db.execute(text(
        "SELECT id FROM versions_base_connaissance "
        "WHERE statut = 'production' ORDER BY created_at DESC LIMIT 1"
    ))).scalar()


async def ensure_seed_knowledge(db: AsyncSession, embedder: Embedder) -> None:
    count = (await db.execute(text("SELECT COUNT(*) FROM medical_knowledge"))).scalar() or 0
    if count > 0:
        return
    log.info("Amorçage de la base de connaissance médicale (%d documents)…", len(SEED_CORPUS))
    # Le corpus d'amorçage devient la version de production initiale : il y a ainsi
    # toujours exactement une version en production, et rag_search s'y limite.
    version_id = (await db.execute(text(
        "INSERT INTO versions_base_connaissance (langue, statut, rapport_qualite) "
        "VALUES ('fr', 'production', :r::jsonb) RETURNING id"),
        {"r": json.dumps({"source": "seed", "documents": len(SEED_CORPUS)})},
    )).scalar()
    for doc in SEED_CORPUS:
        emb = await embedder.embed(doc["contenu"])
        vec = "[" + ",".join(str(x) for x in emb) + "]"
        await db.execute(
            text("INSERT INTO medical_knowledge (contenu, embedding, metadata, version_id) "
                 "VALUES (:c, :e::vector, :m::jsonb, :v)"),
            {"c": doc["contenu"], "e": vec, "m": json.dumps(doc["metadata"]), "v": version_id},
        )
    await db.commit()


async def rag_search(embedding: list[float], db: AsyncSession, limit: int = 5) -> list[dict]:
    vec = "[" + ",".join(str(x) for x in embedding) + "]"
    version_id = await production_version_id(db)
    if version_id is not None:
        # Restreint la recherche à la version en production.
        sql = ("SELECT contenu, metadata, 1 - (embedding <=> :e::vector) AS score "
               "FROM medical_knowledge WHERE version_id = :v "
               "ORDER BY embedding <=> :e::vector LIMIT :k")
        params = {"e": vec, "k": limit, "v": version_id}
    else:
        # Repli : aucune version en production (ex. données héritées à version_id NULL).
        sql = ("SELECT contenu, metadata, 1 - (embedding <=> :e::vector) AS score "
               "FROM medical_knowledge ORDER BY embedding <=> :e::vector LIMIT :k")
        params = {"e": vec, "k": limit}
    rows = (await db.execute(text(sql), params)).fetchall()
    return [{"contenu": r.contenu, "metadata": r.metadata or {}, "score": float(r.score)} for r in rows]
