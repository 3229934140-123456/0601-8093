from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship

from app.database import Base


class AccountType(PyEnum):
    CASH = "cash"
    BANK = "bank"
    CREDIT_CARD = "credit_card"


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(Enum(AccountType), nullable=False)
    balance = Column(Float, nullable=False, default=0.0)
    currency = Column(String(10), nullable=False, default="CNY")
    credit_limit = Column(Float, nullable=True)
    bill_day = Column(Integer, nullable=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transactions_from = relationship(
        "Transaction",
        foreign_keys="Transaction.account_id",
        back_populates="account",
        cascade="all, delete-orphan",
    )
    transactions_to = relationship(
        "Transaction",
        foreign_keys="Transaction.to_account_id",
        back_populates="to_account",
        cascade="all, delete-orphan",
    )

    @property
    def available_balance(self) -> float:
        if self.type == AccountType.CREDIT_CARD and self.credit_limit is not None:
            return self.credit_limit - self.balance
        return self.balance
