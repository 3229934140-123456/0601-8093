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

        print_separator("4. 验证数据持久化：重新查询列表，确认数据已落盘")
        all_accounts = account_service.list_accounts()
        print(f"   查询到 {len(all_accounts)} 个账户: {[a.name for a in all_accounts]}")
        all_categories = category_service.list_categories()
        print(f"   查询到 {len(all_categories)} 个分类: {[c.name for c in all_categories]}")
        all_budgets = budget_service.list_budgets(current_year, current_month)
        print(f"   查询到 {len(all_budgets)} 个预算")
        assert len(all_accounts) == 3, "账户数不对"
        assert len(all_categories) == 4, "分类数不对"
        assert len(all_budgets) == 2, "预算数不对"
        print(f"   ✅ 数据持久化验证通过")

        print_separator("5. 记录收入（工资入账到银行卡）")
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

        print_separator("6. 记录现金支出（餐饮）- 测试预算正常范围")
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

        print_separator("7. 转账（银行卡 → 现金）- 资产账户间转账")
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
        assert bank.balance == 64500.0, f"银行卡余额应为64500，实际{bank.balance}"
        assert cash.balance == 1450.0, f"现金余额应为1450，实际{cash.balance}"
        print(f"   ✅ 两账户余额同时更新，资产账户间转账正确")

        print_separator("8. 信用卡消费 - 测试负债账户支出语义")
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
        assert credit_card.balance == 1200.0, f"信用卡负债应为1200，实际{credit_card.balance}"
        assert credit_card.available_balance == 28800.0, f"可用额度应为28800，实际{credit_card.available_balance}"
        print(f"   ✅ 信用卡余额增加表示负债增加，可用额度减少")
        if alert:
            print(f"   ⚠️  {alert.message}")

        print_separator("9. 银行卡→信用卡还款 - 负债账户作为转账目标")
        print(f"   还款前: 银行卡={bank.balance}, 信用卡已消费={credit_card.balance}, 可用={credit_card.available_balance}")
        repay_tx, _ = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.TRANSFER,
                amount=500.0,
                account_id=bank.id,
                to_account_id=credit_card.id,
                note="还信用卡500元",
            )
        )
        bank = account_service.get_account(bank.id)
        credit_card = account_service.get_account(credit_card.id)
        print(f"✅ 还款: {repay_tx.amount}元 (银行卡→信用卡)")
        print(f"   还款后: 银行卡={bank.balance}, 信用卡已消费={credit_card.balance}, 可用={credit_card.available_balance}")
        assert bank.balance == 64000.0, f"银行卡余额应为64000，实际{bank.balance}"
        assert credit_card.balance == 700.0, f"信用卡负债应为700(1200-500)，实际{credit_card.balance}"
        assert credit_card.available_balance == 29300.0, f"可用额度应为29300，实际{credit_card.available_balance}"
        print(f"   ✅ 还款后信用卡负债下降、可用额度回升")

        print_separator("10. 信用卡→银行卡转出 - 负债账户作为转账源（取现/溢缴款退回）")
        print(f"   转出前: 银行卡={bank.balance}, 信用卡已消费={credit_card.balance}, 可用={credit_card.available_balance}")
        cash_advance_tx, _ = transaction_service.create_transaction(
            TransactionCreate(
                type=TransactionType.TRANSFER,
                amount=200.0,
                account_id=credit_card.id,
                to_account_id=bank.id,
                note="信用卡取现200元",
            )
        )
        bank = account_service.get_account(bank.id)
        credit_card = account_service.get_account(credit_card.id)
        print(f"✅ 信用卡转出: {cash_advance_tx.amount}元 (信用卡→银行卡)")
        print(f"   转出后: 银行卡={bank.balance}, 信用卡已消费={credit_card.balance}, 可用={credit_card.available_balance}")
        assert bank.balance == 64200.0, f"银行卡余额应为64200，实际{bank.balance}"
        assert credit_card.balance == 900.0, f"信用卡负债应为900(700+200)，实际{credit_card.balance}"
        assert credit_card.available_balance == 29100.0, f"可用额度应为29100，实际{credit_card.available_balance}"
        print(f"   ✅ 信用卡转出后负债增加、可用额度下降，两个账户都对得上")

        print_separator("11. 测试预算超支提醒 - 大笔餐饮支出")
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

        print_separator("12. 查看预算执行情况")
        budgets = budget_service.list_budgets(current_year, current_month)
        for b in budgets:
            status = "超支" if b.is_over_budget else "正常"
            print(
                f"   [{status}] "
                f"分类ID={b.category_id}: 预算{b.amount:.2f} / 已用{b.spent_amount:.2f} "
                f"({b.spent_percentage:.1f}%) 剩余: {b.remaining_amount:.2f}"
            )

        print_separator("13. 标签筛选测试 - 查找带'午餐'标签的记录")
        lunch_txs = transaction_service.list_transactions(tag="午餐")
        print(f"   查询标签'午餐'，返回 {len(lunch_txs)} 条记录")
        for t in lunch_txs:
            print(f"     - 金额: {t.amount}, 标签: {t.tags}, 备注: {t.note}")
        assert len(lunch_txs) == 1, f"午餐标签应返回1条，实际{len(lunch_txs)}"
        assert lunch_txs[0].note == "中午吃牛肉面", "午餐标签筛选结果不正确"
        print(f"   ✅ 标签筛选正确，不会混入没有该标签的记录")

        all_txs = transaction_service.list_transactions()
        no_tag_txs = [t for t in all_txs if t.type == TransactionType.TRANSFER]
        lunch_in_all = [t for t in all_txs if "午餐" in (t.tags or [])]
        print(f"   对照: 全部交易 {len(all_txs)} 条，其中转账 {len(no_tag_txs)} 条，含'午餐'标签 {len(lunch_in_all)} 条")
        assert len(lunch_in_all) == 1, "转账记录不应包含'午餐'标签"
        print(f"   ✅ 转账记录不会混入午餐标签筛选结果")

        print_separator("14. 月度统计（从预聚合表高效查询，非全表扫描）")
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

        print_separator("15. 删除交易测试 - 验证回滚逻辑")
        tx_to_delete = credit_tx.id
        print(f"   删除前: 信用卡已消费={credit_card.balance}")
        transaction_service.delete_transaction(tx_to_delete)
        credit_card = account_service.get_account(credit_card.id)
        print(f"   删除后: 信用卡已消费={credit_card.balance}")
        assert credit_card.balance == 900.0 - 1200.0 + 500.0 - 200.0 + 1200.0 - 1200.0, "余额计算有误"
        print(f"   ✅ 删除交易后，账户余额正确回滚，月度统计同步更新")

        print_separator("16. 验证月度统计一致性（删除交易后）")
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
