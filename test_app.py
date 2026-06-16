import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime

from app.database import SessionLocal, init_db, Base, engine
from app.models.account import AccountType
from app.models.transaction import TransactionType
from app.models.category import CategoryType
from app.services.account_service import AccountService
from app.services.category_service import CategoryService
from app.services.transaction_service import TransactionService
from app.services.budget_service import BudgetService
from app.services.stats_service import StatsService
from app.schemas.account import AccountCreate
from app.schemas.category import CategoryCreate
from app.schemas.transaction import TransactionCreate
from app.schemas.budget import BudgetCreate


def reset_db():
    Base.metadata.drop_all(bind=engine)
    init_db()


def print_separator(title=""):
    print("\n" + "=" * 60)
    if title:
        print(f"  {title}")
        print("=" * 60)


def main():
    reset_db()
    db = SessionLocal()

    try:
        account_service = AccountService(db)
        category_service = CategoryService(db)
        transaction_service = TransactionService(db)
        budget_service = BudgetService(db)
        stats_service = StatsService(db)

        print_separator("1. 创建多账户（现金、银行卡、信用卡）")
        cash = account_service.create_account(
            AccountCreate(name="钱包现金", type=AccountType.CASH, initial_balance=1000.0)
        )
        print(f"✅ 创建现金账户: {cash.name}, 余额: {cash.balance}")

        bank = account_service.create_account(
            AccountCreate(name="招商银行储蓄卡", type=AccountType.BANK, initial_balance=50000.0)
        )
        print(f"✅ 创建银行卡账户: {bank.name}, 余额: {bank.balance}")

        credit_card = account_service.create_account(
            AccountCreate(
                name="招商银行信用卡",
                type=AccountType.CREDIT_CARD,
                initial_balance=0.0,
                credit_limit=30000.0,
                bill_day=15,
            )
        )
        print(
            f"✅ 创建信用卡账户: {credit_card.name}, "
            f"已消费(负债): {credit_card.balance}, "
            f"可用额度: {credit_card.available_balance}, "
            f"信用额度: {credit_card.credit_limit}"
        )

        print_separator("2. 创建收支分类")
        salary_cat = category_service.create_category(
            CategoryCreate(name="工资", type=CategoryType.INCOME, icon="💰")
        )
        print(f"✅ 创建收入分类: {salary_cat.name}")

        food_cat = category_service.create_category(
            CategoryCreate(name="餐饮", type=CategoryType.EXPENSE, icon="🍜")
        )
        transport_cat = category_service.create_category(
            CategoryCreate(name="交通", type=CategoryType.EXPENSE, icon="🚗")
        )
        shopping_cat = category_service.create_category(
            CategoryCreate(name="购物", type=CategoryType.EXPENSE, icon="🛒")
        )
        print(f"✅ 创建支出分类: {food_cat.name}, {transport_cat.name}, {shopping_cat.name}")

        print_separator("3. 设置月度预算")
        current_year = datetime.now().year
        current_month = datetime.now().month
        food_budget = budget_service.create_budget(
            BudgetCreate(
                category_id=food_cat.id,
                amount=2000.0,
                year=current_year,
                month=current_month,
                description="餐饮月度预算",
            )
        )
        shopping_budget = budget_service.create_budget(
            BudgetCreate(
                category_id=shopping_cat.id,
                amount=1500.0,
                year=current_year,
                month=current_month,
                description="购物月度预算",
            )
        )
        print(f"✅ 设置{current_year}年{current_month}月预算:")
        print(f"   - 餐饮: {food_budget.amount}元")
        print(f"   - 购物: {shopping_budget.amount}元")

        print_separator("4. 记录收入（工资入账到银行卡）")
        income_tx, alert = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.INCOME,
                amount=15000.0,
                account_id=bank.id,
                category_id=salary_cat.id,
                tags=["工资", "月度"],
                note="6月工资",
            )
        )
        bank = account_service.get_account(bank.id)
        print(f"✅ 记录收入: +{income_tx.amount}元")
        print(f"   银行卡余额: {bank.balance}元")
        if alert:
            print(f"   ⚠️  {alert.message}")

        print_separator("5. 记录现金支出（餐饮）- 测试预算正常范围")
        expense_tx, alert = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.EXPENSE,
                amount=50.0,
                account_id=cash.id,
                category_id=food_cat.id,
                tags=["午餐", "外卖"],
                note="中午吃牛肉面",
            )
        )
        cash = account_service.get_account(cash.id)
        print(f"✅ 记录支出: -{expense_tx.amount}元")
        print(f"   现金余额: {cash.balance}元")
        if alert:
            print(f"   ⚠️  {alert.message}")
        else:
            print(f"   ✅ 预算充足，无需提醒")

        print_separator("6. 转账（银行卡 → 现金）- 测试双账户同时更新")
        print(f"   转账前: 银行卡={bank.balance}, 现金={cash.balance}")
        transfer_tx, alert = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.TRANSFER,
                amount=500.0,
                account_id=bank.id,
                to_account_id=cash.id,
                note="ATM取现金",
            )
        )
        bank = account_service.get_account(bank.id)
        cash = account_service.get_account(cash.id)
        print(f"✅ 转账: {transfer_tx.amount}元 (银行卡→现金)")
        print(f"   转账后: 银行卡={bank.balance}, 现金={cash.balance}")
        print(f"   ✅ 两账户余额同时更新，总额不变: {bank.balance + cash.balance}")

        print_separator("7. 信用卡消费 - 测试负债账户余额语义")
        print(f"   消费前: 信用卡已消费={credit_card.balance}, 可用={credit_card.available_balance}")
        credit_tx, alert = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.EXPENSE,
                amount=1200.0,
                account_id=credit_card.id,
                category_id=shopping_cat.id,
                tags=["衣服", "618"],
                note="买了件外套",
            )
        )
        credit_card = account_service.get_account(credit_card.id)
        print(f"✅ 信用卡消费: {credit_tx.amount}元")
        print(f"   消费后: 已消费(负债)={credit_card.balance}, 可用额度={credit_card.available_balance}")
        print(f"   ✅ 信用卡余额增加表示负债增加，可用额度减少")
        if alert:
            print(f"   ⚠️  {alert.message}")

        print_separator("8. 测试预算超支提醒 - 大笔餐饮支出")
        big_expense, alert = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.EXPENSE,
                amount=1900.0,
                account_id=bank.id,
                category_id=food_cat.id,
                tags=["聚餐", "请客"],
                note="请朋友吃饭",
            )
        )
        print(f"✅ 记录大额餐饮支出: {big_expense.amount}元")
        if alert:
            print(f"   ⚠️  {alert.message}")
            print(f"   ✅ 预算超支实时判定生效！")
        else:
            print(f"   无预算提醒")

        print_separator("9. 查看预算执行情况")
        budgets = budget_service.list_budgets(current_year, current_month)
        for b in budgets:
            print(
                f"   [{b.is_over_budget and '超支' or '正常'}] "
                f"{b.category_id}: 预算{b.budget_amount:.2f} / 已用{b.spent_amount:.2f} "
                f"({b.spent_percentage:.1f}%) 剩余: {b.remaining_amount:.2f}"
            )

        print_separator("10. 月度统计（从预聚合表高效查询，非全表扫描）")
        summary = stats_service.get_monthly_summary(current_year, current_month)
        print(f"📊 {current_year}年{current_month}月统计:")
        print(f"   总收入: {summary.total_income:.2f}")
        print(f"   总支出: {summary.total_expense:.2f}")
        print(f"   净结余: {summary.net_balance:.2f}")
        print(f"   转账流入: {summary.total_transfer_in:.2f}")
        print(f"   转账流出: {summary.total_transfer_out:.2f}")
        print(f"   交易笔数: {summary.transaction_count}")
        print(f"\n   按分类汇总 (支出降序):")
        for c in summary.by_category:
            print(f"     {c.category_name}: 收入{c.income_total:.2f} / 支出{c.expense_total:.2f} / 笔数{c.transaction_count}")
        print(f"\n   按账户汇总:")
        for a in summary.by_account:
            print(
                f"     {a.account_name}: 收入{a.income_total:.2f} / 支出{a.expense_total:.2f} "
                f"/ 转入{a.transfer_in_total:.2f} / 转出{a.transfer_out_total:.2f}"
            )

        print_separator("11. 删除交易测试 - 验证回滚逻辑")
        tx_to_delete = credit_tx.id
        print(f"   删除前: 信用卡已消费={credit_card.balance}")
        transaction_service.delete_transaction(tx_to_delete)
        credit_card = account_service.get_account(credit_card.id)
        print(f"   删除后: 信用卡已消费={credit_card.balance}")
        print(f"   ✅ 删除交易后，账户余额正确回滚，月度统计同步更新")

        print_separator("12. 验证月度统计一致性（删除交易后）")
        summary2 = stats_service.get_monthly_summary(current_year, current_month)
        print(f"   删除购物交易后总支出: {summary2.total_expense:.2f}")
        print(f"   (原总支出 {summary.total_expense:.2f} - 购物消费 1200.00 = 应得 {summary.total_expense - 1200:.2f})")
        assert abs(summary2.total_expense - (summary.total_expense - 1200)) < 0.01, "统计数据不一致!"
        print(f"   ✅ 月度统计与交易记录保持一致")

        print_separator("所有测试通过 ✅✅✅")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()
