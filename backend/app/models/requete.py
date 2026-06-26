import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from geoalchemy2 import Geometry

from app.models.base import Base


class Requete(Base):
    __tablename__ = "requetes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prompt = Column(Text, nullable=False)
    tranche_age = Column(Text, nullable=False)
    sexe = Column(Text, nullable=False)
    localisation = Column(Geometry("Point", srid=4326), nullable=False)
    diagnostic = Column(Text, nullable=True)
    specialite_recommandee = Column(Text, nullable=True)
    severite = Column(Text, nullable=True)
    medicaments_suggeres = Column(JSONB, nullable=True)
    etablissement_recommande_id = Column(UUID(as_uuid=True), ForeignKey("etablissements.id"), nullable=True)
    conversation = Column(JSONB, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
