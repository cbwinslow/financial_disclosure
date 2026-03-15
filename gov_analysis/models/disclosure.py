from sqlalchemy import Column, Integer, String, DateTime, Date, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from gov_analysis.db.database import Base
from datetime import datetime


class FinancialDisclosure(Base):
    __tablename__ = "financial_disclosures"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)

    filing_type = Column(String(100))
    filing_year = Column(Integer, nullable=False)
    filed_date = Column(Date)

    document_url = Column(String(1000))
    pdf_url = Column(String(1000))

    raw_data = Column(JSONB)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    member = relationship("Member", back_populates="disclosures")

    __table_args__ = (Index("ix_disclosure_member_year", "member_id", "filing_year"),)


class DisclosureAsset(Base):
    __tablename__ = "disclosure_assets"

    id = Column(Integer, primary_key=True)
    disclosure_id = Column(Integer, ForeignKey("financial_disclosures.id"), nullable=False)

    asset_name = Column(String(500))
    asset_type = Column(String(100))

    value_lower = Column(String(20))
    value_upper = Column(String(20))
    value_estimated = Column(String(20))
    value_code = Column(String(5))

    income_lower = Column(String(20))
    income_upper = Column(String(20))
    income_code = Column(String(5))

    comments = Column(String(1000))

    created_at = Column(DateTime, default=datetime.utcnow)


class DisclosureTransaction(Base):
    __tablename__ = "disclosure_transactions"

    id = Column(Integer, primary_key=True)
    disclosure_id = Column(Integer, ForeignKey("financial_disclosures.id"), nullable=False)

    description = Column(String(1000))
    transaction_type = Column(String(50))

    date = Column(Date)

    ticker = Column(String(10))
    amount_lower = Column(String(20))
    amount_upper = Column(String(20))

    created_at = Column(DateTime, default=datetime.utcnow)
