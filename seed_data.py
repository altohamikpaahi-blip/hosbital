# seed_data.py
from database.db_manager import DBManager
from utils.security import hash_password

def seed():
    db = DBManager()
    cursor = db.connect()

    try:
        print("⏳ جاري تنظيف وتهيئة بيانات النظام...")

        # 1. الأدوار (Roles)
        cursor.execute("INSERT OR IGNORE INTO roles (id, name) VALUES (1, 'Admin')")
        cursor.execute("INSERT OR IGNORE INTO roles (id, name) VALUES (2, 'Cashier')")
        cursor.execute("INSERT OR IGNORE INTO roles (id, name) VALUES (3, 'Accountant')")
        cursor.execute("INSERT OR IGNORE INTO roles (id, name) VALUES (4, 'DepartmentEmployee')")

        # 1.1 الصلاحيات التفصيلية (Permissions)
        permissions = [
            (1, 'patients:manage', 'إدارة ملفات المرضى'),
            (2, 'appointments:manage', 'حجز وإدارة المواعيد'),
            (3, 'visit:create', 'فتح زيارة جديدة'),
            (4, 'service_record:create', 'تسجيل خدمة على زيارة'),
            (5, 'service_record:approve', 'اعتماد الخدمات المعلّقة'),
            (6, 'invoice:create', 'إصدار فاتورة'),
            (7, 'invoice:pay', 'تحصيل الدفع'),
            (8, 'inventory:manage', 'إدارة المشتريات والمخزون'),
            (9, 'accounting:view', 'الاطلاع على الحسابات والتقارير'),
            (10, 'admin:full_access', 'صلاحية كاملة على كل الشاشات'),
            (11, 'insurance:manage', 'إدارة شركات التأمين وربطها بالمرضى'),
            (12, 'permissions:manage', 'إدارة صلاحيات الأدوار'),
        ]
        for pid, code, desc in permissions:
            cursor.execute(
                "INSERT OR IGNORE INTO permissions (id, code, description) VALUES (?, ?, ?)",
                (pid, code, desc)
            )

        # 1.2 ربط الأدوار بالصلاحيات (Role_Permission)
        role_permissions = {
            1: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],  # Admin: كل شيء
            2: [1, 2, 3, 4, 6, 7, 11],                    # Cashier: + تسجيل بيانات التأمين
            3: [5, 9],                                     # Accountant: اعتماد + محاسبة
            4: [4],                                        # DepartmentEmployee: تسجيل خدمة فقط
        }
        for role_id, perm_ids in role_permissions.items():
            for perm_id in perm_ids:
                cursor.execute(
                    "INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?)",
                    (role_id, perm_id)
                )

        # 2. المستخدمين بكلمة سر 123
        pw = hash_password("123")
        cursor.execute("""
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role_id)
            VALUES (?, ?, ?, ?)
        """, ("admin", pw, "مدير النظام", 1))
        cursor.execute("""
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role_id)
            VALUES (?, ?, ?, ?)
        """, ("cashier1", pw, "موظف الاستقبال", 2))
        cursor.execute("""
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role_id)
            VALUES (?, ?, ?, ?)
        """, ("accountant1", pw, "المحاسب", 3))

        # 3. دليل الحسابات (Chart of Accounts)
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (101, 'الخزينة المركزية', 'Asset')")
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (102, 'حسابات مدينة - تأمين', 'Asset')")
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (201, 'حسابات دائنة - موردين', 'Liability')")
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (401, 'إيرادات الصيدلية', 'Income')")
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (402, 'إيرادات الكشف الطبي', 'Income')")
        cursor.execute("INSERT OR IGNORE INTO accounts (code, name, type) VALUES (501, 'مصروف تكلفة المخزون', 'Expense')")

        # 4. الأقسام
        cursor.execute("INSERT OR IGNORE INTO departments (id, name, type) VALUES (1, 'الصيدلية', 'Medical')")
        cursor.execute("INSERT OR IGNORE INTO departments (id, name, type) VALUES (2, 'الباطنية', 'Medical')")
        cursor.execute("INSERT OR IGNORE INTO departments (id, name, type) VALUES (3, 'الاستقبال', 'Administrative')")

        # 5. الأطباء
        cursor.execute("""
            INSERT OR IGNORE INTO doctors (id, department_id, name, specialty)
            VALUES (1, 2, 'د. أحمد صالح', 'باطنية عامة')
        """)

        # 6. الخدمات
        cursor.execute("""
            INSERT OR IGNORE INTO services (id, department_id, name, current_price, requires_doctor, revenue_account_code)
            VALUES (1, 1, 'صرف بندول', 500.0, 0, 401)
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO services (id, department_id, name, current_price, requires_doctor, revenue_account_code)
            VALUES (2, 2, 'كشف باطنية', 3000.0, 1, 402)
        """)

        # 7. مورد ومنتج ودفعة مخزون تجريبية (بندول)
        cursor.execute("INSERT OR IGNORE INTO suppliers (id, company_name) VALUES (1, 'شركة الدواء المتحدة')")
        cursor.execute("""
            INSERT OR IGNORE INTO products (id, name, code, unit, min_stock_level)
            VALUES (1, 'Panadol', 'MED-001', 'علبة', 10)
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO purchases (id, supplier_id, total_cost, invoice_number)
            VALUES (1, 1, 3000.0, 'SUP-INV-0001')
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO purchase_details (id, purchase_id, product_id, quantity, unit_cost, subtotal)
            VALUES (1, 1, 1, 100, 30.0, 3000.0)
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO product_batches (id, product_id, purchase_detail_id, batch_number, quantity_remaining, buy_price, expiry_date)
            VALUES (1, 1, 1, 'BATCH-2026-01', 100, 30.0, '2027-01-01')
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO stock_movements (batch_id, movement_type, quantity, reference_type, reference_id)
            VALUES (1, 'IN', 100, 'Purchase', 1)
        """)

        db.commit()
        print("✅ تم تجهيز الأدوار، الحسابات، الأقسام، الخدمات، والمخزون بنجاح!")
        print("💡 يمكنك الآن الدخول بـ (admin) أو (cashier1) أو (accountant1) وكلمة السر (123)")

    except Exception as e:
        db.rollback()
        print(f"❌ خطأ في إضافة البيانات: {e}")

if __name__ == "__main__":
    seed()
