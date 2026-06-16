from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field

from app.models.transaction import TransactionType


class TransactionBase(BaseModel):
    type: TransactionType
    amount: float = Field(..., gt=0)
    account_id: int
    to_account_id: Optional[int] = None
    category_id: Optional[int] = None
    tags: List[str] = []
    note: Optional[str] = None
    transacted_at: datetime = Field(default_factory=datetime.utcnow)


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    category_id: Optional[int] = None
    tags: Optional[List[str]] = None
    note: Optional[str] = None
    transacted_at: Optional[datetime] = None


class TransactionOut(TransactionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransactionWithDetails(TransactionOut):
    account_name: Optional[str] = None
    to_account_name: Optional[str] = None
    category_name: Optional[str] = None
