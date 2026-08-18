import os
from database.db_manager import DBManager
from seed_data import seed

def main():
    schema_path = os.path.join('database', 'schema.sql')

    db = DBManager()
    print("⏳ جاري تهيئة النظام...")
    db.execute_schema(schema_path)

    print("⏳ جاري إضافة البيانات الأساسية...")
    seed()

    print("✅ النظام جاهز للاستخدام.")

if __name__ == "__main__":
    main()
