from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.transaction import TransactionType
from app.schemas.transaction import TransactionCreate, TransactionUpdate, TransactionOut
from app.schemas.stats import BudgetAlert
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/api/transactions", tags=["交易记录"])


class TransactionCreateResponse(BaseModel):
    transaction: TransactionOut
    budget_alert: Optional[BudgetAlert] = None


@router.post("", response_model=TransactionCreateResponse, summary="创建交易记录")
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    service = TransactionService(db)
    transaction, alert = service.create_transaction(data)
    return TransactionCreateResponse(transaction=transaction, budget_alert=alert)


@router.get("", response_model=List[TransactionOut], summary="获取交易记录列表")
def list_transactions(
    account_id: Optional[int] = None,
    category_id: Optional[int] = None,
    type: Optional[TransactionType] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    tag: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    service = TransactionService(db)
    return service.list_transactions(
        account_id=account_id,
        category_id=category_id,
        type=type,
        start_date=start_date,
        end_date=end_date,
        tag=tag,
        skip=skip,
        limit=limit,
    )


@router.get("/{transaction_id}", response_model=TransactionOut, summary="获取交易记录详情")
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    service = TransactionService(db)
    return service.get_transaction(transaction_id)


@router.put("/{transaction_id}", response_model=TransactionCreateResponse, summary="更新交易记录")
def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
):
    service = TransactionService(db)
    transaction, alert = service.update_transaction(transaction_id, data)
    return TransactionCreateResponse(transaction=transaction, budget_alert=alert)


@router.delete("/{transaction_id}", summary="删除交易记录")
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    service = TransactionService(db)
    service.delete_transaction(transaction_id)
    return {"message": "删除成功"}
