import uuid

from sqlalchemy import Column, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from pgvector.sqlalchemy import Vector

from app.models.base import Base


class MedicalKnowledge(Base):
    __tablename__ = "medical_knowledge"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(768), nullable=False)
    metadata = Column(JSONB, nullable=False, default=dict)
    source = Column(Text, nullable=False)
