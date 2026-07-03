"""
Ingestion d'un dataset médical dans la base RAG (logique métier pure).

Le flux : parser le JSONL → valider chaque ligne → produire les embeddings via
le port `Embedder` → écrire les lignes valides en staging → publier un rapport
de qualité et faire avancer le statut du dataset.

Aucune dépendance à FastAPI ni au SQL : ce module dépend uniquement des ports
(`Embedder`, `DatasetRepo`), il est donc testable avec des doublures en mémoire.

Format attendu (JSONL, une ligne = un objet) :
    {"contenu": "…", "metadata": {"diagnostic": "…", "specialite": "…", "severite": "…"}}
Cela reflète exactement le corpus d'amorçage (`knowledge.SEED_CORPUS`).
"""

from __future__ import annotations

import json
import logging

from app.services.ports import DatasetRepo, Embedder

log = logging.getLogger("ruben.ingestion")

MAX_CONTENU_LEN = 4000  # garde-fou : une entrée RAG anormalement longue est suspecte


def parse_jsonl(raw: bytes) -> tuple[list[dict], list[dict]]:
    """Découpe un fichier JSONL en (lignes_valides, rejets).

    Chaque rejet est ``{"ligne": <n>, "raison": "…"}`` ; une ligne défaillante
    n'interrompt jamais le lot.
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [], [{"ligne": 0, "raison": "Fichier non encodé en UTF-8"}]

    valides: list[dict] = []
    rejets: list[dict] = []
    for i, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            rejets.append({"ligne": i, "raison": f"JSON invalide : {exc.msg}"})
            continue
        row, erreur = _validate_row(obj)
        if erreur:
            rejets.append({"ligne": i, "raison": erreur})
        else:
            valides.append(row)
    return valides, rejets


def _validate_row(obj: object) -> tuple[dict, str | None]:
    if not isinstance(obj, dict):
        return {}, "L'objet n'est pas un dictionnaire JSON"
    contenu = obj.get("contenu")
    if not isinstance(contenu, str) or not contenu.strip():
        return {}, "Champ 'contenu' manquant ou vide"
    if len(contenu) > MAX_CONTENU_LEN:
        return {}, f"'contenu' trop long ({len(contenu)} > {MAX_CONTENU_LEN} caractères)"
    metadata = obj.get("metadata", {})
    if not isinstance(metadata, dict):
        return {}, "Champ 'metadata' doit être un objet"
    return {"contenu": contenu.strip(), "metadata": metadata}, None


async def ingest(dataset_id: str, raw: bytes, repo: DatasetRepo, embedder: Embedder) -> dict:
    """Ingère un dataset et renvoie le rapport de qualité produit.

    Fait avancer le statut du dataset selon l'issue :
    ``en_attente_validation`` (succès), ``erreur_parsing`` (aucune ligne valide)
    ou ``erreur_embedding`` (échec de vectorisation).
    """
    valides, rejets = parse_jsonl(raw)

    if not valides:
        rapport = _rapport(0, rejets)
        rapport["message"] = "Aucune ligne exploitable dans le fichier."
        await repo.set_statut(dataset_id, "erreur_parsing", rapport)
        log.warning("Dataset %s : aucune ligne valide (%d rejets)", dataset_id, len(rejets))
        return rapport

    staged: list[dict] = []
    try:
        for row in valides:
            embedding = await embedder.embed(row["contenu"])
            staged.append({"contenu": row["contenu"], "embedding": embedding,
                           "metadata": row["metadata"]})
    except Exception as exc:  # noqa: BLE001
        rapport = _rapport(len(valides), rejets)
        rapport["message"] = f"Échec de la vectorisation : {exc}"
        await repo.set_statut(dataset_id, "erreur_embedding", rapport)
        log.warning("Dataset %s : échec embedding : %s", dataset_id, exc)
        return rapport

    await repo.add_staging_rows(dataset_id, staged)
    rapport = _rapport(len(staged), rejets)
    await repo.set_statut(dataset_id, "en_attente_validation", rapport)
    log.info("Dataset %s prêt à valider : %d valides, %d rejets",
             dataset_id, len(staged), len(rejets))
    return rapport


def _rapport(valides: int, rejets: list[dict]) -> dict:
    return {
        "total": valides + len(rejets),
        "valides": valides,
        "rejetes": len(rejets),
        "erreurs": rejets[:100],  # borne le rapport ; on ne stocke pas des Mo d'erreurs
    }
