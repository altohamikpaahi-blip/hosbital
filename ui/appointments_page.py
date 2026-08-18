# ui/appointments_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QLineEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QHeaderView, QMessageBox)
from PySide6.QtCore import QDateTime
from database.db_manager import DBManager


class AppointmentsPage(QWidget):
    """
    حجز المواعيد وتحويلها إلى زيارة (Visit) عند حضور المريض فعليًا،
    طبقًا لعلاقة Appointment -> Visit المتفق عليها (Appointment_ID nullable في Visit).
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("📅 المواعيد")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        form = QHBoxLayout()
        self.patient_combo = QComboBox()
        self.doctor_combo = QComboBox()
        self.date_input = QLineEdit()
        self.date_input.setPlaceholderText("YYYY-MM-DD HH:MM")
        self.date_input.setText(QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm"))
        btn_add = QPushButton("حجز موعد +")
        btn_add.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_add.clicked.connect(self.create_appointment)

        self.load_patients()
        self.load_doctors()

        form.addWidget(self.patient_combo)
        form.addWidget(self.doctor_combo)
        form.addWidget(self.date_input)
        form.addWidget(btn_add)
        layout.addLayout(form)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["رقم الموعد", "المريض", "الطبيب", "الموعد", "الحالة"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        actions = QHBoxLayout()
        btn_refresh = QPushButton("تحديث 🔄")
        btn_refresh.clicked.connect(self.load_appointments)
        btn_checkin = QPushButton("تحويل الصف المحدد إلى زيارة (Check-in) ✅")
        btn_checkin.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_checkin.clicked.connect(self.checkin_selected)
        btn_noshow = QPushButton("تسجيل تغيّب (No-show)")
        btn_noshow.clicked.connect(self.mark_no_show)
        actions.addWidget(btn_refresh)
        actions.addWidget(btn_checkin)
        actions.addWidget(btn_noshow)
        layout.addLayout(actions)

        self.load_appointments()

    def load_patients(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, full_name FROM patients")
        for r in cursor.fetchall():
            self.patient_combo.addItem(r["full_name"], r["id"])

    def load_doctors(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, name FROM doctors WHERE is_active = 1")
        self.doctor_combo.addItem("بدون تحديد", None)
        for r in cursor.fetchall():
            self.doctor_combo.addItem(r["name"], r["id"])

    def create_appointment(self):
        patient_id = self.patient_combo.currentData()
        doctor_id = self.doctor_combo.currentData()
        date_text = self.date_input.text().strip()
        if not patient_id or not date_text:
            QMessageBox.warning(self, "تنبيه", "اختر مريضًا وحدد الموعد")
            return
        cursor = self.db.connect()
        try:
            cursor.execute("""
                INSERT INTO appointments (patient_id, doctor_id, appointment_date, status)
                VALUES (?, ?, ?, 'Scheduled')
            """, (patient_id, doctor_id, date_text))
            self.db.commit()
            QMessageBox.information(self, "تم", "تم حجز الموعد")
            self.load_appointments()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل الحجز: {e}")

    def load_appointments(self):
        cursor = self.db.connect()
        cursor.execute("""
            SELECT a.id, p.full_name AS patient_name, d.name AS doctor_name,
                   a.appointment_date, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            LEFT JOIN doctors d ON a.doctor_id = d.id
            ORDER BY a.appointment_date DESC
        """)
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(str(r["id"])))
            self.table.setItem(i, 1, QTableWidgetItem(r["patient_name"]))
            self.table.setItem(i, 2, QTableWidgetItem(r["doctor_name"] or "-"))
            self.table.setItem(i, 3, QTableWidgetItem(str(r["appointment_date"])))
            self.table.setItem(i, 4, QTableWidgetItem(r["status"]))

    def checkin_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "اختر موعدًا أولًا")
            return
        appointment_id = int(self.table.item(row, 0).text())
        cursor = self.db.connect()
        cursor.execute("SELECT patient_id, status FROM appointments WHERE id = ?", (appointment_id,))
        appt = cursor.fetchone()
        if not appt or appt["status"] != "Scheduled":
            QMessageBox.warning(self, "تنبيه", "الموعد غير موجود أو ليس في حالة Scheduled")
            return
        try:
            cursor.execute("""
                INSERT INTO visits (patient_id, appointment_id, visit_type, status)
                VALUES (?, ?, 'Outpatient', 'Open')
            """, (appt["patient_id"], appointment_id))
            visit_id = cursor.lastrowid
            cursor.execute("UPDATE appointments SET status = 'Completed' WHERE id = ?", (appointment_id,))
            self.db.commit()
            QMessageBox.information(self, "تم", f"تم فتح زيارة رقم {visit_id} من الموعد")
            self.load_appointments()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل التحويل: {e}")

    def mark_no_show(self):
        row = self.table.currentRow()
        if row < 0:
            return
        appointment_id = int(self.table.item(row, 0).text())
        cursor = self.db.connect()
        cursor.execute(
            "UPDATE appointments SET status = 'No-show' WHERE id = ? AND status = 'Scheduled'",
            (appointment_id,)
        )
        self.db.commit()
        self.load_appointments()
