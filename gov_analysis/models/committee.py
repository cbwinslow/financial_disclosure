from sqlalchemy import Column, Integer, String, DateTime, Date, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship
from gov_analysis.db.database import Base
from datetime import datetime


class Committee(Base):
    __tablename__ = "congress_committees"

    id = Column(Integer, primary_key=True)
    gov_track_id = Column(String(20), unique=True, index=True)
    name = Column(String(500), nullable=False)
    chamber = Column(String(10))
    committee_type = Column(String(50))
    subcommittee = Column(Boolean, default=False)
    parent_committee_id = Column(Integer, ForeignKey("congress_committees.id"))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    members = relationship("CommitteeMembership", back_populates="committee")


class CommitteeMembership(Base):
    __tablename__ = "committee_memberships"

    id = Column(Integer, primary_key=True)
    committee_id = Column(Integer, ForeignKey("congress_committees.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)

    role = Column(String(50))
    start_date = Column(Date)
    end_date = Column(Date)

    created_at = Column(DateTime, default=datetime.utcnow)

    committee = relationship("Committee", back_populates="members")
    member = relationship("Member")
