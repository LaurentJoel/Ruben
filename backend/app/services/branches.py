"""
Logique métier de diagnostic — fonction PURE.

Aucune dépendance concrète : l'embedder, le raisonneur médical et les
repositories sont injectés en paramètres. Testable en isolation avec des mocks.
"""

from __future__ import annotations

import json
import re

from app.services.ports import Embedder, MedicalReasoner, KnowledgeRepo, GeoRepo

_STOPWORDS = {
    "je", "cherche", "du", "de", "la", "le", "des", "un", "une", "pour", "avez", "vous",
    "trouver", "où", "ou", "besoin", "d'", "avoir", "acheter", "médicament", "medicament",
    "service", "près", "proche", "moi", "the", "i", "am", "looking", "for", "need",
}

MEDICAL_SYSTEM = (
    "Tu es un assistant d'orientation médicale prudent, destiné au grand public au Cameroun. "
    "À partir d'extraits de connaissance médicale et des symptômes décrits, rédige un résumé clair "
    "et rassurant (3 phrases max), sans jargon. Tu NE poses PAS de diagnostic définitif : tu orientes. "
    "Réponds STRICTEMENT en JSON : "
    '{"diagnostic": "...", "specialite": "...", "severite": "critique|eleve|modere|faible", "resume": "..."}'
)

AVERTISSEMENT = "Ceci est une orientation préliminaire et ne remplace pas une consultation médicale."


def extract_term(message: str) -> str:
    words = re.findall(r"[A-Za-zÀ-ÿ0-9\-]+", message.lower())
    kept = [w for w in words if w not in _STOPWORDS and len(w) > 2]
    return " ".join(kept[:5]) if kept else message.strip()


async def run_diagnostic(
    prompt: str, lat, lon,
    *, embedder: Embedder, reasoner: MedicalReasoner,
    knowledge: KnowledgeRepo, geo: GeoRepo,
) -> dict:
    reasoning = ["Analyse de vos symptômes"]
    embedding = await embedder.embed(prompt)
    reasoning.append("Recherche dans la base de connaissance médicale")
    docs = await knowledge.search(embedding, limit=5)

    if not docs or docs[0]["score"] < 0.2:
        return {
            "found": False,
            "reasoning": reasoning,
            "text": "Je ne trouve pas d'information fiable correspondant à ces symptômes. "
                    "Par prudence, consultez un professionnel de santé.",
        }

    top = docs[0]["metadata"]
    diagnostic = top.get("diagnostic", "Orientation médicale")
    specialite = top.get("specialite", "médecine générale")
    severite = top.get("severite", "modere")

    context = "\n".join(f"- {d['contenu']}" for d in docs[:3])
    llm_raw = await reasoner.reason(
        f"Symptômes: {prompt}\n\nConnaissance de référence:\n{context}", MEDICAL_SYSTEM
    )
    parsed = _parse_json(llm_raw)
    if parsed:
        diagnostic = parsed.get("diagnostic") or diagnostic
        specialite = parsed.get("specialite") or specialite
        if parsed.get("severite") in {"critique", "eleve", "modere", "faible"}:
            severite = parsed["severite"]

    reasoning.append(f"Orientation vers : {specialite}")
    reasoning.append("Recherche d'un établissement adapté à proximité")
    etablissement = await geo.nearest_with_service(specialite, lat, lon)

    return {
        "found": True,
        "reasoning": reasoning,
        "diagnostic": diagnostic,
        "specialite": specialite,
        "severite": severite,
        "etablissement": etablissement,
        "avertissement": AVERTISSEMENT,
    }


def _parse_json(raw: str) -> dict | None:
    if not raw:
        return None
    try:
        start, end = raw.find("{"), raw.rfind("}") + 1
        if start == -1 or end <= start:
            return None
        return json.loads(raw[start:end])
    except (json.JSONDecodeError, ValueError):
        return None
