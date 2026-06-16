from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.account import Account, AccountType
from app.repositories.account_repo import AccountRepository
from app.schemas.account import AccountCreate, AccountUpdate, AccountOut


class AccountService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AccountRepository(db)

    def create_account(self, data: AccountCreate) -> Account:
        if data.type == AccountType.CREDIT_CARD:
            if data.credit_limit is None or data.credit_limit <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="信用卡账户必须设置有效的信用额度",
                )
            if data.initial_balance < 0:
                raise HTTPException(
                    status_code=400,
                    detail="信用卡初始余额（已消费金额）不能为负数",
                )
        else:
            if data.initial_balance < 0:
                raise HTTPException(
                    status_code=400,
                    detail="资产账户初始余额不能为负数",
                )

        account = self.repo.create(data)
        self.db.commit()
        self.db.refresh(account)
        return account

    def get_account(self, account_id: int) -> Account:
        account = self.repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail="账户不存在")
        return account

    def list_accounts(self, account_type: Optional[AccountType] = None) -> List[Account]:
        if account_type:
            return self.repo.list_by_type(account_type)
        return self.repo.list_all()

    def update_account(self, account_id: int, data: AccountUpdate) -> Account:
        account = self.get_account(account_id)

        if data.credit_limit is not None:
            if account.type != AccountType.CREDIT_CARD:
                raise HTTPException(
                    status_code=400,
                    detail="只有信用卡账户可以设置信用额度",
                )
            if data.credit_limit <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="信用额度必须大于0",
                )

        account = self.repo.update(account, data)
        self.db.commit()
        self.db.refresh(account)
        return account

    def delete_account(self, account_id: int) -> None:
        account = self.get_account(account_id)
        self.repo.delete(account)
        self.db.commit()
