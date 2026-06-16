from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, JSON, Index
from sqlalchemy.orm import relationship

from app.database import Base


class TransactionType(PyEnum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(Float, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    to_account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    tags = Column(JSON, nullable=True, default=list)
    note = Column(String(1000), nullable=True)
    transacted_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    account = relationship("Account", foreign_keys=[account_id], back_populates="transactions_from")
    to_account = relationship("Account", foreign_keys=[to_account_id], back_populates="transactions_to")
    category = relationship("Category", back_populates="transactions")

    __table_args__ = (
        Index("ix_transactions_account_date", "account_id", "transacted_at"),
        Index("ix_transactions_category_date", "category_id", "transacted_at"),
    )
