# core/rbac.py
from database.db_manager import DBManager


def get_user_permissions(user_id):
    """يرجع مجموعة أكواد الصلاحيات (set) الخاصة بمستخدم معيّن، عبر دوره."""
    db = DBManager()
    cursor = db.connect()
    cursor.execute("""
        SELECT p.code FROM permissions p
        JOIN role_permissions rp ON rp.permission_id = p.id
        JOIN users u ON u.role_id = rp.role_id
        WHERE u.id = ?
    """, (user_id,))
    return {row["code"] for row in cursor.fetchall()}


def has_permission(user_info, code):
    """
    user_info: صف المستخدم (sqlite3.Row) القادم من تسجيل الدخول، لازم يحتوي 'id'.
    Admin (admin:full_access) يعدّي أي فحص صلاحية تلقائيًا.
    """
    perms = get_user_permissions(user_info["id"])
    return "admin:full_access" in perms or code in perms
