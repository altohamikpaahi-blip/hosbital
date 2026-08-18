# ui/accounting_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QTableWidget, 
                             QTableWidgetItem, QPushButton, QHeaderView)
from PySide6.QtCore import Qt
from database.db_manager import DBManager

class AccountingPage(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("⚖️ ميزان المراجعة والأرصدة")
        header.setStyleSheet("font-size: 20px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(header)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["كود الحساب", "اسم الحساب", "الرصيد الحالي"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        self.btn_refresh = QPushButton("تحديث الأرصدة 🔄")
        self.btn_refresh.setMinimumHeight(40)
        self.btn_refresh.clicked.connect(self.load_data)
        layout.addWidget(self.btn_refresh)

        self.load_data()

    def load_data(self):
        try:
            cursor = self.db.connect()
            cursor.execute("SELECT code, name FROM accounts")
            accounts = cursor.fetchall()
            
            self.table.setRowCount(0) # تنظيف الجدول
            for i, acc in enumerate(accounts):
                balance = self.db.get_account_balance(acc['code'])
                self.table.insertRow(i)
                self.table.setItem(i, 0, QTableWidgetItem(str(acc['code'])))
                self.table.setItem(i, 1, QTableWidgetItem(str(acc['name'])))
                
                bal_item = QTableWidgetItem(f"{balance:,.2f}")
                if balance > 0: bal_item.setForeground(Qt.darkGreen)
                self.table.setItem(i, 2, bal_item)
        except Exception as e:
            print(f"🚨 خطأ في تحميل جدول المحاسبة: {e}")