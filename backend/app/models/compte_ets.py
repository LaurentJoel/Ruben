import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class CompteEts(Base):
    __tablename__ = "comptes_ets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    etablissement_id = Column(UUID(as_uuid=True), ForeignKey("etablissements.id", ondelete="CASCADE"), nullable=False)
    email = Column(Text, unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    must_change_password = Column(Boolean, nullable=False, default=True)
    failed_attempts = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    etablissement = relationship("Etablissement", back_populates="compte")
