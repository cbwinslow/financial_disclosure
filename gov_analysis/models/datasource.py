from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from gov_analysis.db.database import Base
from datetime import datetime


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
