from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    Numeric,
    ForeignKey,
    Index,
    Enum as SQLEnum,
)
from sqlalchemy.orm import relationship
from gov_analysis.db.database import Base
import enum
from datetime import datetime


class TransactionType(enum.Enum):
    BUY = "buy"
    SELL = "sell"
    EXCHANGE = "exchange"
    GRANT = "grant"
    OTHER = "other"


class StockTransaction(Base):
    __tablename__ = "stock_transactions"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)

    transaction_date = Column(Date, nullable=False)
    filed_date = Column(Date, nullable=False)

    ticker = Column(String(10), index=True)
    security_name = Column(String(500))
    security_type = Column(String(50))

    transaction_type = Column(SQLEnum(TransactionType), nullable=False)

    amount_lower = Column(Numeric(15, 2))
    amount_upper = Column(Numeric(15, 2))
    amount_estimated = Column(Numeric(15, 2))

    owner = Column(String(20))
    asset_description = Column(String(1000))

    source_url = Column(String(1000))
    source = Column(String(100))

    cap_gains_2024 = Column(Numeric(15, 2))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    member = relationship("Member", back_populates="transactions", foreign_keys=[member_id])

    __table_args__ = (
        Index("ix_transaction_member_date", "member_id", "transaction_date"),
        Index("ix_transaction_ticker_date", "ticker", "transaction_date"),
    )
