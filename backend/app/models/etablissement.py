import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from app.models.base import Base


class Etablissement(Base):
    __tablename__ = "etablissements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nom = Column(Text, nullable=False)
    type = Column(String, nullable=False)
    adresse = Column(Text, nullable=False)
    localisation = Column(Geometry("Point", srid=4326), nullable=False)
    telephone = Column(Text, nullable=True)
    email = Column(Text, unique=True, nullable=False)
    horaires = Column(JSONB, nullable=False, default=dict)
    statut = Column(String, nullable=False, default="en_attente")
    validated_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    compte = relationship("CompteEts", back_populates="etablissement", uselist=False)
    services = relationship("EtablissementService", back_populates="etablissement")


class Service(Base):
    __tablename__ = "services"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nom = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)

    etablissements = relationship("EtablissementService", back_populates="service")


class EtablissementService(Base):
    __tablename__ = "etablissement_services"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    etablissement_id = Column(UUID(as_uuid=True), ForeignKey("etablissements.id", ondelete="CASCADE"), nullable=False)
    service_id = Column(UUID(as_uuid=True), ForeignKey("services.id"), nullable=False)
    disponible = Column(Boolean, nullable=False, default=True)
    horaires_specifiques = Column(JSONB, nullable=True)

    etablissement = relationship("Etablissement", back_populates="services")
    service = relationship("Service", back_populates="etablissements")
