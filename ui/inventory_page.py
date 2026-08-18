# ui/inventory_page.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QLineEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QHeaderView, QMessageBox)
from database.db_manager import DBManager


class InventoryPage(QWidget):
    """
    شاشة المشتريات والمخزون بالدفعات (Batches)، طبقًا لتدفق:
    Purchase -> Purchase_Detail -> Product_Batch -> Stock_Movement (IN)
    """

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        header = QLabel("📦 المخزون والمشتريات")
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        form = QHBoxLayout()
        self.supplier_combo = QComboBox()
        self.product_combo = QComboBox()
        self.qty_input = QLineEdit()
        self.qty_input.setPlaceholderText("الكمية")
        self.cost_input = QLineEdit()
        self.cost_input.setPlaceholderText("سعر الشراء للوحدة")
        self.expiry_input = QLineEdit()
        self.expiry_input.setPlaceholderText("تاريخ الصلاحية YYYY-MM-DD")
        btn_add = QPushButton("تسجيل عملية شراء (دفعة جديدة) +")
        btn_add.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_add.clicked.connect(self.create_purchase)

        self.load_suppliers()
        self.load_products()

        form.addWidget(self.supplier_combo)
        form.addWidget(self.product_combo)
        form.addWidget(self.qty_input)
        form.addWidget(self.cost_input)
        form.addWidget(self.expiry_input)
        layout.addLayout(form)
        layout.addWidget(btn_add)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["المنتج", "رقم الدفعة", "الكمية المتبقية", "سعر الشراء", "الصلاحية", "تنبيه"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_refresh = QPushButton("تحديث المخزون 🔄")
        btn_refresh.clicked.connect(self.load_batches)
        layout.addWidget(btn_refresh)

        self.load_batches()

    def load_suppliers(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, company_name FROM suppliers")
        for r in cursor.fetchall():
            self.supplier_combo.addItem(r["company_name"], r["id"])

    def load_products(self):
        cursor = self.db.connect()
        cursor.execute("SELECT id, name, min_stock_level FROM products WHERE is_active = 1")
        for r in cursor.fetchall():
            self.product_combo.addItem(r["name"], (r["id"], r["min_stock_level"]))

    def create_purchase(self):
        supplier_id = self.supplier_combo.currentData()
        product_data = self.product_combo.currentData()
        qty_text = self.qty_input.text().strip()
        cost_text = self.cost_input.text().strip()
        expiry = self.expiry_input.text().strip() or None

        if not product_data or not qty_text.isdigit() or not self._is_float(cost_text):
            QMessageBox.warning(self, "تنبيه", "تأكد من إدخال منتج وكمية وسعر صحيحين")
            return

        product_id, _ = product_data
        qty = int(qty_text)
        cost = float(cost_text)
        subtotal = qty * cost

        cursor = self.db.connect()
        try:
            cursor.execute("""
                INSERT INTO purchases (supplier_id, total_cost)
                VALUES (?, ?)
            """, (supplier_id, subtotal))
            purchase_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO purchase_details (purchase_id, product_id, quantity, unit_cost, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (purchase_id, product_id, qty, cost, subtotal))
            purchase_detail_id = cursor.lastrowid

            batch_number = f"B-{purchase_detail_id}"
            cursor.execute("""
                INSERT INTO product_batches
                    (product_id, purchase_detail_id, batch_number, quantity_remaining, buy_price, expiry_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (product_id, purchase_detail_id, batch_number, qty, cost, expiry))
            batch_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO stock_movements (batch_id, movement_type, quantity, reference_type, reference_id)
                VALUES (?, 'IN', ?, 'Purchase', ?)
            """, (batch_id, qty, purchase_id))

            self.db.commit()
            QMessageBox.information(self, "تم", f"تم تسجيل الدفعة {batch_number} بنجاح")
            self.qty_input.clear()
            self.cost_input.clear()
            self.expiry_input.clear()
            self.load_batches()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "خطأ", f"فشلت عملية الشراء: {e}")

    def load_batches(self):
        cursor = self.db.connect()
        cursor.execute("""
            SELECT p.name AS product_name, b.batch_number, b.quantity_remaining,
                   b.buy_price, b.expiry_date, p.min_stock_level
            FROM product_batches b
            JOIN products p ON b.product_id = p.id
            ORDER BY b.expiry_date ASC
        """)
        rows = cursor.fetchall()
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(r["product_name"]))
            self.table.setItem(i, 1, QTableWidgetItem(r["batch_number"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(str(r["quantity_remaining"])))
            self.table.setItem(i, 3, QTableWidgetItem(f"{r['buy_price']:.2f}" if r["buy_price"] else "-"))
            self.table.setItem(i, 4, QTableWidgetItem(r["expiry_date"] or "-"))

            warning = ""
            if r["quantity_remaining"] <= (r["min_stock_level"] or 0):
                warning = "⚠️ رصيد منخفض"
            self.table.setItem(i, 5, QTableWidgetItem(warning))

    @staticmethod
    def _is_float(text):
        try:
            float(text)
            return True
        except ValueError:
            return False
