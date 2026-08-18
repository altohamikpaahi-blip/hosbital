-- =====================================================================
-- Hospital Management System — SQLite Schema (matches agreed analysis)
-- =====================================================================
PRAGMA foreign_keys = ON;

-- =====================================================================
-- 1. المستخدمون والصلاحيات (Users & RBAC)
-- =====================================================================
CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,        -- e.g. 'visit:create', 'invoice:approve'
    description TEXT
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY (role_id) REFERENCES roles(id),
    FOREIGN KEY (permission_id) REFERENCES permissions(id)
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role_id INTEGER,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,             -- CREATE / UPDATE / DELETE / APPROVE ...
    table_name TEXT NOT NULL,
    record_id INTEGER,
    old_values TEXT,                  -- JSON نصي
    new_values TEXT,                  -- JSON نصي
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- =====================================================================
-- 2. المحاسبة أولاً (Accounts) — لأن الخدمات تشير إليها
-- =====================================================================
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code INTEGER UNIQUE NOT NULL,
    parent_account_id INTEGER,
    name TEXT NOT NULL,
    type TEXT CHECK (type IN ('Asset', 'Liability', 'Equity', 'Income', 'Expense')),
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (parent_account_id) REFERENCES accounts(id)
);

CREATE TABLE IF NOT EXISTS journal_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT,
    source_type TEXT CHECK (source_type IN ('Invoice', 'Purchase', 'Expense', 'Manual')),
    source_id INTEGER,
    entry_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS journal_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL,
    account_code INTEGER NOT NULL,
    debit REAL DEFAULT 0.0,
    credit REAL DEFAULT 0.0,
    FOREIGN KEY (entry_id) REFERENCES journal_entries(id),
    FOREIGN KEY (account_code) REFERENCES accounts(code)
);

-- =====================================================================
-- 3. الأقسام والأطباء والخدمات (Departments, Doctors, Services)
-- =====================================================================
CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    type TEXT CHECK (type IN ('Medical', 'Administrative')),
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER,
    name TEXT NOT NULL,
    specialty TEXT,
    phone TEXT,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (department_id) REFERENCES departments(id)
);

CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER,
    name TEXT NOT NULL,
    current_price REAL NOT NULL DEFAULT 0.0,
    requires_doctor BOOLEAN DEFAULT 0,
    revenue_account_code INTEGER,     -- الحساب المحاسبي الافتراضي لإيراد الخدمة
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (department_id) REFERENCES departments(id),
    FOREIGN KEY (revenue_account_code) REFERENCES accounts(code)
);

-- =====================================================================
-- 4. المرضى والمواعيد والزيارات والتأمين
-- =====================================================================
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_no TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    gender TEXT,
    phone TEXT,
    date_of_birth DATE,
    national_id TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS insurance_providers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    contact_number TEXT
);

CREATE TABLE IF NOT EXISTS patient_insurance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    provider_id INTEGER NOT NULL,
    policy_number TEXT,
    coverage_percentage REAL DEFAULT 0.0,
    start_date DATE,
    end_date DATE,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (provider_id) REFERENCES insurance_providers(id)
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER,
    department_id INTEGER,
    appointment_date TIMESTAMP NOT NULL,
    status TEXT CHECK (status IN ('Scheduled', 'Completed', 'Cancelled', 'No-show')) DEFAULT 'Scheduled',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id),
    FOREIGN KEY (department_id) REFERENCES departments(id)
);

CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    appointment_id INTEGER,           -- nullable: زيارة قد تكون بدون موعد مسبق
    visit_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    visit_type TEXT CHECK (visit_type IN ('Outpatient', 'ER', 'Inpatient')) DEFAULT 'Outpatient',
    status TEXT CHECK (status IN ('Open', 'Closed', 'Cancelled')) DEFAULT 'Open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (appointment_id) REFERENCES appointments(id)
);

