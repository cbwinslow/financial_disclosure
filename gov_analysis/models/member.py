from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    Numeric,
    Enum as SQLEnum,
    Boolean,
    Index,
)
from sqlalchemy.orm import relationship
from gov_analysis.db.database import Base
import enum
from datetime import datetime


class Chamber(enum.Enum):
    HOUSE = "house"
    SENATE = "senate"


class Party(enum.Enum):
    REPUBLICAN = "R"
    DEMOCRAT = "D"
    INDEPENDENT = "I"
    OTHER = "O"


class State(Base):
    __tablename__ = "states"

    code = Column(String(2), primary_key=True)
    name = Column(String(100), nullable=False)
    region = Column(String(20))
    division = Column(String(20))


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True)
    gov_track_id = Column(String(20), unique=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    middle_name = Column(String(100))
    suffix = Column(String(20))
    nickname = Column(String(100))

    chamber = Column(SQLEnum(Chamber), nullable=False)
    state = Column(String(2), nullable=False)
    district = Column(Integer)
    party = Column(SQLEnum(Party))

    office_address = Column(String(500))
    phone = Column(String(20))
    website = Column(String(500))
    email = Column(String(200))

    birth_date = Column(Date)
    birth_year = Column(Integer)

    google_entity_id = Column(String(100))
    wikidata_id = Column(String(50))
    twitter_id = Column(String(50))
    instagram_id = Column(String(50))
    youtube_id = Column(String(50))
    facebook = Column(String(100))

    os_id = Column(String(50))
    cid = Column(String(50))

    in_office = Column(Boolean, default=True)
    current_term_start = Column(Date)
    current_term_end = Column(Date)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("ix_member_name_state", "last_name", "first_name", "state"),
        Index("ix_member_chamber_state", "chamber", "state"),
    )

    transactions = relationship(
        "StockTransaction",
        back_populates="member",
        cascade="all, delete-orphan",
        foreign_keys="StockTransaction.member_id",
    )
    donations_received = relationship(
        "Donation",
        back_populates="member",
        foreign_keys="Donation.member_id",
        cascade="delete-orphan",
    )
    donations_made = relationship(
        "Donation",
        back_populates="donor_member",
        foreign_keys="Donation.donor_id",
        cascade="delete-orphan",
    )
    disclosures = relationship(
        "FinancialDisclosure", back_populates="member", cascade="delete-orphan"
    )
