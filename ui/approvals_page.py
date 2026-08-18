# ui/approvals_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QPushButton, QMessageBox)
from database.db_manager import DBManager
from core.accounting_logic import AccountingEngine


class ApprovalsPage(QWidget):
    """
    شاشة مخصصة لموظف الحسابات: مراجعة واعتماد الخدمات المسجّلة (Pending)
    قبل دخولها في أي فاتورة — تطبّق دورة الاعتماد المتفق عليها في التحليل.
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.engine = AccountingEngine()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("✅ اعتماد الخدمات المعلّقة")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["رقم السجل", "المريض", "الزيارة", "الخدمة", "السعر", "تنفيذ"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_box = QHBoxLayout()
        btn_refresh = QPushButton("تحديث القائمة 🔄")
        btn_refresh.clicked.connect(self.load_pending)
        btn_approve_selected = QPushButton("اعتماد الصف المحدد ✅")
        btn_approve_selected.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_approve_selected.clicked.connect(self.approve_selected)
        btn_box.addWidget(btn_refresh)
        btn_box.addWidget(btn_approve_selected)
        layout.addLayout(btn_box)

        self.load_pending()

    def load_pending(self):
        cursor = self.db.connect()
        cursor.execute("""
            SELECT sr.id, p.full_name, sr.visit_id, s.name AS service_name,
                   sr.price, sr.executed_at
            FROM service_records sr
            JOIN visits v ON sr.visit_id = v.id
            JOIN patients p ON v.patient_id = p.id
            JOIN services s ON sr.service_id = s.id
            WHERE sr.status = 'Pending'
            ORDER BY sr.executed_at ASC
        """)
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(str(r["id"])))
            self.table.setItem(i, 1, QTableWidgetItem(r["full_name"]))
            self.table.setItem(i, 2, QTableWidgetItem(str(r["visit_id"])))
            self.table.setItem(i, 3, QTableWidgetItem(r["service_name"]))
            self.table.setItem(i, 4, QTableWidgetItem(f"{r['price']:.2f}"))
            self.table.setItem(i, 5, QTableWidgetItem(str(r["executed_at"])))

    def approve_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "اختر صفًا أولًا")
            return
        record_id = int(self.table.item(row, 0).text())
        if self.engine.approve_service_record(record_id):
            QMessageBox.information(self, "تم", f"تم اعتماد السجل رقم {record_id}")
            self.load_pending()
        else:
            QMessageBox.critical(self, "خطأ", "تعذّر الاعتماد — راجع السجل")
