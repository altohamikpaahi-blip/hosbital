# ui/insurance_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QLineEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QHeaderView, QMessageBox)
from database.db_manager import DBManager


class InsurancePage(QWidget):
    """
    إدارة شركات التأمين وربطها بالمرضى (Patient_Insurance)، منفصلة عن
    جدول Patient نفسه لأن المريض قد يغيّر شركة/وثيقة التأمين بمرور الوقت.
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("🏥 التأمين الصحي")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        # --- إضافة شركة تأمين جديدة ---
        provider_box = QHBoxLayout()
        self.provider_name_input = QLineEdit()
        self.provider_name_input.setPlaceholderText("اسم شركة التأمين")
        self.provider_phone_input = QLineEdit()
        self.provider_phone_input.setPlaceholderText("رقم التواصل")
        btn_add_provider = QPushButton("إضافة شركة تأمين +")
        btn_add_provider.clicked.connect(self.add_provider)
        provider_box.addWidget(self.provider_name_input)
        provider_box.addWidget(self.provider_phone_input)
        provider_box.addWidget(btn_add_provider)
        layout.addLayout(provider_box)

        # --- ربط مريض بوثيقة تأمين ---
        link_box = QHBoxLayout()
        self.patient_combo = QComboBox()
        self.provider_combo = QComboBox()
        self.policy_input = QLineEdit()
        self.policy_input.setPlaceholderText("رقم الوثيقة")
        self.coverage_input = QLineEdit()
        self.coverage_input.setPlaceholderText("نسبة التغطية % (مثال: 70)")
        self.end_date_input = QLineEdit()
        self.end_date_input.setPlaceholderText("تاريخ الانتهاء YYYY-MM-DD (اختياري)")
        btn_link = QPushButton("ربط الوثيقة بالمريض +")
        btn_link.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_link.clicked.connect(self.link_insurance)

        self.load_patients()
        self.load_providers()

        link_box.addWidget(self.patient_combo)
        link_box.addWidget(self.provider_combo)
        link_box.addWidget(self.policy_input)
        link_box.addWidget(self.coverage_input)
        link_box.addWidget(self.end_date_input)
        layout.addLayout(link_box)
        layout.addWidget(btn_link)

        # --- جدول وثائق التأمين النشطة ---
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["المريض", "شركة التأمين", "رقم الوثيقة", "نسبة التغطية", "تاريخ الانتهاء", "نشطة"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_refresh = QPushButton("تحديث 🔄")
        btn_refresh.clicked.connect(self.load_insurance_records)
        layout.addWidget(btn_refresh)

        self.load_insurance_records()

    def load_patients(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, full_name FROM patients")
        for r in cursor.fetchall():
            self.patient_combo.addItem(r["full_name"], r["id"])

    def load_providers(self):
        self.provider_combo.clear()
        cursor = self.db.connect()
        cursor.execute("SELECT id, name FROM insurance_providers")
        for r in cursor.fetchall():
            self.provider_combo.addItem(r["name"], r["id"])

    def add_provider(self):
        name = self.provider_name_input.text().strip()
        phone = self.provider_phone_input.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "اسم شركة التأمين مطلوب")
            return
        cursor = self.db.connect()
        cursor.execute(
            "INSERT INTO insurance_providers (name, contact_number) VALUES (?, ?)",
            (name, phone)
        )
        self.db.commit()
        self.provider_name_input.clear()
        self.provider_phone_input.clear()
        self.load_providers()
        QMessageBox.information(self, "تم", "تمت إضافة شركة التأمين")

    def link_insurance(self):
        patient_id = self.patient_combo.currentData()
        provider_id = self.provider_combo.currentData()
        policy = self.policy_input.text().strip()
        coverage_text = self.coverage_input.text().strip()
        end_date = self.end_date_input.text().strip() or None

        if not patient_id or not provider_id or not self._is_float(coverage_text):
            QMessageBox.warning(self, "تنبيه", "تأكد من اختيار مريض وشركة وإدخال نسبة تغطية صحيحة")
            return

        coverage = float(coverage_text)
        if not (0 <= coverage <= 100):
            QMessageBox.warning(self, "تنبيه", "نسبة التغطية يجب أن تكون بين 0 و 100")
            return

        cursor = self.db.connect()
        try:
            cursor.execute("""
                INSERT INTO patient_insurance
                    (patient_id, provider_id, policy_number, coverage_percentage, end_date, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (patient_id, provider_id, policy, coverage, end_date))
            self.db.commit()
            QMessageBox.information(self, "تم", "تم ربط وثيقة التأمين بالمريض")
            self.policy_input.clear()
            self.coverage_input.clear()
            self.end_date_input.clear()
            self.load_insurance_records()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل الربط: {e}")

    def load_insurance_records(self):
        cursor = self.db.connect()
        cursor.execute("""
            SELECT p.full_name AS patient_name, ip.name AS provider_name,
                   pi.policy_number, pi.coverage_percentage, pi.end_date, pi.is_active
            FROM patient_insurance pi
            JOIN patients p ON pi.patient_id = p.id
            JOIN insurance_providers ip ON pi.provider_id = ip.id
            ORDER BY pi.id DESC
        """)
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(r["patient_name"]))
            self.table.setItem(i, 1, QTableWidgetItem(r["provider_name"]))
            self.table.setItem(i, 2, QTableWidgetItem(r["policy_number"] or "-"))
            self.table.setItem(i, 3, QTableWidgetItem(f"{r['coverage_percentage']:.0f}%"))
            self.table.setItem(i, 4, QTableWidgetItem(r["end_date"] or "بدون تاريخ انتهاء"))
            self.table.setItem(i, 5, QTableWidgetItem("نعم" if r["is_active"] else "لا"))

    @staticmethod
    def _is_float(text):
        try:
            float(text)
            return True
        except ValueError:
            return False
