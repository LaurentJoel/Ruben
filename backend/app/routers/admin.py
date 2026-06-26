from __future__ import annotations

import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_superadmin
from app.schemas.admin import AdminStats
from app.services.stats import get_admin_stats, get_filtered_requetes

router = APIRouter(prefix="/admin", tags=["admin"])

MAX_EXPORT_BYTES = 50 * 1024 * 1024  # 50 MB


@router.get("/stats", response_model=AdminStats)
async def admin_stats(
    _admin=Depends(get_superadmin),
    db: AsyncSession = Depends(get_db),
):
    return await get_admin_stats(db)


@router.get("/requetes")
async def list_requetes(
    date_debut: datetime | None = Query(default=None),
    date_fin: datetime | None = Query(default=None),
    type_etablissement: str | None = Query(default=None),
    _admin=Depends(get_superadmin),
    db: AsyncSession = Depends(get_db),
):
    rows = await get_filtered_requetes(db, date_debut, date_fin, type_etablissement)
    return [
        {
            "id": str(r.id),
            "tranche_age": r.tranche_age,
            "sexe": r.sexe,
            "diagnostic": r.diagnostic,
            "specialite_recommandee": r.specialite_recommandee,
            "severite": r.severite,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/export/csv")
async def export_csv(
    date_debut: datetime | None = Query(default=None),
    date_fin: datetime | None = Query(default=None),
    type_etablissement: str | None = Query(default=None),
    _admin=Depends(get_superadmin),
    db: AsyncSession = Depends(get_db),
):
    rows = await get_filtered_requetes(db, date_debut, date_fin, type_etablissement)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "tranche_age", "sexe", "diagnostic", "specialite_recommandee", "severite", "created_at"])
    for r in rows:
        writer.writerow([r.id, r.tranche_age, r.sexe, r.diagnostic, r.specialite_recommandee, r.severite, r.created_at])

    content = output.getvalue().encode("utf-8")
    if len(content) > MAX_EXPORT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Export trop volumineux (> 50 Mo). Veuillez affiner les filtres.",
        )

    return StreamingResponse(
        io.BytesIO(content),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ruben_export.csv"},
    )


@router.get("/export/pdf")
async def export_pdf(
    date_debut: datetime | None = Query(default=None),
    date_fin: datetime | None = Query(default=None),
    _admin=Depends(get_superadmin),
    db: AsyncSession = Depends(get_db),
):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    stats = await get_admin_stats(db)
    rows = await get_filtered_requetes(db, date_debut, date_fin)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("RUBEN — Rapport d'activité", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Total requêtes : {stats.total_requetes}", styles["Normal"]))
    story.append(Paragraph(f"Utilisateurs uniques : {stats.utilisateurs_uniques}", styles["Normal"]))
    story.append(Spacer(1, 12))

    if stats.services_plus_recommandes:
        story.append(Paragraph("Services les plus recommandés :", styles["Heading2"]))
        data = [["Service", "Nombre"]] + [[s.service, s.count] for s in stats.services_plus_recommandes[:10]]
        t = Table(data)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ]))
        story.append(t)

    doc.build(story)
    pdf_bytes = buffer.getvalue()

    if len(pdf_bytes) > MAX_EXPORT_BYTES:
        raise HTTPException(status_code=400, detail="Export trop volumineux. Affinez les filtres.")

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=ruben_rapport.pdf"},
    )
