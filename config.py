"""
إعدادات التطبيق
Application Configuration
"""
import os
from datetime import timedelta

class Config:
    # المفتاح السري للجلسات - يجب تغييره في الإنتاج
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-in-production'
    
    # إعدادات قاعدة البيانات SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///chat_app.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session settings
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)
    SESSION_REFRESH_EACH_REQUEST = True
    
    # إعدادات الجلسة (Session) للموبايل
    # For localhost/127.0.0.1 development, Lax is more reliable than None without HTTPS.
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False  # Keep False for local HTTP development.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_DOMAIN = None
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = False
    REMEMBER_COOKIE_HTTPONLY = True

    # Allow local hosts used by web dashboard and mobile testing.
    TRUSTED_HOSTS = [
        '127.0.0.1',
        '127.0.0.1:5005',
        'localhost',
        'localhost:5005',
        '192.168.1.101',
        '192.168.1.101:5005',
        '192.168.1.104',
        '192.168.1.104:5005',
    ]
    CORS_ALLOWED_ORIGINS = [
        'http://127.0.0.1:5005',
        'http://localhost:5005',
        'http://192.168.1.101:5005',
        'http://192.168.1.104:5005',
        'http://127.0.0.1:5173',
        'http://localhost:5173',
        'http://127.0.0.1:8081',
        'http://localhost:8081',
        'exp://127.0.0.1:8081',
        'exp://localhost:8081',
    ]
    
    # إعدادات رفع الملفات
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB حد أقصى
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'instance', 'uploads')
    
    # اللغات المدعومة في التطبيق
    SUPPORTED_LANGUAGES = {
        'ar': 'العربية',
        'en': 'English',
        'fr': 'Français',
        'es': 'Español',
        'de': 'Deutsch',
        'tr': 'Türkçe',
        'zh-CN': '中文',
        'ja': '日本語',
        'ko': '한국어',
        'ru': 'Русский'
    }
    
    # اللغة الافتراضية
    DEFAULT_LANGUAGE = 'en'
