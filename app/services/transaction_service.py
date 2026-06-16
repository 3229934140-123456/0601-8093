from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.account import AccountType
from app.models.transaction import Transaction, TransactionType
from app.models.category import CategoryType
from app.repositories.transaction_repo import TransactionRepository
from app.repositories.account_repo import AccountRepository
from app.repositories.category_repo import CategoryRepository
from app.repositories.budget_repo import BudgetRepository
from app.repositories.stats_repo import MonthlyStatsRepository
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.schemas.stats import BudgetAlert


class TransactionService:
    def __init__(self, db: Session):
        self.db = db
        self.transaction_repo = TransactionRepository(db)
        self.account_repo = AccountRepository(db)
        self.category_repo = CategoryRepository(db)
        self.budget_repo = BudgetRepository(db)
        self.stats_repo = MonthlyStatsRepository(db)

    def _get_account_safely(self, account_id: int) -> Any:
        account = self.account_repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"账户 {account_id} 不存在")
        return account

    def _get_category_safely(self, category_id: int) -> Any:
        category = self.category_repo.get_by_id(category_id)
        if not category:
            raise HTTPException(status_code=404, detail=f"分类 {category_id} 不存在")
        return category

    def _calculate_account_delta(
        self, account_type: AccountType, tx_type: TransactionType, is_source: bool
    ) -> float:
        if tx_type == TransactionType.TRANSFER:
            if account_type == AccountType.CREDIT_CARD:
                return 1.0 if is_source else -1.0
            else:
                return -1.0 if is_source else 1.0

        if account_type == AccountType.CREDIT_CARD:
            if tx_type == TransactionType.INCOME:
                return -1.0
            else:
                return 1.0
        else:
            if tx_type == TransactionType.INCOME:
                return 1.0
            else:
                return -1.0

    def _validate_transaction(self, data: TransactionCreate) -> None:
        if data.type == TransactionType.TRANSFER:
            if not data.to_account_id:
                raise HTTPException(status_code=400, detail="转账必须指定目标账户")
            if data.account_id == data.to_account_id:
                raise HTTPException(status_code=400, detail="转账源账户和目标账户不能相同")
            if data.category_id is not None:
                raise HTTPException(status_code=400, detail="转账不应指定分类")

            self._get_account_safely(data.account_id)
            self._get_account_safely(data.to_account_id)

        else:
            if data.to_account_id is not None:
                raise HTTPException(status_code=400, detail="非转账交易不应指定目标账户")
            if not data.category_id:
                raise HTTPException(status_code=400, detail="收支交易必须指定分类")

            self._get_account_safely(data.account_id)
            category = self._get_category_safely(data.category_id)

            if data.type == TransactionType.INCOME and category.type != CategoryType.INCOME:
                raise HTTPException(status_code=400, detail="收入交易必须使用收入分类")
            if data.type == TransactionType.EXPENSE and category.type != CategoryType.EXPENSE:
                raise HTTPException(status_code=400, detail="支出交易必须使用支出分类")

            account = self._get_account_safely(data.account_id)
            if account.type != AccountType.CREDIT_CARD:
                expected_delta = self._calculate_account_delta(account.type, data.type, True)
                new_balance = account.balance + expected_delta * data.amount
                if new_balance < 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"账户余额不足，当前余额: {account.balance}, 交易金额: {data.amount}",
                    )

    def _update_monthly_stats(
        self,
        transacted_at: datetime,
        tx_type: TransactionType,
        amount: float,
        category_id: Optional[int],
        account_id: int,
        to_account_id: Optional[int],
        reverse: bool = False,
    ) -> None:
        sign = -1.0 if reverse else 1.0
        year = transacted_at.year
        month = transacted_at.month

        income_delta = 0.0
        expense_delta = 0.0
        transfer_out_delta = 0.0
        transfer_in_delta = 0.0

        if tx_type == TransactionType.INCOME:
            income_delta = amount * sign
        elif tx_type == TransactionType.EXPENSE:
            expense_delta = amount * sign
        elif tx_type == TransactionType.TRANSFER:
            transfer_out_delta = amount * sign
            transfer_in_delta = amount * sign

        count_delta = 1 if not reverse else -1

        if tx_type == TransactionType.TRANSFER:
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=None, account_id=account_id,
                transfer_out_delta=transfer_out_delta, count_delta=count_delta,
            )
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=None, account_id=to_account_id,
                transfer_in_delta=transfer_in_delta, count_delta=0,
            )
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=None, account_id=None,
                transfer_out_delta=transfer_out_delta,
                transfer_in_delta=transfer_in_delta,
                count_delta=count_delta,
            )
        else:
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=category_id, account_id=None,
                income_delta=income_delta, expense_delta=expense_delta, count_delta=count_delta,
            )
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=None, account_id=account_id,
                income_delta=income_delta, expense_delta=expense_delta, count_delta=count_delta,
            )
            self.stats_repo.create_or_update(
                year=year, month=month,
                category_id=None, account_id=None,
                income_delta=income_delta, expense_delta=expense_delta, count_delta=count_delta,
            )

    def _check_budget_alert(
        self, category_id: int, transacted_at: datetime, amount: float
    ) -> Optional[BudgetAlert]:
        year = transacted_at.year
        month = transacted_at.month

        budget = self.budget_repo.get_by_category_and_month(category_id, year, month)
        if not budget:
            return None

        stats = self.stats_repo.get(year, month, category_id=category_id, account_id=None)
        spent_amount = stats.expense_total if stats else 0.0
        new_spent = spent_amount + amount

        remaining = budget.amount - new_spent
        is_over = remaining < 0
        percentage = (new_spent / budget.amount * 100) if budget.amount > 0 else 0

        category = self.category_repo.get_by_id(category_id)
        category_name = category.name if category else "未知分类"

        if is_over:
            message = f"超支警告：{category_name}已超出预算 {abs(remaining):.2f} 元（预算: {budget.amount:.2f}, 已支出: {new_spent:.2f}）"
        elif percentage >= 80:
            message = f"预算提醒：{category_name}已使用预算的 {percentage:.1f}%（预算: {budget.amount:.2f}, 剩余: {remaining:.2f}）"
        else:
            return None

        return BudgetAlert(
            category_id=category_id,
            category_name=category_name,
            budget_amount=budget.amount,
            spent_amount=new_spent,
            remaining_amount=remaining,
            is_over_budget=is_over,
            spent_percentage=percentage,
            message=message,
        )

    def create_transaction(
        self, data: TransactionCreate
    ) -> Tuple[Transaction, Optional[BudgetAlert]]:
        self._validate_transaction(data)

        budget_alert = None

        try:
            source_account = self._get_account_safely(data.account_id)
            source_delta = self._calculate_account_delta(source_account.type, data.type, True)
            self.account_repo.update_balance(source_account, source_delta * data.amount)

            if data.type == TransactionType.TRANSFER:
                target_account = self._get_account_safely(data.to_account_id)
                target_delta = self._calculate_account_delta(target_account.type, data.type, False)
                self.account_repo.update_balance(target_account, target_delta * data.amount)

            if data.type == TransactionType.EXPENSE and data.category_id:
                budget_alert = self._check_budget_alert(data.category_id, data.transacted_at, data.amount)

            transaction = self.transaction_repo.create(data)

            self._update_monthly_stats(
                transacted_at=data.transacted_at,
                tx_type=data.type,
                amount=data.amount,
                category_id=data.category_id,
                account_id=data.account_id,
                to_account_id=data.to_account_id,
            )

            self.db.commit()
            self.db.refresh(transaction)
            return transaction, budget_alert

        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"创建交易失败: {str(e)}")

    def get_transaction(self, transaction_id: int) -> Transaction:
        transaction = self.transaction_repo.get_by_id(transaction_id)
        if not transaction:
            raise HTTPException(status_code=404, detail="交易记录不存在")
        return transaction

    def list_transactions(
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
        return self.transaction_repo.list(
            account_id=account_id,
            category_id=category_id,
            type=type,
            start_date=start_date,
            end_date=end_date,
            tag=tag,
            skip=skip,
            limit=limit,
        )

    def update_transaction(
        self, transaction_id: int, data: TransactionUpdate
    ) -> Tuple[Transaction, Optional[BudgetAlert]]:
        transaction = self.get_transaction(transaction_id)

        old_type = transaction.type
        old_amount = transaction.amount
        old_category_id = transaction.category_id
        old_account_id = transaction.account_id
        old_to_account_id = transaction.to_account_id
        old_transacted_at = transaction.transacted_at

        budget_alert = None

        try:
            self._update_monthly_stats(
                transacted_at=old_transacted_at,
                tx_type=old_type,
                amount=old_amount,
                category_id=old_category_id,
                account_id=old_account_id,
                to_account_id=old_to_account_id,
                reverse=True,
            )

            source_account = self._get_account_safely(old_account_id)
            old_source_delta = self._calculate_account_delta(source_account.type, old_type, True)
            self.account_repo.update_balance(source_account, -old_source_delta * old_amount)

            if old_type == TransactionType.TRANSFER and old_to_account_id:
                target_account = self._get_account_safely(old_to_account_id)
                old_target_delta = self._calculate_account_delta(target_account.type, old_type, False)
                self.account_repo.update_balance(target_account, -old_target_delta * old_amount)

            updated = self.transaction_repo.update(transaction, data)

            new_type = updated.type
            new_amount = updated.amount
            new_category_id = updated.category_id
            new_account_id = updated.account_id
            new_to_account_id = updated.to_account_id
            new_transacted_at = updated.transacted_at

            new_source_account = self._get_account_safely(new_account_id)
            new_source_delta = self._calculate_account_delta(new_source_account.type, new_type, True)
            new_balance = new_source_account.balance + new_source_delta * new_amount
            if new_source_account.type != AccountType.CREDIT_CARD and new_balance < 0:
                self.db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"账户余额不足，当前余额: {new_source_account.balance}, 交易金额: {new_amount}",
                )
            self.account_repo.update_balance(new_source_account, new_source_delta * new_amount)

            if new_type == TransactionType.TRANSFER and new_to_account_id:
                new_target_account = self._get_account_safely(new_to_account_id)
                new_target_delta = self._calculate_account_delta(new_target_account.type, new_type, False)
                self.account_repo.update_balance(new_target_account, new_target_delta * new_amount)

            if new_type == TransactionType.EXPENSE and new_category_id:
                budget_alert = self._check_budget_alert(new_category_id, new_transacted_at, new_amount)

            self._update_monthly_stats(
                transacted_at=new_transacted_at,
                tx_type=new_type,
                amount=new_amount,
                category_id=new_category_id,
                account_id=new_account_id,
                to_account_id=new_to_account_id,
            )

            self.db.commit()
            self.db.refresh(updated)
            return updated, budget_alert

        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"更新交易失败: {str(e)}")

    def delete_transaction(self, transaction_id: int) -> None:
        transaction = self.get_transaction(transaction_id)

        try:
            source_account = self._get_account_safely(transaction.account_id)
            source_delta = self._calculate_account_delta(source_account.type, transaction.type, True)
            self.account_repo.update_balance(source_account, -source_delta * transaction.amount)

            if transaction.type == TransactionType.TRANSFER and transaction.to_account_id:
                target_account = self._get_account_safely(transaction.to_account_id)
                target_delta = self._calculate_account_delta(target_account.type, transaction.type, False)
                self.account_repo.update_balance(target_account, -target_delta * transaction.amount)

            self._update_monthly_stats(
                transacted_at=transaction.transacted_at,
                tx_type=transaction.type,
                amount=transaction.amount,
                category_id=transaction.category_id,
                account_id=transaction.account_id,
                to_account_id=transaction.to_account_id,
                reverse=True,
            )

            self.transaction_repo.delete(transaction)
            self.db.commit()

        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"删除交易失败: {str(e)}")
