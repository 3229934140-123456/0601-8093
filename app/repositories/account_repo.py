from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.account import Account, AccountType
from app.schemas.account import AccountCreate, AccountUpdate


class AccountRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: AccountCreate) -> Account:
        account = Account(
            name=data.name,
            type=data.type,
            balance=data.initial_balance,
            currency=data.currency,
            credit_limit=data.credit_limit,
            bill_day=data.bill_day,
            description=data.description,
        )
        self.db.add(account)
        self.db.flush()
        return account

    def get_by_id(self, account_id: int) -> Optional[Account]:
        return self.db.query(Account).filter(Account.id == account_id).first()

    def list_all(self) -> List[Account]:
        return self.db.query(Account).order_by(Account.created_at.desc()).all()

    def list_by_type(self, account_type: AccountType) -> List[Account]:
        return (
            self.db.query(Account)
            .filter(Account.type == account_type)
            .order_by(Account.created_at.desc())
            .all()
        )

    def update(self, account: Account, data: AccountUpdate) -> Account:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(account, key, value)
        self.db.flush()
        return account

    def update_balance(self, account: Account, delta: float) -> Account:
        account.balance = account.balance + delta
        self.db.flush()
        return account

    def delete(self, account: Account) -> None:
        self.db.delete(account)
        self.db.flush()
