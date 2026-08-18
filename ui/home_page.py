# ui/home_page.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt
from reports import FinancialReports

class HomePage(QWidget):
    def __init__(self):
        super().__init__()
        self.reports = FinancialReports()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(25)

        title = QLabel("📊 نظرة عامة على أداء المستشفى")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(title)

        # حاوية الكروت
        cards_layout = QHBoxLayout()

        # كرت 1: دخل اليوم
        bills_today, income_today = self.reports.get_daily_stats()
        self.card_today = self.create_stat_card("دخل اليوم", f"{income_today:,.2f} ج.س", "#27ae60")
        
        # كرت 2: الرصيد النقدي
        cash, _ = self.reports.get_total_balances()
        self.card_cash = self.create_stat_card("إجمالي الخزينة", f"{cash:,.2f} ج.س", "#2980b9")

        # كرت 3: عدد العمليات
        self.card_bills = self.create_stat_card("عمليات اليوم", str(bills_today), "#f39c12")

        cards_layout.addWidget(self.card_today)
        cards_layout.addWidget(self.card_cash)
        cards_layout.addWidget(self.card_bills)
        
        layout.addLayout(cards_layout)
        layout.addStretch()

    def create_stat_card(self, title, value, color):
        card = QFrame()
        card.setMinimumHeight(150)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 15px;
            }}
            QLabel {{ color: white; border: none; }}
        """)
        
        card_layout = QVBoxLayout(card)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 16px; font-weight: normal;")
        
        lbl_value = QLabel(value)
        lbl_value.setStyleSheet("font-size: 28px; font-weight: bold;")
        lbl_value.setAlignment(Qt.AlignCenter)

        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_value)
        return card

    def refresh_data(self):
        """تحديث الأرقام عند فتح الصفحة"""
        # لإعادة بناء الواجهة بالأرقام الجديدة
        self.init_ui()