# ui/cashier_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QComboBox, QMessageBox, QTableWidget,
                             QTableWidgetItem, QHeaderView)
from database.db_manager import DBManager
from core.accounting_logic import AccountingEngine
from utils.pdf_generator import generate_bill_pdf


class CashierPage(QWidget):
    """
    تدفق العمل: اختيار مريض -> فتح/اختيار زيارة مفتوحة -> إضافة خدمات (Pending)
    -> اعتماد الخدمات -> إصدار فاتورة -> تحصيل الدفع وطباعتها.
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.engine = AccountingEngine()
        self.current_visit_id = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        layout.addWidget(QLabel("🧾 الكاشير — الزيارات والفواتير"))

        # --- اختيار المريض وفتح/اختيار زيارة ---
        visit_box = QHBoxLayout()
        self.patient_combo = QComboBox()
        self.load_patients()
        btn_open_visit = QPushButton("فتح زيارة جديدة")
        btn_open_visit.clicked.connect(self.open_visit)
        visit_box.addWidget(self.patient_combo)
        visit_box.addWidget(btn_open_visit)
        layout.addLayout(visit_box)

        self.lbl_visit = QLabel("لا توجد زيارة مفتوحة حاليًا")
        self.lbl_visit.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(self.lbl_visit)

        # --- إضافة خدمة على الزيارة ---
        service_box = QHBoxLayout()
        self.service_combo = QComboBox()
        self.load_services()
        btn_add_service = QPushButton("إضافة خدمة للزيارة")
        btn_add_service.clicked.connect(self.add_service_to_visit)
        service_box.addWidget(self.service_combo)
        service_box.addWidget(btn_add_service)
        layout.addLayout(service_box)

        # --- جدول خدمات الزيارة الحالية ---
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["الخدمة", "السعر", "الحالة"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # --- اعتماد + فوترة + دفع ---
        actions_box = QHBoxLayout()
        btn_approve_all = QPushButton("اعتماد كل الخدمات المعلّقة")
        btn_approve_all.clicked.connect(self.approve_all_pending)
        btn_invoice = QPushButton("إصدار فاتورة")
        btn_invoice.clicked.connect(self.issue_invoice)
        actions_box.addWidget(btn_approve_all)
        actions_box.addWidget(btn_invoice)
        layout.addLayout(actions_box)

        pay_box = QHBoxLayout()
        self.invoice_id_input = QLineEdit()
        self.invoice_id_input.setPlaceholderText("رقم الفاتورة")
        self.pay_method = QComboBox()
        self.pay_method.addItems(["Cash", "Bank App"])
        btn_pay = QPushButton("تحصيل الدفع وطباعة الفاتورة 🖨️")
        btn_pay.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_pay.clicked.connect(self.pay_and_print)
        pay_box.addWidget(self.invoice_id_input)
        pay_box.addWidget(self.pay_method)
        pay_box.addWidget(btn_pay)
        layout.addLayout(pay_box)

        layout.addStretch()

    # -----------------------------------------------------------------
    def load_patients(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, full_name FROM patients")
        for r in cursor.fetchall():
            self.patient_combo.addItem(r["full_name"], r["id"])

    def load_services(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, name, current_price FROM services WHERE is_active = 1")
        for r in cursor.fetchall():
            self.service_combo.addItem(f"{r['name']} ({r['current_price']})", r["id"])

    def open_visit(self):
        patient_id = self.patient_combo.currentData()
        if not patient_id:
            QMessageBox.warning(self, "تنبيه", "اختر مريضًا أولًا")
            return
        cursor = self.db.connect()
        cursor.execute(
            "INSERT INTO visits (patient_id, visit_type, status) VALUES (?, 'Outpatient', 'Open')",
            (patient_id,)
        )
        self.db.commit()
        self.current_visit_id = cursor.lastrowid
        self.lbl_visit.setText(f"زيارة مفتوحة رقم: {self.current_visit_id}")
        self.refresh_services_table()

    def add_service_to_visit(self):
        if not self.current_visit_id:
            QMessageBox.warning(self, "تنبيه", "افتح زيارة أولًا")
            return
        service_id = self.service_combo.currentData()
        record_id = self.engine.register_service_record(self.current_visit_id, service_id)
        if record_id:
            self.refresh_services_table()
        else:
            QMessageBox.warning(self, "تنبيه", "تعذّر تسجيل الخدمة (قد تتطلب طبيبًا)")

    def refresh_services_table(self):
        if not self.current_visit_id:
            return
        cursor = self.db.connect()
        cursor.execute("""
            SELECT s.name, sr.price, sr.status FROM service_records sr
            JOIN services s ON sr.service_id = s.id
            WHERE sr.visit_id = ?
        """, (self.current_visit_id,))
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(r["name"]))
            self.table.setItem(i, 1, QTableWidgetItem(f"{r['price']:.2f}"))
            self.table.setItem(i, 2, QTableWidgetItem(r["status"]))

    def approve_all_pending(self):
        if not self.current_visit_id:
            return
        cursor = self.db.connect()
        cursor.execute(
            "SELECT id FROM service_records WHERE visit_id = ? AND status = 'Pending'",
            (self.current_visit_id,)
        )
        pending = cursor.fetchall()
        for r in pending:
            self.engine.approve_service_record(r["id"])
        self.refresh_services_table()
        QMessageBox.information(self, "تم", f"تم اعتماد {len(pending)} خدمة")

    def issue_invoice(self):
        if not self.current_visit_id:
            return
        invoice_id = self.engine.generate_invoice_for_visit(self.current_visit_id)
        if invoice_id:
            self.invoice_id_input.setText(str(invoice_id))
            self.refresh_services_table()
            QMessageBox.information(self, "تم", f"تم إصدار الفاتورة رقم {invoice_id}")
        else:
            QMessageBox.warning(self, "تنبيه", "لا توجد خدمات معتمدة لفوترتها")

    def pay_and_print(self):
        invoice_id = self.invoice_id_input.text().strip()
        if not invoice_id.isdigit():
            QMessageBox.warning(self, "تنبيه", "أدخل رقم فاتورة صحيح")
            return
        invoice_id = int(invoice_id)

        cursor = self.db.connect()
        cursor.execute("SELECT total_amount, patient_id FROM invoices WHERE id = ?", (invoice_id,))
        invoice = cursor.fetchone()
        if not invoice:
            QMessageBox.warning(self, "تنبيه", "الفاتورة غير موجودة")
            return

        cursor.execute("SELECT full_name FROM patients WHERE id = ?", (invoice["patient_id"],))
        patient_name = cursor.fetchone()["full_name"]

        result = self.engine.pay_invoice(
            invoice_id, invoice["total_amount"], self.pay_method.currentText()
        )
        if result:
            generate_bill_pdf(patient_name, "فاتورة زيارة", invoice["total_amount"], invoice_id)
            QMessageBox.information(self, "نجاح", "تم تحصيل الدفع وطباعة الفاتورة")
        else:
            QMessageBox.critical(self, "خطأ", "فشل تحصيل الدفع — راجع السجل")
