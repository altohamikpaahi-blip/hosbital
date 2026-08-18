# ui/permissions_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QTableWidget,
                             QTableWidgetItem, QHeaderView, QCheckBox,
                             QMessageBox, QPushButton, QHBoxLayout)
from database.db_manager import DBManager


class PermissionsPage(QWidget):
    """
    مصفوفة الأدوار × الصلاحيات (Role_Permission) — للأدمن فقط.
    تعديل مباشر على الجدول الوسيط M:N بدل ما يفضل الربط ثابت في seed_data.py.
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.roles = []
        self.permissions = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("🔒 إدارة صلاحيات الأدوار")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        note = QLabel("علّم/أزل التفعيل لتحديد صلاحيات كل دور. التغيير فوري ومباشر على قاعدة البيانات.")
        note.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(note)

        self.table = QTableWidget()
        layout.addWidget(self.table)

        btn_box = QHBoxLayout()
        btn_refresh = QPushButton("تحديث 🔄")
        btn_refresh.clicked.connect(self.load_matrix)
        btn_box.addWidget(btn_refresh)
        layout.addLayout(btn_box)

        self.load_matrix()

    def load_matrix(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, name FROM roles ORDER BY id")
        self.roles = cursor.fetchall()
        cursor.execute("SELECT id, code, description FROM permissions ORDER BY id")
        self.permissions = cursor.fetchall()

        cursor.execute("SELECT role_id, permission_id FROM role_permissions")
        active_pairs = {(r["role_id"], r["permission_id"]) for r in cursor.fetchall()}

        self.table.clear()
        self.table.setRowCount(len(self.permissions))
        self.table.setColumnCount(1 + len(self.roles))
        self.table.setHorizontalHeaderLabels(
            ["الصلاحية"] + [role["name"] for role in self.roles]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        for row, perm in enumerate(self.permissions):
            label = f"{perm['code']} — {perm['description'] or ''}"
            self.table.setItem(row, 0, QTableWidgetItem(label))

            for col, role in enumerate(self.roles, start=1):
                checkbox = QCheckBox()
                checkbox.setChecked((role["id"], perm["id"]) in active_pairs)
                checkbox.stateChanged.connect(
                    lambda state, r=role["id"], p=perm["id"]: self.toggle_permission(r, p, state)
                )
                self.table.setCellWidget(row, col, checkbox)

    def toggle_permission(self, role_id, permission_id, state):
        cursor = self.db.connect()
        try:
            if state:  # تفعيل
                cursor.execute("""
                    INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                    VALUES (?, ?)
                """, (role_id, permission_id))
            else:  # إلغاء
                cursor.execute("""
                    DELETE FROM role_permissions WHERE role_id = ? AND permission_id = ?
                """, (role_id, permission_id))
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل تحديث الصلاحية: {e}")