-- =====================================================================
-- 5. سجلات الخدمة (Service Records)
-- =====================================================================
CREATE TABLE IF NOT EXISTS service_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL,
    service_id INTEGER NOT NULL,
    doctor_id INTEGER,                -- nullable حسب requires_doctor
    price REAL NOT NULL,              -- Snapshot ثابت وقت التسجيل
    status TEXT CHECK (status IN ('Pending', 'Approved', 'Billed', 'Cancelled')) DEFAULT 'Pending',
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (visit_id) REFERENCES visits(id),
    FOREIGN KEY (service_id) REFERENCES services(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id)
);

-- =====================================================================
-- 6. المخزون والمشتريات (Inventory & Procurement)
-- =====================================================================
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name TEXT NOT NULL,
    phone TEXT,
    email TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    code TEXT UNIQUE NOT NULL,
    unit TEXT,
    min_stock_level INTEGER DEFAULT 5,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER,
    purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_cost REAL DEFAULT 0.0,
    invoice_number TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
);

CREATE TABLE IF NOT EXISTS purchase_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    unit_cost REAL NOT NULL,
    subtotal REAL NOT NULL,
    FOREIGN KEY (purchase_id) REFERENCES purchases(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS product_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    purchase_detail_id INTEGER,
    batch_number TEXT,
    quantity_remaining INTEGER NOT NULL DEFAULT 0,
    buy_price REAL,
    expiry_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (purchase_detail_id) REFERENCES purchase_details(id)
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    movement_type TEXT CHECK (movement_type IN ('IN', 'OUT', 'ADJUSTMENT')) NOT NULL,
    quantity INTEGER NOT NULL,
    reference_type TEXT,              -- 'Purchase' / 'ServiceRecord' / 'Adjustment'
    reference_id INTEGER,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES product_batches(id)
);

-- جدول وسيط: صرف أكثر من صنف مخزني في خدمة واحدة
CREATE TABLE IF NOT EXISTS service_record_batches (
    service_record_id INTEGER NOT NULL,
    batch_id INTEGER NOT NULL,
    quantity_used INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (service_record_id, batch_id),
    FOREIGN KEY (service_record_id) REFERENCES service_records(id),
    FOREIGN KEY (batch_id) REFERENCES product_batches(id)
);

-- =====================================================================
-- 7. الفواتير والدفع (Billing & Payments)
-- =====================================================================
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    total_amount REAL NOT NULL DEFAULT 0.0,
    insurance_covered_amount REAL DEFAULT 0.0,
    patient_due_amount REAL DEFAULT 0.0,
    status TEXT CHECK (status IN ('Unpaid', 'Paid', 'Refunded')) DEFAULT 'Unpaid',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (visit_id) REFERENCES visits(id),
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS invoice_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    service_record_id INTEGER NOT NULL,
    unit_price REAL NOT NULL,         -- Snapshot ثابت
    quantity INTEGER NOT NULL DEFAULT 1,
    subtotal REAL NOT NULL,
    FOREIGN KEY (invoice_id) REFERENCES invoices(id),
    FOREIGN KEY (service_record_id) REFERENCES service_records(id)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    payment_type TEXT CHECK (payment_type IN ('Payment', 'Refund')) DEFAULT 'Payment',
    payment_method TEXT CHECK (payment_method IN ('Cash', 'Bank App')) NOT NULL,
    reference_number TEXT,
    paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (invoice_id) REFERENCES invoices(id)
);

-- =====================================================================
-- Indexes مقترحة للأداء
-- =====================================================================
CREATE INDEX IF NOT EXISTS idx_visits_patient ON visits(patient_id);
CREATE INDEX IF NOT EXISTS idx_service_records_visit ON service_records(visit_id);
CREATE INDEX IF NOT EXISTS idx_invoices_visit ON invoices(visit_id);
CREATE INDEX IF NOT EXISTS idx_journal_items_account ON journal_items(account_code);
CREATE INDEX IF NOT EXISTS idx_stock_movements_batch ON stock_movements(batch_id);
