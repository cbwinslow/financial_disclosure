from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    Numeric,
    ForeignKey,
    Index,
    Boolean,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from gov_analysis.db.database import Base
from datetime import datetime


class Committee(Base):
    __tablename__ = "committees"

    id = Column(Integer, primary_key=True)
    fec_id = Column(String(20), unique=True, index=True)
    name = Column(String(500), nullable=False)
    designation = Column(String(10))
    committee_type = Column(String(10))
    party = Column(String(3))
    state = Column(String(2))
    city = Column(String(100))
    zip_code = Column(String(20))
    organization_type = Column(String(50))

    candidate_id = Column(Integer, ForeignKey("members.id"))

    total_receipts = Column(Numeric(15, 2))
    total_disbursements = Column(Numeric(15, 2))
    cash_on_hand = Column(Numeric(15, 2))
    debts = Column(Numeric(15, 2))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Donation(Base):
    __tablename__ = "donations"

    id = Column(Integer, primary_key=True)

    member_id = Column(Integer, ForeignKey("members.id"))
    committee_id = Column(Integer, ForeignKey("committees.id"))

    donor_id = Column(Integer, ForeignKey("members.id"))

    amount = Column(Numeric(12, 2), nullable=False)

    recipient_name = Column(String(200))
    donor_name = Column(String(200))

    donation_date = Column(Date)
    filing_date = Column(Date)

    contribution_type = Column(String(50))
    contribution_for = Column(String(200))

    employer = Column(String(200))
    occupation = Column(String(200))

    city = Column(String(100))
    state = Column(String(2))
    zip_code = Column(String(20))

    is_individual = Column(Boolean, default=True)
    is_pac = Column(Boolean, default=False)
    is_party = Column(Boolean, default=False)
    is_super_pac = Column(Boolean, default=False)

    filing_id = Column(String(50))
    transaction_id = Column(String(50))

    raw_data = Column(JSONB)

    created_at = Column(DateTime, default=datetime.utcnow)

    member = relationship("Member", back_populates="donations_received", foreign_keys=[member_id])
    donor_member = relationship("Member", back_populates="donations_made", foreign_keys=[donor_id])
    committee = relationship("Committee")

    __table_args__ = (
        Index("ix_donation_member_date", "member_id", "donation_date"),
        Index("ix_donation_committee_date", "committee_id", "donation_date"),
        Index("ix_donation_amount", "amount"),
    )
