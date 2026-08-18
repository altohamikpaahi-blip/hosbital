# utils/security.py
import bcrypt

def hash_password(password):
    """تحويل كلمة المرور لنص مشفر مستحيل فكه"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password, hashed):
    """التأكد من صحة كلمة المرور وقت الدخول"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))