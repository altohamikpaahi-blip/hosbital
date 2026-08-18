# reports.py
from database.db_manager import DBManager

class FinancialReports:
    def __init__(self):
        self.db = DBManager()

    def get_daily_stats(self):
        """جلب إحصائيات اليوم (عدد الفواتير وإجمالي الدخل)"""
        cursor = self.db.connect()
        # 1. عدد فواتير اليوم
        cursor.execute("SELECT COUNT(*) as count FROM journal_entries WHERE date(entry_date) = date('now')")
        bills_count = cursor.fetchone()['count']

        # 2. إجمالي دخل اليوم (من حساب الخزينة 101)
        cursor.execute("""
            SELECT SUM(debit) as income FROM journal_items i
            JOIN journal_entries e ON i.entry_id = e.id
            WHERE i.account_code = 101 AND date(e.entry_date) = date('now')
        """)
        daily_income = cursor.fetchone()['income'] or 0.0

        return bills_count, daily_income

    def get_total_balances(self):
        """جلب إجمالي النقدية وإجمالي الإيرادات الكلية"""
        cash = self.db.get_account_balance(101)
        
        cursor = self.db.connect()
        cursor.execute("SELECT code FROM accounts WHERE type = 'Income'")
        revenue_accounts = cursor.fetchall()
        total_revenue = sum(self.db.get_account_balance(acc['code']) for acc in revenue_accounts)
        
        return cash, total_revenue