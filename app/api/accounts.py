from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.account import AccountType
from app.schemas.account import AccountCreate, AccountUpdate, AccountOut
from app.services.account_service import AccountService

router = APIRouter(prefix="/api/accounts", tags=["账户管理"])


@router.post("", response_model=AccountOut, summary="创建账户")
def create_account(data: AccountCreate, db: Session = Depends(get_db)):
    service = AccountService(db)
    return service.create_account(data)


@router.get("", response_model=List[AccountOut], summary="获取账户列表")
def list_accounts(
    type: Optional[AccountType] = None,
    db: Session = Depends(get_db),
):
    service = AccountService(db)
    return service.list_accounts(type)


@router.get("/{account_id}", response_model=AccountOut, summary="获取账户详情")
def get_account(account_id: int, db: Session = Depends(get_db)):
    service = AccountService(db)
    return service.get_account(account_id)


@router.put("/{account_id}", response_model=AccountOut, summary="更新账户")
def update_account(
    account_id: int,
    data: AccountUpdate,
    db: Session = Depends(get_db),
):
    service = AccountService(db)
    return service.update_account(account_id, data)


@router.delete("/{account_id}", summary="删除账户")
def delete_account(account_id: int, db: Session = Depends(get_db)):
    service = AccountService(db)
    service.delete_account(account_id)
    return {"message": "删除成功"}
