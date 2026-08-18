# ui/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout,
                             QVBoxLayout, QPushButton, QLabel, QStackedWidget)
from ui.home_page import HomePage
from ui.cashier_page import CashierPage
from ui.accounting_page import AccountingPage
from ui.patients_page import PatientsPage
from ui.appointments_page import AppointmentsPage
from ui.approvals_page import ApprovalsPage
from ui.inventory_page import InventoryPage
from ui.insurance_page import InsurancePage
from ui.permissions_page import PermissionsPage
from ui.admin_panel import AdminPanel # استيراد لوحة الإدارة
from core.rbac import has_permission

class MainWindow(QMainWindow):
    def __init__(self, user_info):
        super().__init__()
        self.user_info = user_info
        self.setWindowTitle("نظام HMS الاحترافي المتكامل")
        self.showMaximized()
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(260)
        self.sidebar.setStyleSheet("background-color: #2c3e50;")
        side_lyt = QVBoxLayout(self.sidebar)

        logo = QLabel("🏥 HMS PRO")
        logo.setStyleSheet("color: #27ae60; font-size: 22px; font-weight: bold; padding: 20px;")
        side_lyt.addWidget(logo)

        self.stack = QStackedWidget()

        # تعريف الصفحات وربطها بالصلاحيات
        self.pages_config = [
            ("🏠 لوحة التحكم", "admin:full_access", HomePage, True),
            ("👥 ملفات المرضى", "patients:manage", PatientsPage, False),
            ("📅 المواعيد", "appointments:manage", AppointmentsPage, False),
            ("🧾 الكاشير", "invoice:create", CashierPage, False),
            ("✅ اعتماد الخدمات", "service_record:approve", ApprovalsPage, False),
            ("📦 المخزون والمشتريات", "inventory:manage", InventoryPage, False),
            ("🏥 التأمين الصحي", "insurance:manage", InsurancePage, False),
            ("⚖️ المحاسبة المالية", "accounting:view", AccountingPage, False),
            ("⚙️ إدارة النظام", "permissions:manage", AdminPanel, False), # ربط لوحة الإدارة
            ("🔒 الصلاحيات", "permissions:manage", PermissionsPage, False),
        ]

        for label, perm_code, page_class, always_show in self.pages_config:
            if always_show or has_permission(self.user_info, perm_code):
                btn = self.create_nav_btn(label)
                idx = self.stack.addWidget(page_class())
                btn.clicked.connect(lambda checked=False, i=idx: self.stack.setCurrentIndex(i))
                side_lyt.addWidget(btn)

        side_lyt.addStretch()
        layout.addWidget(self.sidebar)
        layout.addWidget(self.stack)

    def create_nav_btn(self, text):
        btn = QPushButton(text)
        btn.setMinimumHeight(50)
        btn.setStyleSheet("color: white; text-align: left; padding-left: 20px; border: none; font-size: 15px;")
        return btn