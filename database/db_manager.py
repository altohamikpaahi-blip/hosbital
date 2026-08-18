# database/db_manager.py
import sqlite3
import os

class DBManager:
    """
    Singleton-style connection manager: يحتفظ باتصال واحد دائم بدل فتح
    اتصال جديد في كل استدعاء (كان بيسرّب Connections في النسخة السابقة).
    """
    _instance = None
    _conn = None

    def __new__(cls, db_name="hospital_local.db"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_connection(db_name)
        return cls._instance

    def _init_connection(self, db_name):
        self.db_path = db_name
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        # تفعيل الـ Foreign Keys — SQLite لا يفعّلها تلقائيًا لكل اتصال
        self._conn.execute("PRAGMA foreign_keys = ON")

    def connect(self):
        """يرجع cursor على نفس الاتصال الدائم (بدل فتح اتصال جديد)."""
        try:
            return self._conn.cursor()
        except Exception as e:
            print(f"🚨 فشل الاتصال بقاعدة البيانات: {e}")
            return None

    def execute_schema(self, schema_file):
        cursor = self.connect()
        if cursor:
            try:
                with open(schema_file, 'r', encoding='utf-8') as f:
                    self._conn.executescript(f.read())
                self.commit()
                print("✅ تم تهيئة الجداول بنجاح.")
            except Exception as e:
                print(f"❌ خطأ السكيما: {e}")
                self.rollback()

    def get_account_balance(self, account_code):
        """حساب الرصيد الحالي - منطق د. عاصم"""
        try:
            cursor = self.connect()
            cursor.execute("SELECT type FROM accounts WHERE code = ?", (account_code,))
            row = cursor.fetchone()
            if not row:
                return 0.0
            acc_type = row['type']

            cursor.execute("""
                SELECT SUM(debit) as total_debit, SUM(credit) as total_credit
                FROM journal_items WHERE account_code = ?
            """, (account_code,))
            totals = cursor.fetchone()
            debit = float(totals['total_debit'] or 0.0)
            credit = float(totals['total_credit'] or 0.0)

            if acc_type in ['Asset', 'Expense']:
                return debit - credit
            else:
                return credit - debit
        except Exception as e:
            print(f"🚨 خطأ في حساب الرصيد للحساب {account_code}: {e}")
            return 0.0

    def commit(self):
        if self._conn:
            self._conn.commit()

    def rollback(self):
        if self._conn:
            self._conn.rollback()

    def close(self):
        if self._conn:
            self._conn.close()
            DBManager._instance = None
