import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from pgvector.sqlalchemy import Vector
from app.db.database import Base

class LiveJob(Base):
    __tablename__ = "live_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(150), nullable=False, index=True)
    company_name = Column(String(150), nullable=False)
    sector = Column(String(80), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    experience_level = Column(String(50), nullable=False)
    salary_range_inr = Column(String(80), nullable=True)
    qr_apply_url = Column(String(300), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class B2BLead(Base):
    __tablename__ = "b2b_leads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_type = Column(String(30), nullable=False)
    org_name = Column(String(200), nullable=False)
    contact_person = Column(String(120), nullable=True)
    contact_phone = Column(String(20), nullable=False)
    contact_email = Column(String(150), nullable=True)
    target_roles_or_streams = Column(Text, nullable=False)
    estimated_headcount = Column(Integer, nullable=False)
    status = Column(String(30), default="new")
    created_at = Column(DateTime, default=datetime.utcnow)


class CJNKnowledgeDoc(Base):
    __tablename__ = "cjn_knowledge_docs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category = Column(String(80), nullable=False, index=True)
    content = Column(Text, nullable=False)
    doc_metadata = Column(JSONB, default=dict)
    embedding = Column(Vector(768))

    __table_args__ = (
        Index(
            "ix_cjn_docs_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )