from sqlalchemy import Column, Integer, String, DateTime, Date, Boolean, ForeignKey, Index, Float
from sqlalchemy.dialects.postgresql import JSONB
from gov_analysis.db.database import Base
from datetime import datetime


class EntityRelationship(Base):
    __tablename__ = "entity_relationships"

    id = Column(Integer, primary_key=True)

    source_type = Column(String(50), nullable=False)
    source_id = Column(Integer, nullable=False)

    target_type = Column(String(50), nullable=False)
    target_id = Column(Integer, nullable=False)

    relationship_type = Column(String(100), nullable=False)

    properties = Column(JSONB)
    confidence = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_entity_rel_source", "source_type", "source_id"),
        Index("ix_entity_rel_target", "target_type", "target_id"),
        Index("ix_entity_rel_type", "relationship_type"),
    )


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True)
    source_name = Column(String(100), nullable=False, unique=True)
    source_type = Column(String(50))
    api_endpoint = Column(String(500))
    api_key_env_var = Column(String(100))

    last_sync = Column(DateTime)
    record_count = Column(Integer, default=0)

    config = Column(JSONB)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
