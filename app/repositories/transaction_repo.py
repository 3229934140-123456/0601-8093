from datetime import datetime
from typing import List, Optional

from sqlalchemy import and_, or_, func
from sqlalchemy.orm import Session

from app.models.transaction import Transaction, TransactionType
from app.schemas.transaction import TransactionCreate, TransactionUpdate


class TransactionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: TransactionCreate) -> Transaction:
        transaction = Transaction(
            type=data.type,
            amount=data.amount,
            account_id=data.account_id,
            to_account_id=data.to_account_id,
            category_id=data.category_id,
            tags=data.tags if data.tags else [],
            note=data.note,
            transacted_at=data.transacted_at,
        )
        self.db.add(transaction)
        self.db.flush()
        self.db.refresh(transaction)
        return transaction

    def get_by_id(self, transaction_id: int) -> Optional[Transaction]:
        return self.db.query(Transaction).filter(Transaction.id == transaction_id).first()

    def list(
        self,
        account_id: Optional[int] = None,
        category_id: Optional[int] = None,
        type: Optional[TransactionType] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        tag: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Transaction]:
        query = self.db.query(Transaction)

        if account_id is not None:
            query = query.filter(
                or_(Transaction.account_id == account_id, Transaction.to_account_id == account_id)
            )
        if category_id is not None:
            query = query.filter(Transaction.category_id == category_id)
        if type is not None:
            query = query.filter(Transaction.type == type)
        if start_date is not None:
            query = query.filter(Transaction.transacted_at >= start_date)
        if end_date is not None:
            query = query.filter(Transaction.transacted_at <= end_date)
        if tag is not None:
            je = func.json_each(Transaction.tags).table_valued("value", joins_to=Transaction)
            query = query.filter(je.c.value == tag)

        query = query.order_by(Transaction.transacted_at.desc())
        return query.offset(skip).limit(limit).all()

    def list_by_month(self, year: int, month: int) -> List[Transaction]:
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)
        return (
            self.db.query(Transaction)
            .filter(and_(Transaction.transacted_at >= start, Transaction.transacted_at < end))
            .order_by(Transaction.transacted_at.desc())
            .all()
        )

    def list_by_category_and_month(
        self, category_id: int, year: int, month: int
    ) -> List[Transaction]:
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)
        return (
            self.db.query(Transaction)
            .filter(
                and_(
                    Transaction.category_id == category_id,
                    Transaction.transacted_at >= start,
                    Transaction.transacted_at < end,
                    Transaction.type == TransactionType.EXPENSE,
                )
            )
            .all()
        )

    def update(self, transaction: Transaction, data: TransactionUpdate) -> Transaction:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(transaction, key, value)
        self.db.flush()
        self.db.refresh(transaction)
        return transaction

    def delete(self, transaction: Transaction) -> None:
        self.db.delete(transaction)
        self.db.flush()
