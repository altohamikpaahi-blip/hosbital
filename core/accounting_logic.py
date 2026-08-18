# core/accounting_logic.py
from database.db_manager import DBManager

CASH_ACCOUNT_CODE = 101  # الخزينة المركزية
INSURANCE_RECEIVABLE_ACCOUNT_CODE = 102  # حسابات مدينة - تأمين


class AccountingEngine:
    """
    يطبّق دورة حياة الخدمة المتفق عليها:
    تسجيل الخدمة (Pending) -> اعتماد (Approved) -> فوترة (Billed) -> دفع -> قيد محاسبي
    """

    def __init__(self):
        self.db = DBManager()

    # -----------------------------------------------------------------
    # 1. تسجيل خدمة على زيارة (حالة أولية: Pending)
    # -----------------------------------------------------------------
    def register_service_record(self, visit_id, service_id, doctor_id=None):
        cursor = self.db.connect()
        try:
            cursor.execute("SELECT current_price, requires_doctor FROM services WHERE id = ?", (service_id,))
            service = cursor.fetchone()
            if not service:
                raise ValueError("الخدمة غير موجودة")
            if service["requires_doctor"] and not doctor_id:
                raise ValueError("هذه الخدمة تتطلب تحديد طبيب")

            cursor.execute("""
                INSERT INTO service_records (visit_id, service_id, doctor_id, price, status)
                VALUES (?, ?, ?, ?, 'Pending')
            """, (visit_id, service_id, doctor_id, service["current_price"]))
            self.db.commit()
            return cursor.lastrowid
        except Exception as e:
            self.db.rollback()
            print(f"🚨 خطأ في تسجيل الخدمة: {e}")
            return None

    # -----------------------------------------------------------------
    # 2. اعتماد الخدمة من موظف الحسابات (Pending -> Approved)
    # -----------------------------------------------------------------
    def approve_service_record(self, service_record_id):
        cursor = self.db.connect()
        try:
            cursor.execute("""
                UPDATE service_records SET status = 'Approved'
                WHERE id = ? AND status = 'Pending'
            """, (service_record_id,))
            if cursor.rowcount == 0:
                raise ValueError("السجل غير موجود أو ليس في حالة Pending")
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"🚨 خطأ في اعتماد الخدمة: {e}")
            return False

    # -----------------------------------------------------------------
    # 3. إصدار فاتورة تجمع كل الخدمات المعتمدة (Approved) في الزيارة
    # -----------------------------------------------------------------
    def generate_invoice_for_visit(self, visit_id):
        cursor = self.db.connect()
        try:
            cursor.execute("SELECT patient_id FROM visits WHERE id = ?", (visit_id,))
            visit = cursor.fetchone()
            if not visit:
                raise ValueError("الزيارة غير موجودة")

            cursor.execute("""
                SELECT id, price FROM service_records
                WHERE visit_id = ? AND status = 'Approved'
            """, (visit_id,))
            approved = cursor.fetchall()
            if not approved:
                raise ValueError("لا توجد خدمات معتمدة لفوترتها في هذه الزيارة")

            total = sum(r["price"] for r in approved)

            # تحديد نسبة تغطية التأمين النشطة للمريض (إن وجدت)
            cursor.execute("""
                SELECT coverage_percentage FROM patient_insurance
                WHERE patient_id = ? AND is_active = 1
                  AND (end_date IS NULL OR date(end_date) >= date('now'))
                ORDER BY id DESC LIMIT 1
            """, (visit["patient_id"],))
            insurance = cursor.fetchone()
            coverage_pct = insurance["coverage_percentage"] if insurance else 0.0
            insurance_covered = round(total * (coverage_pct / 100.0), 2)
            patient_due = round(total - insurance_covered, 2)

            cursor.execute("""
                INSERT INTO invoices
                    (visit_id, patient_id, total_amount, insurance_covered_amount, patient_due_amount, status)
                VALUES (?, ?, ?, ?, ?, 'Unpaid')
            """, (visit_id, visit["patient_id"], total, insurance_covered, patient_due))
            invoice_id = cursor.lastrowid

            for record in approved:
                cursor.execute("""
                    INSERT INTO invoice_details (invoice_id, service_record_id, unit_price, quantity, subtotal)
                    VALUES (?, ?, ?, 1, ?)
                """, (invoice_id, record["id"], record["price"], record["price"]))
                cursor.execute("""
                    UPDATE service_records SET status = 'Billed' WHERE id = ?
                """, (record["id"],))

            self.db.commit()
            return invoice_id
        except Exception as e:
            self.db.rollback()
            print(f"🚨 خطأ في إصدار الفاتورة: {e}")
            return None

    # -----------------------------------------------------------------
    # 4. تحصيل الدفع + توليد القيد المحاسبي + خصم المخزون المرتبط
    # -----------------------------------------------------------------
    def pay_invoice(self, invoice_id, amount, payment_method="Cash", reference_number=None):
        cursor = self.db.connect()
        try:
            cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
            invoice = cursor.fetchone()
            if not invoice:
                raise ValueError("الفاتورة غير موجودة")

            # 1. تسجيل الدفعة (الجزء المحصّل من المريض فقط)
            cursor.execute("""
                INSERT INTO payments (invoice_id, amount, payment_type, payment_method, reference_number)
                VALUES (?, ?, 'Payment', ?, ?)
            """, (invoice_id, amount, payment_method, reference_number))

            # 2. تحديث حالة الفاتورة
            cursor.execute("UPDATE invoices SET status = 'Paid' WHERE id = ?", (invoice_id,))

            # 3. نسبة تغطية التأمين على مستوى الفاتورة، لتوزيع كل بند بنفس النسبة
            total = invoice["total_amount"] or 0.0
            coverage_ratio = (invoice["insurance_covered_amount"] / total) if total else 0.0

            cursor.execute("""
                SELECT d.subtotal, s.revenue_account_code
                FROM invoice_details d
                JOIN service_records sr ON d.service_record_id = sr.id
                JOIN services s ON sr.service_id = s.id
                WHERE d.invoice_id = ?
            """, (invoice_id,))
            details = cursor.fetchall()

            cursor.execute("""
                INSERT INTO journal_entries (description, source_type, source_id)
                VALUES (?, 'Invoice', ?)
            """, (f"تحصيل فاتورة رقم {invoice_id}", invoice_id))
            entry_id = cursor.lastrowid

            for d in details:
                covered_part = round(d["subtotal"] * coverage_ratio, 2)
                due_part = round(d["subtotal"] - covered_part, 2)

                if due_part > 0:
                    cursor.execute("""
                        INSERT INTO journal_items (entry_id, account_code, debit, credit)
                        VALUES (?, ?, ?, 0)
                    """, (entry_id, CASH_ACCOUNT_CODE, due_part))
                if covered_part > 0:
                    cursor.execute("""
                        INSERT INTO journal_items (entry_id, account_code, debit, credit)
                        VALUES (?, ?, ?, 0)
                    """, (entry_id, INSURANCE_RECEIVABLE_ACCOUNT_CODE, covered_part))
                cursor.execute("""
                    INSERT INTO journal_items (entry_id, account_code, debit, credit)
                    VALUES (?, ?, 0, ?)
                """, (entry_id, d["revenue_account_code"], d["subtotal"]))

            # 4. خصم المخزون المرتبط بخدمات الفاتورة (لو موجود)
            cursor.execute("""
                SELECT srb.batch_id, srb.quantity_used
                FROM invoice_details d
                JOIN service_record_batches srb ON srb.service_record_id = d.service_record_id
                WHERE d.invoice_id = ?
            """, (invoice_id,))
            batch_usages = cursor.fetchall()

            for usage in batch_usages:
                cursor.execute("""
                    UPDATE product_batches
                    SET quantity_remaining = quantity_remaining - ?
                    WHERE id = ? AND quantity_remaining >= ?
                """, (usage["quantity_used"], usage["batch_id"], usage["quantity_used"]))
                if cursor.rowcount == 0:
                    raise ValueError(f"الكمية غير كافية في الدفعة رقم {usage['batch_id']}")
                cursor.execute("""
                    INSERT INTO stock_movements (batch_id, movement_type, quantity, reference_type, reference_id)
                    VALUES (?, 'OUT', ?, 'Invoice', ?)
                """, (usage["batch_id"], usage["quantity_used"], invoice_id))

            self.db.commit()
            return entry_id
        except Exception as e:
            self.db.rollback()
            print(f"🚨 خطأ في تحصيل الدفع: {e}")
            return None
