# ui/login_window.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QLineEdit, 
                             QLabel, QMessageBox, QFrame, QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from database.db_manager import DBManager
from utils.security import verify_password
from ui.main_window import MainWindow

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.setWindowTitle("نظام إدارة المستشفى - تسجيل الدخول")
        self.setFixedSize(450, 550)
        self.setAttribute(Qt.WA_TranslucentBackground) # لجعل الخلفية خلف النافذة شفافة (اختياري)
        self.setWindowFlags(Qt.FramelessWindowHint) # إزالة إطار الويندوز التقليدي لمظهر عصري
        self.init_ui()

    def init_ui(self):
        # الخلفية الرئيسية (الحاوية)
        self.main_container = QFrame(self)
        self.main_container.setGeometry(10, 10, 430, 530)
        self.main_container.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 20px;
            }
        """)
        
        # إضافة تأثير الظل (Shadow)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(0)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.main_container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self.main_container)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(15)

        # شعار النظام
        logo_lbl = QLabel("🏥")
        logo_lbl.setAlignment(Qt.AlignCenter)
        logo_lbl.setStyleSheet("font-size: 60px; margin-bottom: 10px;")
        layout.addWidget(logo_lbl)

        # عنوان
        title_lbl = QLabel("HMS Professional")
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(title_lbl)

        sub_title = QLabel("سجل دخولك للبدء")
        sub_title.setAlignment(Qt.AlignCenter)
        sub_title.setStyleSheet("font-size: 14px; color: #7f8c8d; margin-bottom: 20px;")
        layout.addWidget(sub_title)

        # حقول الإدخال بتنسيق عصري
        input_style = """
            QLineEdit {
                border: 2px solid #ecf0f1;
                border-radius: 10px;
                padding: 12px;
                font-size: 14px;
                background-color: #f9f9f9;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
                background-color: white;
            }
        """

        self.user_in = QLineEdit()
        self.user_in.setPlaceholderText("اسم المستخدم (Username)")
        self.user_in.setStyleSheet(input_style)
        layout.addWidget(self.user_in)

        self.pass_in = QLineEdit()
        self.pass_in.setPlaceholderText("كلمة المرور (Password)")
        self.pass_in.setEchoMode(QLineEdit.Password)
        self.pass_in.setStyleSheet(input_style)
        layout.addWidget(self.pass_in)

        # زر الدخول بتنسيق جذاب
        self.login_btn = QPushButton("تسجيل الدخول")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.setMinimumHeight(50)
        self.login_btn.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 10px;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        self.login_btn.clicked.connect(self.handle_login)
        layout.addWidget(self.login_btn)

        # زر الخروج (لأننا حذفنا شريط العنوان)
        exit_btn = QPushButton("إغلاق")
        exit_btn.setStyleSheet("color: #e74c3c; border: none; font-weight: bold;")
        exit_btn.setCursor(Qt.PointingHandCursor)
        exit_btn.clicked.connect(self.close)
        layout.addWidget(exit_btn)

        layout.addStretch()

    def handle_login(self):
        username = self.user_in.text()
        password = self.pass_in.text()

        if not username or not password:
            QMessageBox.warning(self, "تنبيه", "يرجى ملء كافة الحقول")
            return

        cursor = self.db.connect()
        cursor.execute("""
            SELECT u.*, r.name as role_name 
            FROM users u 
            JOIN roles r ON u.role_id = r.id 
            WHERE u.username = ?
        """, (username,))
        user = cursor.fetchone()
        
        if user and verify_password(password, user['password_hash']):
            self.main = MainWindow(user)
            self.main.show()
            self.close()
        else:
            QMessageBox.warning(self, "فشل الدخول", "اسم المستخدم أو كلمة المرور غير صحيحة")