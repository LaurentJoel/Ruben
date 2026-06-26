"""
Pipeline d'ingestion du dataset Kaggle dans pgvector.
Exécution one-shot avec idempotence : ne réingère pas si des
entrées kaggle existent déjà dans medical_knowledge.
"""

import asyncio
import json
import logging
import os

import httpx
import pandas as pd
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
OLLAMA_BASE_URL = os.environ["OLLAMA_BASE_URL"]
CSV_PATH = "/app/data/Diseases_and_Symptoms_dataset.csv"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline-kaggle")


# ── Nettoyage du dataset ──────────────────────────────────────────────────────

def clean_dataset(csv_path: str) -> pd.DataFrame:
    """
    Charge et nettoie le CSV Kaggle :
    - Supprime les colonnes inutiles
    - Supprime les doublons et les lignes entièrement vides
    - Normalise le texte en minuscules
    - Supprime les espaces superflus
    """
    df = pd.read_csv(csv_path)

    keep_cols = [
        "symptom_1", "symptom_2", "symptom_3", "symptom_4", "symptom_5",
        "disease", "specialty", "severity", "drug_1", "drug_2", "drug_3",
    ]
    available = [c for c in keep_cols if c in df.columns]
    df = df[available]

    df = df.drop_duplicates()
    df = df.dropna(how="all")

    for col in df.select_dtypes(include="object").columns:
        df[col] = (
            df[col]
            .fillna("")
            .str.strip()
            .str.lower()
            .str.replace(r"\s+", " ", regex=True)
        )

    df = df[df["disease"].str.len() > 0]
    log.info("Dataset nettoyé : %d lignes", len(df))
    return df


# ── Génération du document textuel structuré ──────────────────────────────────

def row_to_document(row: pd.Series) -> tuple[str, dict]:
    """
    Transforme une ligne nettoyée en document texte structuré et métadonnées.
    Retourne (content, metadata).
    """
    symptom_cols = [c for c in row.index if c.startswith("symptom_")]
    symptoms = [row[c] for c in symptom_cols if row[c]]
    drugs = [row[c] for c in ["drug_1", "drug_2", "drug_3"] if c in row and row[c]]

    content = (
        f"SYMPTÔMES : {', '.join(symptoms)}. "
        f"DIAGNOSTIC : {row.get('disease', '')}. "
        f"SPÉCIALITÉ : {row.get('specialty', '')}. "
        f"SÉVÉRITÉ : {row.get('severity', '')}. "
        f"MÉDICAMENTS : {', '.join(drugs)}."
    )

    metadata = {
        "symptomes": symptoms,
        "diagnostic": row.get("disease", ""),
        "specialite": row.get("specialty", ""),
        "severite": row.get("severity", ""),
        "medicaments": drugs,
    }
    return content, metadata


# ── Appel Ollama pour embedding ───────────────────────────────────────────────

async def get_embedding(client: httpx.AsyncClient, text_input: str) -> list[float]:
    """Appelle nomic-embed-text via Ollama et retourne le vecteur de 768 dim."""
    resp = await client.post(
        f"{OLLAMA_BASE_URL}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text_input},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()["embedding"]


# ── Vérification d'idempotence ────────────────────────────────────────────────

async def kaggle_entries_exist(session: AsyncSession) -> bool:
    """Retourne True si la table medical_knowledge contient déjà des entrées kaggle."""
    result = await session.execute(
        text("SELECT COUNT(*) FROM medical_knowledge WHERE source = 'kaggle'")
    )
    count = result.scalar()
    return (count or 0) > 0


# ── Boucle d'ingestion principale ─────────────────────────────────────────────

async def ingest(df: pd.DataFrame) -> None:
    engine = create_async_engine(DATABASE_URL, echo=False)
    success_count = 0
    error_count = 0

    async with engine.begin() as conn:
        async with AsyncSession(bind=conn) as session:
            if await kaggle_entries_exist(session):
                log.info("Entrées kaggle déjà présentes. Ingestion ignorée (idempotence).")
                return

    async with httpx.AsyncClient() as http_client:
        async with engine.begin() as conn:
            async with AsyncSession(bind=conn) as session:
                for idx, row in df.iterrows():
                    try:
                        content, metadata = row_to_document(row)
                        embedding = await get_embedding(http_client, content)

                        await session.execute(
                            text("""
                                INSERT INTO medical_knowledge
                                    (id, content, embedding, metadata, source)
                                VALUES
                                    (gen_random_uuid(), :content,
                                     :embedding::vector, :metadata::jsonb, 'kaggle')
                            """),
                            {
                                "content": content,
                                "embedding": str(embedding),
                                "metadata": json.dumps(metadata),
                            },
                        )
                        success_count += 1

                        if success_count % 100 == 0:
                            await session.commit()
                            log.info("Progression : %d documents ingérés", success_count)

                    except Exception as exc:
                        error_count += 1
                        log.error(
                            "Erreur document %d ('%s') : %s",
                            idx,
                            row.get("disease", "?"),
                            exc,
                        )

                await session.commit()

    log.info("Pipeline terminé. Succès : %d | Erreurs : %d", success_count, error_count)
    await engine.dispose()


# ── Point d'entrée ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = clean_dataset(CSV_PATH)
    asyncio.run(ingest(df))
