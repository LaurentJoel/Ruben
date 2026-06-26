from __future__ import annotations

import json
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ollama_client import ollama_client
from app.services.rag import rag_search, extract_candidates
from app.services.decision_tree import run_decision_tree, DECISION_TREE, NoDiagnosisFoundError
from app.services.geospatial import geospatial_search
from app.schemas.diagnostic import ClarificationQuestion, DiagnosticAnswerResponse, EtablissementResult

log = logging.getLogger(__name__)

CLARIFICATION_SYSTEM = """Tu es un assistant médical. À partir des spécialités médicales candidates,
génère entre 2 et 5 questions de clarification pour affiner le diagnostic.
Réponds UNIQUEMENT en JSON valide, sans texte avant ou après, au format :
[
  {"id": "q1", "texte": "...", "type": "radio", "options": ["...", "..."]},
  {"id": "q2", "texte": "...", "type": "checkbox", "options": ["...", "...", "..."]}
]
Le champ "type" est "radio" si une seule réponse possible, "checkbox" si plusieurs réponses possibles.
"""

RESPONSE_SYSTEM = """Tu es un médecin assistant. Génère une explication claire et rassurante
du diagnostic médical pour un patient non-médecin. En 3-5 phrases maximum, explique
le diagnostic, ses implications et les étapes recommandées.
N'utilise pas de jargon médical complexe. Ne remplace pas une consultation médicale professionnelle.
"""


class DiagnosticEngine:
    async def generate_clarification_questions(
        self,
        prompt: str,
        specialites: list[str],
        session: AsyncSession,
    ) -> list[ClarificationQuestion]:
        spec_list = ", ".join(specialites) if specialites else "médecine générale"
        user_prompt = (
            f"Symptômes décrits : {prompt}\n"
            f"Spécialités candidates : {spec_list}\n"
            "Génère les questions de clarification."
        )
        raw = await ollama_client.generate(user_prompt, CLARIFICATION_SYSTEM)
        try:
            # Extract JSON from response (may have surrounding text)
            start = raw.find("[")
            end = raw.rfind("]") + 1
            data = json.loads(raw[start:end])
            questions = []
            for item in data[:5]:  # max 5
                questions.append(ClarificationQuestion(
                    id=item["id"],
                    texte=item["texte"],
                    type=item.get("type", "radio"),
                    options=item.get("options", []),
                ))
            # Ensure at least 2
            if len(questions) < 2:
                questions = _default_questions()
            return questions
        except Exception as exc:
            log.warning("Failed to parse clarification questions: %s", exc)
            return _default_questions()

    async def run_full_diagnosis(
        self,
        original_prompt: str,
        reponses: dict,
        lat: float,
        lon: float,
        session: AsyncSession,
    ) -> DiagnosticAnswerResponse:
        # Step 6: Enrich prompt
        reponses_text = " ".join(
            f"{k}: {v}" if isinstance(v, str) else f"{k}: {', '.join(v)}"
            for k, v in reponses.items()
        )
        enriched_prompt = f"{original_prompt} {reponses_text}".strip()

        # Step 7: Second RAG search with enriched prompt
        embedding = await ollama_client.embed(enriched_prompt)
        docs = await rag_search(embedding, session)
        specialites = extract_candidates(docs) if docs else []

        # Collect symptom keys from reponses
        symptom_keys: set[str] = set()
        for v in reponses.values():
            if isinstance(v, str):
                symptom_keys.add(v)
            elif isinstance(v, list):
                symptom_keys.update(v)

        # Step 8: Decision tree
        try:
            result = run_decision_tree(
                DECISION_TREE,
                symptom_keys,
                reponses,
                candidate_specialites=specialites if specialites else None,
            )
        except NoDiagnosisFoundError:
            result = _fallback_diagnosis(specialites)

        # Step 9: Geospatial search
        etablissements_raw = await geospatial_search(result.specialite, lat, lon, session)
        etablissements = [
            EtablissementResult(
                id=e.id,
                nom=e.nom,
                distance_km=e.distance_km,
                adresse=e.adresse,
                telephone=e.telephone,
                score=e.score,
            )
            for e in etablissements_raw
        ]

        # Step 10: Generate final response text
        etabs_text = "\n".join(
            f"- {e.nom} ({e.distance_km:.1f} km, {e.adresse})"
            for e in etablissements_raw[:3]
        ) or "Aucun établissement trouvé à proximité."

        user_prompt = (
            f"Diagnostic : {result.diagnostic}\n"
            f"Spécialité : {result.specialite}\n"
            f"Sévérité : {result.severite}\n"
            f"Médicaments : {', '.join(result.medicaments_cles)}\n"
            f"Établissements proches :\n{etabs_text}\n"
            "Explique ce diagnostic au patient de façon claire et rassurante."
        )
        explication = await ollama_client.generate(user_prompt, RESPONSE_SYSTEM)

        return DiagnosticAnswerResponse(
            diagnostic=result.diagnostic,
            specialite=result.specialite,
            severite=result.severite,
            explication=explication.strip(),
            medicaments=result.medicaments_cles,
            etablissements=etablissements,
        )


def _default_questions() -> list[ClarificationQuestion]:
    return [
        ClarificationQuestion(
            id="q1",
            texte="Depuis combien de temps avez-vous ces symptômes ?",
            type="radio",
            options=["Moins de 24h", "1-3 jours", "Plus de 3 jours"],
        ),
        ClarificationQuestion(
            id="q2",
            texte="Avez-vous de la fièvre ?",
            type="radio",
            options=["Oui", "Non", "Je ne sais pas"],
        ),
    ]


def _fallback_diagnosis(specialites: list[str]):
    from app.services.decision_tree import DiagnosisResult
    specialite = specialites[0] if specialites else "medecine_generale"
    return DiagnosisResult(
        diagnostic="consultation_medicale_recommandee",
        specialite=specialite,
        severite="modere",
        medicaments_cles=[],
    )


diagnostic_engine = DiagnosticEngine()
