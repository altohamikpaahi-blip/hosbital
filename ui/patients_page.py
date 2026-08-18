# ui/patients_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox, QComboBox)
from database.db_manager import DBManager
import random


class PatientsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("👥 إدارة ملفات المرضى")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        reg_box = QHBoxLayout()
        self.ent_name = QLineEdit()
        self.ent_name.setPlaceholderText("اسم المريض الجديد")
        self.ent_phone = QLineEdit()
        self.ent_phone.setPlaceholderText("رقم الهاتف")
        self.ent_national_id = QLineEdit()
        self.ent_national_id.setPlaceholderText("الرقم القومي (اختياري)")
        self.ent_dob = QLineEdit()
        self.ent_dob.setPlaceholderText("تاريخ الميلاد YYYY-MM-DD (اختياري)")
        self.combo_gender = QComboBox()
        self.combo_gender.addItems(["Male", "Female"])

        btn_add = QPushButton("تسجيل مريض جديد +")
        btn_add.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_add.clicked.connect(self.register_patient)

        reg_box.addWidget(self.ent_name)
        reg_box.addWidget(self.ent_phone)
        reg_box.addWidget(self.ent_national_id)
        reg_box.addWidget(self.ent_dob)
        reg_box.addWidget(self.combo_gender)
        reg_box.addWidget(btn_add)
        layout.addLayout(reg_box)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["رقم الملف", "الاسم", "الهاتف", "الجنس", "الرقم القومي", "تاريخ الميلاد"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        self.load_patients()

    def load_patients(self):
        cursor = self.db.connect()
        cursor.execute("""
            SELECT file_no, full_name, phone, gender, national_id, date_of_birth
            FROM patients
        """)
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, row in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(row["file_no"]))
            self.table.setItem(i, 1, QTableWidgetItem(row["full_name"]))
            self.table.setItem(i, 2, QTableWidgetItem(row["phone"] or ""))
            self.table.setItem(i, 3, QTableWidgetItem(row["gender"] or ""))
            self.table.setItem(i, 4, QTableWidgetItem(row["national_id"] or ""))
            self.table.setItem(i, 5, QTableWidgetItem(row["date_of_birth"] or ""))

    def register_patient(self):
        name = self.ent_name.text().strip()
        phone = self.ent_phone.text().strip()
        national_id = self.ent_national_id.text().strip() or None
        dob = self.ent_dob.text().strip() or None
        gender = self.combo_gender.currentText()

        if not name:
            QMessageBox.warning(self, "تنبيه", "اسم المريض مطلوب")
            return

        file_no = f"P-{random.randint(1000, 9999)}"

        cursor = self.db.connect()
        try:
            cursor.execute("""
                INSERT INTO patients (file_no, full_name, phone, gender, national_id, date_of_birth)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (file_no, name, phone, gender, national_id, dob))
            self.db.commit()
            QMessageBox.information(self, "نجاح", f"تم فتح ملف للمريض برقم: {file_no}")
            self.ent_name.clear()
            self.ent_phone.clear()
            self.ent_national_id.clear()
            self.ent_dob.clear()
            self.load_patients()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل التسجيل (تأكد أن الرقم القومي غير مكرر): {e}")
