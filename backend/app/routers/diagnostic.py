from __future__ import annotations

import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_MakePoint, ST_SetSRID

from app.core.database import get_db
from app.models.requete import Requete
from app.schemas.diagnostic import (
    DiagnosticStartRequest,
    DiagnosticStartResponse,
    DiagnosticAnswerRequest,
    DiagnosticAnswerResponse,
)
from app.services.ollama_client import ollama_client, ServiceUnavailableError
from app.services.rag import rag_search, extract_candidates
from app.services.diagnostic_engine import diagnostic_engine

log = logging.getLogger(__name__)

router = APIRouter(prefix="/diagnostic", tags=["diagnostic"])


@router.post("/start", response_model=DiagnosticStartResponse)
async def start_diagnostic(req: DiagnosticStartRequest, db: AsyncSession = Depends(get_db)):
    try:
        embedding = await ollama_client.embed(req.prompt)
    except ServiceUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service IA temporairement indisponible. Réessayez dans quelques instants.",
        )

    docs = await rag_search(embedding, db)

    if not docs:
        # No documents above threshold — return informative message without questions
        session_id = uuid.uuid4()
        point = ST_SetSRID(ST_MakePoint(req.longitude, req.latitude), 4326)
        requete = Requete(
            id=session_id,
            prompt=req.prompt,
            tranche_age=req.tranche_age,
            sexe=req.sexe,
            localisation=point,
            conversation=[],
        )
        db.add(requete)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_200_OK,
            detail={
                "message": "Impossible d'identifier les symptômes décrits. "
                           "Veuillez reformuler en décrivant vos symptômes plus précisément.",
                "session_id": str(session_id),
                "questions": [],
            },
        )

    specialites = extract_candidates(docs)

    try:
        questions = await diagnostic_engine.generate_clarification_questions(req.prompt, specialites, db)
    except ServiceUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service IA temporairement indisponible.",
        )

    session_id = uuid.uuid4()
    point = ST_SetSRID(ST_MakePoint(req.longitude, req.latitude), 4326)
    requete = Requete(
        id=session_id,
        prompt=req.prompt,
        tranche_age=req.tranche_age,
        sexe=req.sexe,
        localisation=point,
        conversation=[{"role": "assistant", "content": [q.model_dump() for q in questions]}],
    )
    db.add(requete)
    await db.commit()

    return DiagnosticStartResponse(session_id=session_id, questions=questions)


@router.post("/answer", response_model=DiagnosticAnswerResponse)
async def answer_diagnostic(req: DiagnosticAnswerRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Requete).where(Requete.id == req.session_id))
    requete = result.scalar_one_or_none()
    if not requete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session introuvable")

    # Update conversation with user answers
    conversation = list(requete.conversation or [])
    conversation.append({"role": "user", "content": req.reponses})
    requete.conversation = conversation

    # Extract lat/lon from stored geometry
    lat_lon_res = await db.execute(
        __import__("sqlalchemy", fromlist=[""]).text(
            "SELECT ST_Y(localisation::geometry) AS lat, ST_X(localisation::geometry) AS lon "
            "FROM requetes WHERE id = :sid"
        ),
        {"sid": str(req.session_id)},
    )
    coords = lat_lon_res.first()
    lat = float(coords.lat) if coords else 0.0
    lon = float(coords.lon) if coords else 0.0

    try:
        response = await diagnostic_engine.run_full_diagnosis(
            original_prompt=requete.prompt,
            reponses=req.reponses,
            lat=lat,
            lon=lon,
            session=db,
        )
    except ServiceUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service IA temporairement indisponible.",
        )

    # Persist results
    requete.diagnostic = response.diagnostic
    requete.specialite_recommandee = response.specialite
    requete.severite = response.severite
    requete.medicaments_suggeres = response.medicaments
    if response.etablissements:
        requete.etablissement_recommande_id = response.etablissements[0].id

    conversation.append({"role": "assistant", "content": response.explication})
    requete.conversation = conversation
    await db.commit()

    return response
