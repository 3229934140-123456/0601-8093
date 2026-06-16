from sqlalchemy import Column, Integer, Float, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship

from app.database import Base


class MonthlyStats(Base):
    __tablename__ = "monthly_stats"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=True)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=True)
    income_total = Column(Float, nullable=False, default=0.0)
    expense_total = Column(Float, nullable=False, default=0.0)
    transfer_out_total = Column(Float, nullable=False, default=0.0)
    transfer_in_total = Column(Float, nullable=False, default=0.0)
    transaction_count = Column(Integer, nullable=False, default=0)

    category = relationship("Category")
    account = relationship("Account")

    __table_args__ = (
        UniqueConstraint("year", "month", "category_id", "account_id", name="uq_monthly_stats_composite"),
        Index("ix_monthly_stats_year_month", "year", "month"),
    )
